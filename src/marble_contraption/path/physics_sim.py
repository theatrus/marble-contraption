"""Stage 2: Physics Simulation - Calculate velocity profiles and validate track feasibility."""

import numpy as np
from dataclasses import dataclass
from typing import List, Optional, Tuple
from enum import Enum

from ..core.physics import (
    velocity_from_height,
    banking_angle,
    minimum_curve_radius,
    centripetal_acceleration,
    lateral_g_force
)
from ..core.config import PhysicsConfig, TrackConfig, MarbleConfig
from .definition import TrackPath


class ValidationStatus(Enum):
    """Status levels for physics validation."""
    OK = "ok"
    WARNING = "warning"
    ERROR = "error"


@dataclass
class PhysicsPoint:
    """Physics properties at a specific point along the track."""
    arc_length: float              # Distance from start
    position: np.ndarray           # 3D position
    height: float                  # Z coordinate
    velocity: float                # Marble velocity (m/s)
    bank_angle: float              # Required banking angle (radians)
    centripetal_accel: float       # Centripetal acceleration (m/s²)
    lateral_g_force: float         # Lateral g-force
    radius: float                  # Curvature radius (m)
    min_radius: float              # Minimum safe radius at this velocity (m)
    parameter: float               # Spline parameter (0 to 1)


@dataclass
class ValidationIssue:
    """A physics validation issue found during simulation."""
    status: ValidationStatus
    location: float                # Arc length where issue occurs
    position: np.ndarray           # 3D position
    message: str
    suggestion: Optional[str] = None
    severity_score: float = 1.0    # Higher = more severe


@dataclass
class PhysicsSimulation:
    """Complete physics simulation results."""
    path: TrackPath
    physics_points: List[PhysicsPoint]
    validation_issues: List[ValidationIssue]
    is_valid: bool
    config: PhysicsConfig
    
    @property
    def max_velocity(self) -> float:
        """Maximum velocity reached along the track."""
        return max(p.velocity for p in self.physics_points)
    
    @property
    def max_lateral_g(self) -> float:
        """Maximum lateral g-force along the track."""
        return max(p.lateral_g_force for p in self.physics_points)
    
    @property
    def min_curve_radius(self) -> float:
        """Minimum curve radius along the track."""
        radii = [p.radius for p in self.physics_points if p.radius < float('inf')]
        return min(radii) if radii else float('inf')


