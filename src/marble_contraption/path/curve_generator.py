"""Advanced configurable curve generation for marble contraption tracks."""

import numpy as np
from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Dict, Union, Callable
from enum import Enum
import random

from .definition import create_track_path, TrackPath
from ..core.physics import minimum_curve_radius, lateral_g_force, minimum_radius_for_g_limit


class CurveType(Enum):
    """Types of curve patterns."""
    SPIRAL = "spiral"                    # Circular or elliptical spiral
    SERPENTINE = "serpentine"           # S-curve pattern
    HELIX = "helix"                     # 3D helical descent
    ZIGZAG = "zigzag"                   # Sharp direction changes
    WAVE = "wave"                       # Sinusoidal wave pattern
    LOOP = "loop"                       # Vertical loop
    CORKSCREW = "corkscrew"             # Tight spiral descent
    FIGURE_EIGHT = "figure_eight"       # Figure-8 pattern
    CHICANE = "chicane"                 # Racing-style chicane
    SLALOM = "slalom"                   # Ski slalom pattern


class TransitionType(Enum):
    """Types of transitions between curve sections."""
    SMOOTH = "smooth"                   # Gradual transition
    SHARP = "sharp"                     # Abrupt direction change
    BANKED = "banked"                   # Banking transition
    CLIMBING = "climbing"               # Upward transition
    DROPPING = "dropping"               # Downward drop


@dataclass
class CurveSection:
    """Definition of a single curve section."""
    curve_type: CurveType
    start_position: Tuple[float, float, float]  # (x, y, z) start point
    length: float                        # Arc length of this section (mm)
    amplitude: float                     # Curve amplitude/radius (mm)
    frequency: float                     # How many complete cycles
    direction: float                     # Direction angle in degrees
    banking: float = 0.0                # Banking angle in degrees
    tilt: float = 0.0                   # Vertical tilt angle
    transition_in: TransitionType = TransitionType.SMOOTH
    transition_out: TransitionType = TransitionType.SMOOTH
    
    
@dataclass 
class CurveGeneratorConfig:
    """Complete configuration for curve generation."""
    # Overall track parameters
    total_length: float = 2000.0         # Total desired track length (mm)
    height_drop: float = 400.0           # Total height drop (mm)
    width_envelope: float = 600.0        # Maximum track width (mm)
    depth_envelope: float = 400.0        # Maximum track depth (mm)
    
    # Curve complexity
    num_major_curves: int = 8            # Number of major curve sections
    num_minor_curves: int = 15           # Additional minor curves/details
    curve_density: float = 0.3           # 0.0 = straight, 1.0 = all curves
    
    # Curve size constraints
    min_radius: float = 80.0             # Minimum curve radius (mm)
    max_radius: float = 300.0            # Maximum curve radius (mm)
    preferred_radius: float = 150.0      # Preferred curve radius (mm)
    
    # Physics constraints
    max_banking_angle: float = 45.0      # Maximum banking (degrees)
    max_grade: float = 30.0              # Maximum incline/decline (degrees)
    max_lateral_g: float = 3.0           # Maximum lateral acceleration (g)
    marble_mass: float = 0.01            # Marble mass (kg) for physics calc
    enforce_physics: bool = True         # Enforce physics constraints
    smooth_transitions: bool = True       # Ensure smooth transitions
    
    # Pattern preferences
    curve_types: List[CurveType] = field(default_factory=lambda: [
        CurveType.SERPENTINE, CurveType.SPIRAL, CurveType.WAVE, CurveType.CHICANE
    ])
    avoid_types: List[CurveType] = field(default_factory=list)
    
    # Randomization
    randomness: float = 0.2              # 0.0 = predictable, 1.0 = chaotic
    curve_variation: float = 0.3         # Variation in curve parameters
    
    # Special features
    include_loops: bool = False          # Include vertical loops
    include_jumps: bool = False          # Include jump sections
    include_switchbacks: bool = False    # Include direction reversals


