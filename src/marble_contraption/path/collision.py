"""Stage 3: Collision Detection - Detect and classify track self-intersections."""

import numpy as np
from dataclasses import dataclass
from typing import List, Set, Tuple, Optional, Dict
from enum import Enum
from scipy.spatial import cKDTree

from .definition import TrackPath


class IntersectionType(Enum):
    """Types of track intersections."""
    COLLISION = "collision"       # Illegal self-intersection
    SWITCHBACK = "switchback"     # Intentional vertical drop/reversal
    BRIDGE = "bridge"             # Track passes over/under another section
    NEAR_MISS = "near_miss"       # Close but valid clearance
    CLEAR = "clear"               # No intersection issue


@dataclass
class Intersection:
    """Represents a detected intersection between track segments."""
    type: IntersectionType
    location_a: float             # Arc length of first point
    location_b: float             # Arc length of second point
    position_a: np.ndarray        # 3D position of first point
    position_b: np.ndarray        # 3D position of second point
    distance: float               # Actual distance between segments
    clearance: float              # Available clearance for marble
    severity: float               # Severity score (0.0 = ok, 1.0 = critical)
    
    @property
    def center_position(self) -> np.ndarray:
        """Get the center position between the two intersection points."""
        return (self.position_a + self.position_b) / 2


@dataclass
class CollisionReport:
    """Complete collision detection report."""
    intersections: List[Intersection]
    is_valid: bool                # True if no illegal collisions
    collision_count: int          # Number of true collisions
    switchback_count: int         # Number of intentional switchbacks
    bridge_count: int             # Number of bridge crossings
    near_miss_count: int          # Number of close calls
    min_clearance: float          # Minimum clearance found anywhere
    critical_intersections: List[Intersection]  # Most severe issues