class PhysicsSimulator:
    """Simulates marble physics along a track path."""
    
    def __init__(
        self,
        marble_config: MarbleConfig,
        track_config: TrackConfig,
        physics_config: PhysicsConfig
    ):
        self.marble = marble_config
        self.track = track_config
        self.physics = physics_config
        
        # Convert units: physics equations expect meters, but we work in mm
        self.g_mm = physics_config.gravity * 1000  # mm/s²
    
    def simulate(self, path: TrackPath) -> PhysicsSimulation:
        """
        Run complete physics simulation on a track path.
        
        Args:
            path: TrackPath to simulate
            
        Returns:
            PhysicsSimulation with results and validation
        """
        physics_points = []
        validation_issues = []
        
        # Get starting height (first point)
        start_height = path.points[0].position[2]  # Z coordinate in mm
        start_height_m = start_height / 1000.0      # Convert to meters
        
        for i, path_point in enumerate(path.points):
            # Current position and height
            pos = path_point.position
            height_mm = pos[2]
            height_m = height_mm / 1000.0
            
            # Calculate velocity from energy conservation
            delta_h_m = start_height_m - height_m
            velocity_ms = velocity_from_height(
                start_height=start_height_m,
                current_height=height_m,
                efficiency=self.physics.efficiency,
                gravity=self.physics.gravity
            )
            
            # Curvature radius (convert from 1/mm to meters)
            if path_point.curvature > 1e-10:
                radius_m = (1.0 / path_point.curvature) / 1000.0  # Convert mm to m
            else:
                radius_m = float('inf')
            
            # Required banking angle
            if radius_m < float('inf') and velocity_ms > 0:
                bank_rad = banking_angle(velocity_ms, radius_m, self.physics.gravity)
                bank_rad = min(bank_rad, np.radians(self.track.max_bank_angle))
            else:
                bank_rad = 0.0
            
            # Centripetal acceleration and g-force
            if radius_m < float('inf') and velocity_ms > 0:
                centripetal_a = centripetal_acceleration(velocity_ms, radius_m)
                lateral_g = lateral_g_force(velocity_ms, radius_m, self.physics.gravity)
            else:
                centripetal_a = 0.0
                lateral_g = 0.0
            
            # Minimum safe radius at this velocity
            min_radius_m = minimum_curve_radius(
                velocity=velocity_ms,
                max_bank_angle=self.track.max_bank_angle,
                friction_coeff=self.track.friction_coefficient,
                gravity=self.physics.gravity
            )
            
            physics_point = PhysicsPoint(
                arc_length=path_point.arc_length,
                position=pos,
                height=height_mm,
                velocity=velocity_ms,
                bank_angle=bank_rad,
                centripetal_accel=centripetal_a,
                lateral_g_force=lateral_g,
                radius=radius_m,
                min_radius=min_radius_m,
                parameter=path_point.parameter
            )
            
            physics_points.append(physics_point)
            
            # Validation checks
            issues = self._validate_point(physics_point, path_point, i)
            validation_issues.extend(issues)
        
        # Overall validation
        has_errors = any(issue.status == ValidationStatus.ERROR for issue in validation_issues)
        
        return PhysicsSimulation(
            path=path,
            physics_points=physics_points,
            validation_issues=validation_issues,
            is_valid=not has_errors,
            config=self.physics
        )
    
    def _validate_point(
        self, 
        physics: PhysicsPoint, 
        path_point, 
        index: int
    ) -> List[ValidationIssue]:
        """Validate physics at a single point."""
        issues = []
        
        # Check if marble has sufficient velocity
        if physics.velocity < 0.1 and physics.height < (physics.position[2] - 10):  # Lost significant height
            issues.append(ValidationIssue(
                status=ValidationStatus.ERROR,
                location=physics.arc_length,
                position=physics.position,
                message=f"Marble velocity too low ({physics.velocity:.3f} m/s)",
                suggestion="Increase starting height or reduce friction losses",
                severity_score=3.0
            ))
        
        # Check curve radius vs minimum safe radius
        if physics.radius < physics.min_radius and physics.radius < float('inf'):
            issues.append(ValidationIssue(
                status=ValidationStatus.ERROR,
                location=physics.arc_length,
                position=physics.position,
                message=f"Curve too tight: {physics.radius*1000:.1f}mm < min {physics.min_radius*1000:.1f}mm",
                suggestion=f"Increase curve radius to at least {physics.min_radius*1000:.1f}mm",
                severity_score=2.5
            ))
        
        # Check banking angle limit
        if physics.bank_angle > np.radians(self.track.max_bank_angle):
            issues.append(ValidationIssue(
                status=ValidationStatus.WARNING,
                location=physics.arc_length,
                position=physics.position,
                message=f"Bank angle {np.degrees(physics.bank_angle):.1f}° exceeds max {self.track.max_bank_angle:.1f}°",
                suggestion="Reduce velocity or increase curve radius",
                severity_score=1.5
            ))
        
        # Check lateral g-force
        if physics.lateral_g_force > self.physics.max_lateral_g:
            issues.append(ValidationIssue(
                status=ValidationStatus.WARNING,
                location=physics.arc_length,
                position=physics.position,
                message=f"High lateral g-force: {physics.lateral_g_force:.1f}g > {self.physics.max_lateral_g:.1f}g",
                suggestion="Marble may jump track or lose contact",
                severity_score=2.0
            ))
        
        # Check for very high velocity (unrealistic)
        if physics.velocity > 10.0:  # 10 m/s = 36 km/h, quite fast for a marble
            issues.append(ValidationIssue(
                status=ValidationStatus.WARNING,
                location=physics.arc_length,
                position=physics.position,
                message=f"Very high velocity: {physics.velocity:.1f} m/s",
                suggestion="Check if height drop is realistic",
                severity_score=1.0
            ))
        
        return issues
    
    def validate_loop(
        self, 
        entry_point: PhysicsPoint,
        loop_radius_mm: float,
        loop_type: str = "clothoid"
    ) -> ValidationIssue:
        """
        Validate that a loop is feasible at the given entry point.
        
        Args:
            entry_point: Physics state at loop entry
            loop_radius_mm: Loop radius in mm
            loop_type: "circular" or "clothoid"
            
        Returns:
            ValidationIssue describing feasibility
        """
        from ..core.physics import loop_entry_velocity
        
        loop_radius_m = loop_radius_mm / 1000.0
        required_velocity = loop_entry_velocity(
            loop_radius=loop_radius_m,
            loop_type=loop_type,
            efficiency=self.physics.efficiency,
            gravity=self.physics.gravity
        )
        
        if entry_point.velocity < required_velocity:
            height_deficit_m = (required_velocity**2 - entry_point.velocity**2) / (2 * self.physics.gravity * self.physics.efficiency)
            return ValidationIssue(
                status=ValidationStatus.ERROR,
                location=entry_point.arc_length,
                position=entry_point.position,
                message=f"Insufficient velocity for loop: need {required_velocity:.2f} m/s, have {entry_point.velocity:.2f} m/s",
                suggestion=f"Increase height before loop by {height_deficit_m*1000:.1f}mm",
                severity_score=3.0
            )
        
        return ValidationIssue(
            status=ValidationStatus.OK,
            location=entry_point.arc_length,
            position=entry_point.position,
            message=f"Loop feasible with {entry_point.velocity:.2f} m/s entry velocity"
        )