class CurveGenerator:
    """Generates sophisticated configurable track curves."""
    
    def __init__(self, config: CurveGeneratorConfig, random_seed: Optional[int] = None):
        self.config = config
        if random_seed is not None:
            np.random.seed(random_seed)
            random.seed(random_seed)
        
        # Calculate physics-constrained minimum radius
        if self.config.enforce_physics:
            self._update_physics_constraints()
    
    def generate_track(self) -> TrackPath:
        """Generate a complete track based on configuration."""
        print(f"🎢 Generating configurable track...")
        print(f"  Target length: {self.config.total_length:.0f}mm")
        print(f"  Height drop: {self.config.height_drop:.0f}mm")
        print(f"  Major curves: {self.config.num_major_curves}")
        print(f"  Minor curves: {self.config.num_minor_curves}")
        print(f"  Curve density: {self.config.curve_density:.1%}")
        
        # Generate curve sections
        sections = self._generate_curve_sections()
        
        # Convert sections to control points
        control_points = self._sections_to_control_points(sections)
        
        print(f"  Generated {len(control_points)} control points")
        print(f"  {len(sections)} curve sections")
        
        # Create track path
        path = create_track_path(
            control_points=control_points,
            smoothness=0.1 if self.config.smooth_transitions else 0.0,
            n_samples=max(500, len(control_points) * 20),  # High resolution
        )
        
        # Validate and adjust path for physics constraints
        if self.config.enforce_physics:
            path = self._validate_and_adjust_path(path)
        
        print(f"  Final track length: {path.total_length:.1f}mm")
        
        return path
    
    def _update_physics_constraints(self):
        """Update minimum radius based on physics constraints."""
        # Estimate velocity at middle of track (conservative estimate)
        # Assuming free fall from half the height
        drop_height_m = (self.config.height_drop / 2) / 1000  # Convert mm to m
        estimated_velocity = (2 * 9.81 * drop_height_m) ** 0.5  # m/s
        
        # Calculate minimum radius for safe lateral acceleration
        physics_min_radius = minimum_radius_for_g_limit(
            velocity=estimated_velocity,
            max_lateral_g=self.config.max_lateral_g
        )
        
        # Convert to mm and add safety factor
        physics_min_radius_mm = physics_min_radius * 1000 * 1.2  # 20% safety margin
        
        # Update minimum radius if physics requires larger value
        original_min = self.config.min_radius
        self.config.min_radius = max(self.config.min_radius, physics_min_radius_mm)
        
        if self.config.min_radius > original_min:
            print(f"  Physics constraint: min radius increased from {original_min:.1f}mm to {self.config.min_radius:.1f}mm")
        
        # Ensure max radius is reasonable relative to min radius
        if self.config.max_radius < self.config.min_radius * 1.5:
            self.config.max_radius = self.config.min_radius * 2.5
            print(f"  Adjusted max radius to {self.config.max_radius:.1f}mm for reasonable range")
        
        # Update preferred radius to be within the valid range
        self.config.preferred_radius = max(
            self.config.min_radius, 
            min(self.config.preferred_radius, self.config.max_radius)
        )
    
    def _generate_curve_sections(self) -> List[CurveSection]:
        """Generate the curve sections that make up the track."""
        sections = []
        
        # Calculate length budget per major section
        major_length_budget = self.config.total_length * 0.7  # 70% for major curves
        minor_length_budget = self.config.total_length * 0.3  # 30% for minor curves
        
        section_length = major_length_budget / self.config.num_major_curves
        
        # Start position
        current_pos = np.array([0.0, 0.0, self.config.height_drop])
        current_direction = 0.0  # Degrees
        height_per_section = self.config.height_drop / self.config.num_major_curves
        
        # Generate major curve sections
        for i in range(self.config.num_major_curves):
            curve_type = self._choose_curve_type()
            
            # Calculate section parameters
            base_amplitude = self._random_in_range(
                self.config.min_radius, 
                self.config.max_radius,
                self.config.preferred_radius
            )
            
            # Apply physics validation to amplitude (radius)
            if self.config.enforce_physics:
                # Estimate velocity at this section based on height fallen
                height_fallen = height_per_section * i
                velocity_estimate = (2 * 9.81 * height_fallen / 1000) ** 0.5  # m/s
                amplitude = self._validate_and_adjust_curve_radius(base_amplitude, velocity_estimate)
            else:
                amplitude = base_amplitude
            
            # Vary the section length
            length_variation = 1.0 + (np.random.random() - 0.5) * self.config.curve_variation
            length = section_length * length_variation
            
            # Calculate frequency based on curve type
            frequency = self._calculate_frequency(curve_type, length, amplitude)
            
            # Determine direction change
            direction_change = self._calculate_direction_change(curve_type, i)
            current_direction += direction_change
            
            section = CurveSection(
                curve_type=curve_type,
                start_position=tuple(current_pos),
                length=length,
                amplitude=amplitude,
                frequency=frequency,
                direction=current_direction,
                banking=self._calculate_banking(curve_type, amplitude),
                tilt=self._calculate_tilt(i, self.config.num_major_curves)
            )
            
            sections.append(section)
            
            # Update position for next section
            current_pos = self._calculate_section_end_position(section)
            current_pos[2] -= height_per_section  # Drop height
        
        return sections
    
    def _choose_curve_type(self) -> CurveType:
        """Choose a curve type based on configuration."""
        available_types = [t for t in self.config.curve_types if t not in self.config.avoid_types]
        
        if not available_types:
            available_types = [CurveType.SERPENTINE]  # Fallback
        
        # Weight certain types based on randomness
        if self.config.randomness > 0.5:
            return np.random.choice(available_types)
        else:
            # Prefer smoother curves for low randomness
            smooth_types = [CurveType.SERPENTINE, CurveType.WAVE, CurveType.SPIRAL]
            preferred = [t for t in smooth_types if t in available_types]
            if preferred:
                return np.random.choice(preferred)
            return np.random.choice(available_types)
    
    def _random_in_range(self, min_val: float, max_val: float, preferred: float) -> float:
        """Generate random value with preference for a target value."""
        if self.config.randomness < 0.3:
            # Low randomness - stick close to preferred
            variation = (max_val - min_val) * 0.1
            return np.clip(preferred + (np.random.random() - 0.5) * variation, min_val, max_val)
        else:
            # Higher randomness - full range
            return min_val + (max_val - min_val) * np.random.random()
    
    def _calculate_frequency(self, curve_type: CurveType, length: float, amplitude: float) -> float:
        """Calculate appropriate frequency for curve type."""
        base_wavelength = {
            CurveType.SPIRAL: amplitude * 4,
            CurveType.SERPENTINE: amplitude * 6,
            CurveType.WAVE: amplitude * 3,
            CurveType.ZIGZAG: amplitude * 2,
            CurveType.CHICANE: amplitude * 4,
            CurveType.SLALOM: amplitude * 2.5,
            CurveType.FIGURE_EIGHT: amplitude * 8,
            CurveType.HELIX: amplitude * 5,
            CurveType.CORKSCREW: amplitude * 3,
            CurveType.LOOP: amplitude * 6
        }
        
        wavelength = base_wavelength.get(curve_type, amplitude * 4)
        frequency = length / wavelength
        
        # Add some variation
        frequency *= 1.0 + (np.random.random() - 0.5) * self.config.curve_variation * 0.5
        
        return max(0.25, min(4.0, frequency))  # Reasonable bounds
    
    def _calculate_direction_change(self, curve_type: CurveType, section_index: int) -> float:
        """Calculate direction change for this section."""
        if curve_type in [CurveType.SPIRAL, CurveType.CORKSCREW]:
            return 90 + np.random.random() * 180  # Quarter to half turn
        elif curve_type == CurveType.SERPENTINE:
            return 45 * (1 if section_index % 2 == 0 else -1)  # Alternating
        elif curve_type == CurveType.ZIGZAG:
            return 60 * (1 if section_index % 2 == 0 else -1)  # Sharper alternating
        elif curve_type == CurveType.FIGURE_EIGHT:
            return 360  # Full rotation
        else:
            return (np.random.random() - 0.5) * 90  # Random -45° to +45°
    
    def _calculate_banking(self, curve_type: CurveType, radius: float) -> float:
        """Calculate appropriate banking angle."""
        if curve_type in [CurveType.SPIRAL, CurveType.CORKSCREW, CurveType.LOOP]:
            # Tighter curves need more banking
            base_banking = min(self.config.max_banking_angle, 60.0 * (200.0 / max(radius, 100.0)))
        else:
            # Gentler banking for other curves
            base_banking = min(self.config.max_banking_angle, 30.0 * (150.0 / max(radius, 100.0)))
        
        return base_banking * (1.0 + (np.random.random() - 0.5) * 0.3)
    
    def _calculate_tilt(self, section_index: int, total_sections: int) -> float:
        """Calculate vertical tilt for variety."""
        # Gentle sinusoidal tilt for visual interest
        phase = 2 * np.pi * section_index / total_sections
        base_tilt = 5.0 * np.sin(phase)
        
        # Add some randomness
        base_tilt += (np.random.random() - 0.5) * 10.0 * self.config.randomness
        
        return np.clip(base_tilt, -self.config.max_grade, self.config.max_grade)
    
    def _calculate_section_end_position(self, section: CurveSection) -> np.ndarray:
        """Calculate where this section ends."""
        # Simplified calculation - estimate based on direction and length
        direction_rad = np.radians(section.direction)
        
        # For most curves, the end position is roughly in the direction of travel
        end_x = section.start_position[0] + section.length * 0.7 * np.cos(direction_rad)
        end_y = section.start_position[1] + section.length * 0.7 * np.sin(direction_rad)
        end_z = section.start_position[2]  # Height handled separately
        
        return np.array([end_x, end_y, end_z])
    
    def _sections_to_control_points(self, sections: List[CurveSection]) -> List[Tuple[float, float, float]]:
        """Convert curve sections to control points for spline generation."""
        control_points = []
        
        for i, section in enumerate(sections):
            # Add section control points based on curve type
            section_points = self._generate_section_control_points(section)
            
            # Skip first point if it's a continuation (to avoid duplicates)
            if i > 0:
                section_points = section_points[1:]
            
            control_points.extend(section_points)
        
        return control_points
    
    def _generate_section_control_points(self, section: CurveSection) -> List[Tuple[float, float, float]]:
        """Generate control points for a specific curve section."""
        points = []
        
        # Number of control points based on curve complexity
        num_points = max(3, int(section.frequency * 4) + 2)
        
        start_x, start_y, start_z = section.start_position
        direction_rad = np.radians(section.direction)
        
        for i in range(num_points):
            t = i / (num_points - 1)  # Parameter from 0 to 1
            
            # Base progression along primary direction
            progress = t * section.length * 0.8  # Leave room for curves
            base_x = start_x + progress * np.cos(direction_rad)
            base_y = start_y + progress * np.sin(direction_rad)
            base_z = start_z - t * (section.length * 0.1)  # Gentle descent
            
            # Apply curve pattern
            if section.curve_type == CurveType.SERPENTINE:
                # S-curve pattern
                curve_phase = t * section.frequency * 2 * np.pi
                perpendicular_offset = section.amplitude * np.sin(curve_phase)
                offset_x = perpendicular_offset * -np.sin(direction_rad)
                offset_y = perpendicular_offset * np.cos(direction_rad)
                
            elif section.curve_type == CurveType.SPIRAL:
                # Spiral pattern
                spiral_radius = section.amplitude * (1 - t * 0.5)  # Shrinking radius
                spiral_angle = t * section.frequency * 2 * np.pi
                offset_x = spiral_radius * np.cos(spiral_angle + direction_rad)
                offset_y = spiral_radius * np.sin(spiral_angle + direction_rad)
                
            elif section.curve_type == CurveType.WAVE:
                # Wave pattern
                wave_phase = t * section.frequency * 2 * np.pi
                wave_amplitude = section.amplitude * (0.5 + 0.5 * np.sin(wave_phase))
                offset_x = wave_amplitude * np.cos(direction_rad + np.pi/2)
                offset_y = wave_amplitude * np.sin(direction_rad + np.pi/2)
                
            elif section.curve_type == CurveType.ZIGZAG:
                # Zigzag pattern
                zigzag_phase = t * section.frequency
                zigzag_sign = 1 if int(zigzag_phase) % 2 == 0 else -1
                zigzag_amplitude = section.amplitude * zigzag_sign
                offset_x = zigzag_amplitude * -np.sin(direction_rad)
                offset_y = zigzag_amplitude * np.cos(direction_rad)
                
            elif section.curve_type == CurveType.HELIX:
                # Helical descent
                helix_angle = t * section.frequency * 2 * np.pi
                offset_x = section.amplitude * np.cos(helix_angle)
                offset_y = section.amplitude * np.sin(helix_angle)
                base_z -= t * section.amplitude * 0.5  # Additional descent
                
            else:
                # Default gentle curve
                curve_phase = t * section.frequency * np.pi
                curve_amplitude = section.amplitude * 0.5 * np.sin(curve_phase)
                offset_x = curve_amplitude * -np.sin(direction_rad)
                offset_y = curve_amplitude * np.cos(direction_rad)
            
            # Apply banking tilt to offsets
            if section.banking != 0:
                banking_rad = np.radians(section.banking)
                tilt_factor = np.cos(banking_rad)
                offset_x *= tilt_factor
                offset_y *= tilt_factor
                base_z += abs(offset_x + offset_y) * np.sin(banking_rad) * 0.1
            
            final_x = base_x + offset_x
            final_y = base_y + offset_y
            final_z = base_z
            
            points.append((final_x, final_y, final_z))
        
        return points
    
    def _validate_and_adjust_curve_radius(self, radius: float, velocity: float) -> float:
        """Validate and adjust curve radius for physics safety."""
        if not self.config.enforce_physics:
            return radius
        
        # Calculate minimum safe radius for this velocity
        min_safe_radius = minimum_radius_for_g_limit(
            velocity=velocity,
            max_lateral_g=self.config.max_lateral_g
        ) * 1000  # Convert to mm
        
        # Return the larger of requested radius or physics minimum
        return max(radius, min_safe_radius * 1.1)  # 10% safety margin
    
    def _validate_and_adjust_path(self, path: TrackPath) -> TrackPath:
        """Validate and adjust path for physics constraints."""
        from ..core.physics import velocity_from_height
        from .definition import analyze_path_properties
        
        print(f"  📊 Validating physics constraints...")
        
        # Quick analysis of path properties
        analysis = analyze_path_properties(path)
        min_radius = analysis['minimum_radius']
        
        print(f"  📏 Current min radius: {min_radius:.1f}mm")
        
        # Check if minimum radius is too small
        if min_radius < self.config.min_radius * 0.5:  # Less than half the intended minimum
            print(f"  ⚠️  Min radius {min_radius:.1f}mm < {self.config.min_radius * 0.5:.1f}mm (50% of target)")
            print(f"  🔧 Regenerating with higher smoothness...")
            
            from .definition import create_track_path
            
            # Extract control points from original path
            control_points = path.control_points
            
            # Try reducing the number of control points and increasing smoothness
            strategies = [
                (0.8, 0.8),  # Remove 20% of control points, high smoothness
                (0.6, 1.2),  # Remove 40% of control points, very high smoothness
                (0.5, 2.0),  # Remove 50% of control points, maximum smoothness
            ]
            
            for reduction_factor, smoothness in strategies:
                print(f"     Trying {int(reduction_factor*100)}% control points, smoothness = {smoothness}")
                
                # Reduce control points by selecting every nth point
                n = max(1, int(1.0 / reduction_factor))
                reduced_points = control_points[::n]
                
                # Ensure we have at least 3 points
                if len(reduced_points) < 3:
                    reduced_points = control_points[:3]
                
                adjusted_path = create_track_path(
                    control_points=reduced_points,
                    smoothness=smoothness,
                    n_samples=len(path.points)
                )
                
                adj_analysis = analyze_path_properties(adjusted_path)
                adj_min_radius = adj_analysis['minimum_radius']
                
                print(f"     New min radius: {adj_min_radius:.1f}mm ({len(reduced_points)} points)")
                
                if adj_min_radius >= self.config.min_radius * 0.3:  # At least 30% of target
                    print(f"  ✅ Improved path generated (min radius: {adj_min_radius:.1f}mm)")
                    return adjusted_path
            
            print(f"  ⚠️  Could not adequately improve minimum radius")
            
        else:
            print(f"  ✅ Minimum radius acceptable ({min_radius:.1f}mm >= {self.config.min_radius * 0.5:.1f}mm)")
        
        return path