class CollisionDetector:
    """Detects and classifies track self-intersections using spatial indexing."""
    
    def __init__(
        self,
        marble_diameter: float,           # mm - marble size for clearance checks
        track_radius: float,              # mm - track channel radius
        min_clearance: float = 2.0,       # mm - additional safety clearance
        switchback_min_drop: float = 15.0, # mm - minimum drop for switchback
        bridge_min_gap: float = 20.0,     # mm - minimum gap for bridge crossing
    ):
        self.marble_d = marble_diameter
        self.track_r = track_radius
        self.min_clearance = min_clearance
        self.switchback_drop = switchback_min_drop
        self.bridge_gap = bridge_min_gap
        
        # Calculate minimum safe separation
        self.min_safe_distance = marble_diameter + min_clearance
        # Query radius for spatial search (conservative)
        self.query_radius = 2 * track_radius + marble_diameter + min_clearance * 2
    
    def detect_collisions(self, path: TrackPath) -> CollisionReport:
        """
        Perform complete collision detection on a track path.
        
        Args:
            path: TrackPath to analyze
            
        Returns:
            CollisionReport with all detected intersections
        """
        print(f"🔍 Running collision detection...")
        print(f"  Track points: {len(path.points)}")
        print(f"  Query radius: {self.query_radius:.1f}mm")
        
        # Extract positions and build spatial index
        positions = np.array([p.position for p in path.points])
        arc_lengths = np.array([p.arc_length for p in path.points])
        
        # Build KD-tree for fast spatial queries
        tree = cKDTree(positions)
        
        intersections = []
        checked_pairs: Set[Tuple[int, int]] = set()
        min_clearance = float('inf')
        
        n_points = len(positions)
        print(f"  Checking {n_points} points for intersections...")
        
        for i in range(n_points):
            # Find all points within query radius
            nearby_indices = tree.query_ball_point(positions[i], self.query_radius)
            
            for j in nearby_indices:
                # Skip self and already-checked pairs
                if j <= i:
                    continue
                    
                pair = (i, j)
                if pair in checked_pairs:
                    continue
                checked_pairs.add(pair)
                
                # Skip adjacent points along the path (they're supposed to be close)
                if self._are_path_adjacent(i, j, n_points, max_gap=20):
                    continue
                
                # Calculate actual distance
                distance = np.linalg.norm(positions[j] - positions[i])
                
                # Check if this is close enough to matter
                if distance > self.query_radius:
                    continue
                
                # Calculate clearance available for marble passage
                clearance = self._calculate_clearance(distance)
                min_clearance = min(min_clearance, clearance)
                
                # Classify the intersection
                intersection_type, severity = self._classify_intersection(
                    pos_a=positions[i],
                    pos_b=positions[j],
                    arc_a=arc_lengths[i], 
                    arc_b=arc_lengths[j],
                    distance=distance,
                    clearance=clearance
                )
                
                # Only record significant intersections
                if intersection_type != IntersectionType.CLEAR:
                    intersections.append(Intersection(
                        type=intersection_type,
                        location_a=arc_lengths[i],
                        location_b=arc_lengths[j],
                        position_a=positions[i],
                        position_b=positions[j],
                        distance=distance,
                        clearance=clearance,
                        severity=severity
                    ))
        
        # Analyze results
        collision_count = sum(1 for i in intersections if i.type == IntersectionType.COLLISION)
        switchback_count = sum(1 for i in intersections if i.type == IntersectionType.SWITCHBACK)
        bridge_count = sum(1 for i in intersections if i.type == IntersectionType.BRIDGE)
        near_miss_count = sum(1 for i in intersections if i.type == IntersectionType.NEAR_MISS)
        
        # Find critical intersections (high severity)
        critical_intersections = [i for i in intersections if i.severity > 0.7]
        
        is_valid = collision_count == 0
        
        print(f"  ✓ Detection complete:")
        print(f"    Intersections found: {len(intersections)}")
        print(f"    Collisions: {collision_count}")
        print(f"    Switchbacks: {switchback_count}")
        print(f"    Bridges: {bridge_count}")
        print(f"    Near misses: {near_miss_count}")
        print(f"    Min clearance: {min_clearance:.1f}mm")
        print(f"    Valid: {'✅' if is_valid else '❌'}")
        
        return CollisionReport(
            intersections=intersections,
            is_valid=is_valid,
            collision_count=collision_count,
            switchback_count=switchback_count,
            bridge_count=bridge_count,
            near_miss_count=near_miss_count,
            min_clearance=min_clearance,
            critical_intersections=critical_intersections
        )
    
    def _are_path_adjacent(self, i: int, j: int, n_points: int, max_gap: int = 20) -> bool:
        """Check if two point indices are adjacent along the path."""
        # Direct adjacency
        if abs(i - j) <= max_gap:
            return True
        
        # Wrap-around adjacency (for closed loops)
        if min(i, j) < max_gap and max(i, j) > n_points - max_gap:
            return True
            
        return False
    
    def _calculate_clearance(self, center_distance: float) -> float:
        """Calculate available clearance for marble passage."""
        # Available space = distance between track centers - both track radii
        track_separation = center_distance - 2 * self.track_r
        return track_separation
    
    def _classify_intersection(
        self,
        pos_a: np.ndarray,
        pos_b: np.ndarray,
        arc_a: float,
        arc_b: float,
        distance: float,
        clearance: float
    ) -> Tuple[IntersectionType, float]:
        """
        Classify an intersection and assign severity score.
        
        Returns:
            Tuple of (IntersectionType, severity_score)
            severity_score: 0.0 = no issue, 1.0 = critical
        """
        # Calculate geometric properties
        z_diff = abs(pos_a[2] - pos_b[2])
        horizontal_dist = np.linalg.norm(pos_a[:2] - pos_b[:2])
        
        # 1. Check for actual collision (tracks would physically intersect)
        if clearance < 0:
            severity = 1.0  # Critical - tracks actually intersect
            return IntersectionType.COLLISION, severity
        
        # 2. Check for insufficient marble clearance
        if clearance < self.min_safe_distance:
            # Could be intentional (switchback/bridge) if sufficient vertical separation
            if z_diff > self.switchback_drop:
                # Sufficient vertical separation - classify by intent
                if z_diff > self.bridge_gap and horizontal_dist < self.track_r * 4:
                    # High vertical separation, close horizontally = bridge
                    severity = 0.2  # Low severity - intentional feature
                    return IntersectionType.BRIDGE, severity
                else:
                    # Moderate separation = switchback
                    severity = 0.1  # Very low severity - intentional feature  
                    return IntersectionType.SWITCHBACK, severity
            else:
                # Insufficient clearance and insufficient vertical separation = collision
                severity = 0.8 + (self.min_safe_distance - clearance) / self.min_safe_distance * 0.2
                return IntersectionType.COLLISION, severity
        
        # 3. Check for near miss (close but safe)
        if clearance < self.min_safe_distance * 2:
            severity = 0.3 + (self.min_safe_distance * 2 - clearance) / (self.min_safe_distance * 2) * 0.3
            return IntersectionType.NEAR_MISS, severity
        
        # 4. Sufficient clearance - no issue
        return IntersectionType.CLEAR, 0.0