def analyze_physics_simulation(simulation: PhysicsSimulation) -> dict:
    """
    Analyze physics simulation results for reporting.
    
    Args:
        simulation: PhysicsSimulation to analyze
        
    Returns:
        Dictionary with analysis results
    """
    velocities = [p.velocity for p in simulation.physics_points]
    lateral_gs = [p.lateral_g_force for p in simulation.physics_points]
    bank_angles = [np.degrees(p.bank_angle) for p in simulation.physics_points]
    radii = [p.radius * 1000 for p in simulation.physics_points if p.radius < float('inf')]  # Convert to mm
    
    # Group validation issues by severity
    errors = [i for i in simulation.validation_issues if i.status == ValidationStatus.ERROR]
    warnings = [i for i in simulation.validation_issues if i.status == ValidationStatus.WARNING]
    
    analysis = {
        'is_valid': simulation.is_valid,
        'summary': {
            'max_velocity': max(velocities) if velocities else 0,
            'max_lateral_g': max(lateral_gs) if lateral_gs else 0,
            'max_bank_angle': max(bank_angles) if bank_angles else 0,
            'min_curve_radius': min(radii) if radii else float('inf'),
            'total_length': simulation.path.total_length,
            'height_drop': simulation.physics_points[0].height - simulation.physics_points[-1].height
        },
        'validation': {
            'num_errors': len(errors),
            'num_warnings': len(warnings),
            'errors': [{'location': e.location, 'message': e.message} for e in errors[:5]],  # Show first 5
            'warnings': [{'location': w.location, 'message': w.message} for w in warnings[:5]]
        },
        'statistics': {
            'velocity': {
                'min': min(velocities) if velocities else 0,
                'max': max(velocities) if velocities else 0,
                'mean': np.mean(velocities) if velocities else 0,
                'std': np.std(velocities) if velocities else 0
            },
            'lateral_g': {
                'min': min(lateral_gs) if lateral_gs else 0,
                'max': max(lateral_gs) if lateral_gs else 0,
                'mean': np.mean(lateral_gs) if lateral_gs else 0
            },
            'banking': {
                'min': min(bank_angles) if bank_angles else 0,
                'max': max(bank_angles) if bank_angles else 0,
                'mean': np.mean(bank_angles) if bank_angles else 0
            }
        }
    }
    
    return analysis