def create_configurable_track(
    config: Optional[CurveGeneratorConfig] = None,
    random_seed: Optional[int] = None,
    **kwargs
) -> Tuple[TrackPath, CurveGeneratorConfig]:
    """
    Create a track with configurable curve generation.
    
    Args:
        config: Complete curve generation configuration
        random_seed: Seed for reproducible generation
        **kwargs: Individual config overrides
        
    Returns:
        Tuple of (TrackPath, CurveGeneratorConfig used)
    """
    if config is None:
        config = CurveGeneratorConfig()
    
    # Apply any keyword overrides
    for key, value in kwargs.items():
        if hasattr(config, key):
            setattr(config, key, value)
    
    generator = CurveGenerator(config, random_seed)
    path = generator.generate_track()
    
    return path, config


def create_preset_configurations() -> Dict[str, CurveGeneratorConfig]:
    """Create preset configurations for different track styles."""
    presets = {}
    
    # Gentle family-friendly track
    presets["gentle"] = CurveGeneratorConfig(
        total_length=1500.0,
        height_drop=200.0,
        num_major_curves=5,
        num_minor_curves=8,
        min_radius=120.0,
        max_radius=250.0,
        curve_density=0.2,
        randomness=0.1,
        curve_types=[CurveType.SERPENTINE, CurveType.WAVE],
        smooth_transitions=True
    )
    
    # Aggressive racing-style track
    presets["racing"] = CurveGeneratorConfig(
        total_length=2500.0,
        height_drop=400.0,
        num_major_curves=12,
        num_minor_curves=20,
        min_radius=100.0,  # Increased for physics safety
        max_radius=200.0,
        curve_density=0.6,
        randomness=0.4,
        max_lateral_g=2.5,  # More aggressive G-forces
        curve_types=[CurveType.CHICANE, CurveType.SERPENTINE, CurveType.SPIRAL, CurveType.ZIGZAG],
        max_banking_angle=60.0,
        smooth_transitions=False,
        enforce_physics=True
    )
    
    # Artistic/sculptural track
    presets["artistic"] = CurveGeneratorConfig(
        total_length=3000.0,
        height_drop=500.0,
        num_major_curves=8,
        num_minor_curves=15,
        min_radius=100.0,
        max_radius=300.0,
        curve_density=0.8,
        randomness=0.6,
        curve_types=[CurveType.SPIRAL, CurveType.HELIX, CurveType.FIGURE_EIGHT, CurveType.WAVE],
        max_banking_angle=45.0,
        include_loops=True
    )
    
    # Compact desk toy
    presets["compact"] = CurveGeneratorConfig(
        total_length=800.0,
        height_drop=150.0,
        width_envelope=300.0,
        depth_envelope=200.0,
        num_major_curves=4,
        num_minor_curves=6,
        min_radius=60.0,
        max_radius=120.0,
        curve_density=0.4,
        randomness=0.2,
        curve_types=[CurveType.SERPENTINE, CurveType.SPIRAL]
    )
    
    # Wild experimental track
    presets["experimental"] = CurveGeneratorConfig(
        total_length=4000.0,
        height_drop=600.0,
        num_major_curves=15,
        num_minor_curves=30,
        min_radius=120.0,  # Increased for high-speed physics safety
        max_radius=400.0,
        curve_density=0.9,
        randomness=0.8,
        max_lateral_g=4.0,  # Extreme G-forces
        curve_types=list(CurveType),  # All curve types
        max_banking_angle=55.0,
        include_loops=True,
        include_jumps=True,
        include_switchbacks=True,
        enforce_physics=True
    )
    
    return presets