class SwitchbackFeature:
    """
    Represents an intentional direction reversal where the marble drops from 
    an upper track to a lower track going in the opposite direction.
    """
    
    def __init__(
        self,
        upper_location: float,        # Arc length on upper track
        lower_location: float,        # Arc length on lower track
        drop_height: float,           # Vertical distance
        horizontal_offset: float,     # Horizontal offset
        catch_length: float = 50.0,   # Length of catching section (mm)
    ):
        self.upper_loc = upper_location
        self.lower_loc = lower_location
        self.drop_h = drop_height
        self.horizontal_offset = horizontal_offset
        self.catch_length = catch_length
    
    def validate_physics(
        self, 
        upper_velocity: float,
        gravity: float = 9.81
    ) -> Dict[str, float]:
        """
        Validate the physics of the switchback drop.
        
        Args:
            upper_velocity: Velocity when marble leaves upper track (m/s)
            gravity: Gravitational acceleration (m/s²)
            
        Returns:
            Dictionary with physics analysis
        """
        # Convert to meters for physics calculations
        drop_h_m = self.drop_h / 1000.0
        offset_m = self.horizontal_offset / 1000.0
        
        # Time to fall
        t_fall = np.sqrt(2 * drop_h_m / gravity)
        
        # Horizontal distance traveled during fall
        horizontal_travel = upper_velocity * t_fall
        
        # Impact velocity components
        v_impact_vertical = gravity * t_fall
        v_impact_horizontal = upper_velocity
        v_impact_total = np.sqrt(v_impact_horizontal**2 + v_impact_vertical**2)
        
        # Impact angle (degrees from horizontal)
        impact_angle = np.degrees(np.arctan2(v_impact_vertical, v_impact_horizontal))
        
        # Check if marble lands in catch zone
        landing_error = abs(horizontal_travel - offset_m)
        catch_zone_radius = self.catch_length / 2000.0  # Convert to meters, divide by 2 for radius
        
        will_catch = landing_error < catch_zone_radius
        
        return {
            'fall_time': t_fall,
            'horizontal_travel': horizontal_travel * 1000,  # Convert back to mm
            'impact_velocity': v_impact_total,
            'impact_angle': impact_angle,
            'landing_error': landing_error * 1000,  # Convert back to mm
            'will_catch': will_catch,
            'catch_margin': (catch_zone_radius - landing_error) * 1000  # mm
        }


def analyze_collision_report(report: CollisionReport) -> Dict:
    """
    Analyze a collision report and provide detailed insights.
    
    Args:
        report: CollisionReport to analyze
        
    Returns:
        Dictionary with analysis results
    """
    analysis = {
        'summary': {
            'is_valid': report.is_valid,
            'total_intersections': len(report.intersections),
            'collision_count': report.collision_count,
            'switchback_count': report.switchback_count,
            'bridge_count': report.bridge_count,
            'near_miss_count': report.near_miss_count,
            'min_clearance': report.min_clearance,
            'critical_count': len(report.critical_intersections)
        },
        'severity_distribution': {},
        'location_analysis': {},
        'recommendations': []
    }
    
    # Analyze severity distribution
    if report.intersections:
        severities = [i.severity for i in report.intersections]
        analysis['severity_distribution'] = {
            'min': min(severities),
            'max': max(severities),
            'mean': np.mean(severities),
            'high_severity_count': sum(1 for s in severities if s > 0.7)
        }
        
        # Analyze locations of issues
        collision_locations = [i.location_a for i in report.intersections 
                             if i.type == IntersectionType.COLLISION]
        if collision_locations:
            analysis['location_analysis']['collision_zones'] = {
                'first_collision': min(collision_locations),
                'last_collision': max(collision_locations),
                'collision_span': max(collision_locations) - min(collision_locations)
            }
    
    # Generate recommendations
    if report.collision_count > 0:
        analysis['recommendations'].append(
            f"Fix {report.collision_count} track collision(s) by increasing curve radii or adjusting path"
        )
    
    if report.min_clearance < 18:  # Less than typical marble diameter
        analysis['recommendations'].append(
            f"Increase track separation - minimum clearance is only {report.min_clearance:.1f}mm"
        )
    
    if len(report.critical_intersections) > 0:
        analysis['recommendations'].append(
            f"Address {len(report.critical_intersections)} critical intersection(s) immediately"
        )
    
    if report.switchback_count > 0:
        analysis['recommendations'].append(
            f"Validate physics for {report.switchback_count} switchback feature(s)"
        )
    
    return analysis


def create_collision_test_track() -> TrackPath:
    """Create a track specifically designed to test collision detection."""
    from .definition import create_track_path
    
    # Design a track with intentional intersections for testing
    control_points = [
        # Start
        (0, 0, 100),
        (100, 0, 90),
        
        # Create a figure-8 pattern (intentional intersection)
        (200, 50, 80),    # Right side of first loop
        (250, 100, 70),   # Top of first loop
        (300, 50, 60),    # Back toward center
        (350, 0, 50),     # Center crossing point
        (400, -50, 40),   # Left side of second loop
        (450, -100, 30),  # Bottom of second loop
        (500, -50, 20),   # Back toward center
        (550, 0, 10),     # Center crossing point again
        
        # Exit
        (600, 0, 0),
    ]
    
    return create_track_path(
        control_points=control_points,
        smoothness=0.1,
        n_samples=400
    )