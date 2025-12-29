# Marble Contraption Generator - Architecture Design

## Overview

This document outlines the complete program flow for generating 3D-printable marble contraptions with:
- Parametric solid marble tracks (splines, constraints)
- Organic support structures (space colonization algorithm)
- SDF-based smooth blending at junctions
- Post-processing for slicing into printable cube segments

---

## Key Physics Equations

Before diving into the architecture, here are the core physics that drive track design:

### Banking Angle (for curves)
```
tan(θ) = v² / (r × g)

where:
  θ = bank angle (radians)
  v = marble velocity (m/s)
  r = curve radius (m)
  g = 9.81 m/s²
```

### Velocity at Any Point (energy conservation)
```
v = √(2 × g × Δh × η)

where:
  Δh = height drop from start (m)
  η  = efficiency factor (0.7-0.9 for rolling marble, accounts for friction + rotation)
  
Note: Rolling marble has rotational KE = (2/5)mv², so total KE = (7/10)mv²
      This means: v = √(10/7 × g × Δh) ≈ √(1.43 × g × Δh) for frictionless
```

### Minimum Curve Radius (to prevent derailment)
```
r_min = v² / (g × (tan(θ_max) + μ))

where:
  θ_max = maximum bank angle (typically 45-60°)
  μ     = friction coefficient (~0.3-0.5 for steel on plastic)
  
For a marble at velocity v with max 45° bank:
  r_min ≈ v² / (g × 1.3) ≈ v² / 12.7
```

### Critical Velocity for Loops
```
v_critical = √(r × g)

The marble must have at least this velocity at the TOP of a loop to maintain contact.
At loop entry (bottom), accounting for energy loss climbing:
  v_entry ≥ √(5 × r × g)  (for circular loop)
  v_entry ≥ √(2.5 × r × g) (for clothoid/teardrop loop)
```

### Minimum Drop Height for Features
```
For a loop of radius r:
  h_min = 2.5 × r  (clothoid) to 5 × r (circular)

For a curve at velocity v:
  h_required = v² / (2 × g × η)
```

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           USER INPUT                                        │
│  - Track path definitions (control points, splines)                         │
│  - Constraints (marble diameter, clearances, max overhang)                  │
│  - Print volume / cube size for segmentation                                │
│  - Special features (loops, jumps, switchbacks)                             │
└─────────────────────────────────┬───────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                     STAGE 1: PATH DEFINITION                                │
│                     Library: Build123d / CadQuery / scipy                   │
├─────────────────────────────────────────────────────────────────────────────┤
│  1.1 Define control points and tangent constraints                          │
│  1.2 Generate spline path (B-spline or NURBS)                               │
│  1.3 Compute path properties: length, curvature κ(t), torsion τ(t)          │
│  1.4 Identify special features (loops, drops, switchbacks)                  │
│  Output: Parametric path curve + curvature analysis                         │
└─────────────────────────────────┬───────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                     STAGE 2: PHYSICS SIMULATION                             │
│                     Library: numpy / scipy.integrate                        │
├─────────────────────────────────────────────────────────────────────────────┤
│  2.1 Compute velocity profile v(t) along path (energy conservation)         │
│  2.2 Calculate required banking angle θ(t) at each point                    │
│  2.3 Verify minimum radius constraints: r(t) ≥ v(t)²/(g×tan(θ_max))         │
│  2.4 Check loop/feature feasibility (critical velocity)                     │
│  2.5 Estimate friction losses and validate marble completes track           │
│  Output: v(t), θ(t), validation report, warnings                            │
└─────────────────────────────────┬───────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                     STAGE 3: COLLISION DETECTION                            │
│                     Library: trimesh / scipy.spatial / custom BVH           │
├─────────────────────────────────────────────────────────────────────────────┤
│  3.1 Sample track centerline at high resolution                             │
│  3.2 Build spatial index (BVH or KD-tree) of track segments                 │
│  3.3 For each segment, query nearby segments for intersection               │
│  3.4 Classify intersections:                                                │
│      - COLLISION: Illegal self-intersection → Error                         │
│      - SWITCHBACK: Intentional vertical drop → Mark as feature              │
│      - NEAR_MISS: Close but valid → Warning                                 │
│  3.5 Validate clearances (min gap = marble_diameter + tolerance)            │
│  Output: Collision report, switchback locations, clearance map              │
└─────────────────────────────────┬───────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                     STAGE 4: TRACK GENERATION                               │
│                     Library: CadQuery or Build123d                          │
├─────────────────────────────────────────────────────────────────────────────┤
│  4.1 Create channel cross-section profile                                   │
│  4.2 Apply banking rotation θ(t) to profile along path                      │
│  4.3 Sweep banked profile along spline                                      │
│  4.4 Add features: entry/exit funnels, connectors, switchback catchers      │
│  4.5 Extract attachment points for supports                                 │
│  Output: BREP solid + attachment point coordinates                          │
└─────────────────────────────────┬───────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                     STAGE 5: SUPPORT VOLUME DEFINITION                      │
├─────────────────────────────────────────────────────────────────────────────┤
│  5.1 Define floor plane / base surface                                      │
│  5.2 Create attractor distribution volume                                   │
│      - Cone/cylinder beneath each attachment point                          │
│      - Density gradient (denser near attachment points)                     │
│  5.3 Generate attractor point cloud                                         │
│  Output: Attractor points array, root position(s)                           │
└─────────────────────────────────┬───────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                     STAGE 6: SPACE COLONIZATION                             │
│                     Library: jomiq/space_col or custom                      │
├─────────────────────────────────────────────────────────────────────────────┤
│  6.1 Initialize tree from root position(s)                                  │
│  6.2 Configure parameters:                                                  │
│      - kill_distance: when to remove reached attractors                     │
│      - influence_radius: attractor pull range                               │
│      - step_size: branch segment length                                     │
│      - tropism: directional bias (e.g., upward toward track)                │
│  6.3 Run colonization iterations                                            │
│  6.4 Compute branch radii (Murray's law / pipe model)                       │
│  Output: Skeleton graph (nodes, edges, radii)                               │
└─────────────────────────────────┬───────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                     STAGE 7: SKELETON TO MESH                               │
│                     Library: trimesh                                        │
├─────────────────────────────────────────────────────────────────────────────┤
│  7.1 For each skeleton edge:                                                │
│      - Create cylinder/capsule primitive                                    │
│      - Apply tapering based on computed radii                               │
│      - Orient along edge direction                                          │
│  7.2 Boolean union all branch meshes                                        │
│  7.3 Add base plate geometry                                                │
│  Output: Support structure mesh (STL)                                       │
└─────────────────────────────────┬───────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                     STAGE 8: SDF BLENDING                                   │
│                     Library: libfive or Fidget                              │
├─────────────────────────────────────────────────────────────────────────────┤
│  8.1 Convert track mesh to SDF                                              │
│  8.2 Convert support mesh to SDF                                            │
│  8.3 Apply smooth union (smooth_min) at attachment zones                    │
│  8.4 Add organic fillets at base connections                                │
│  8.5 Mesh the final SDF                                                     │
│  Output: Unified organic mesh                                               │
└─────────────────────────────────┬───────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                     STAGE 9: CUBE SEGMENTATION                              │
│                     Library: trimesh + custom                               │
├─────────────────────────────────────────────────────────────────────────────┤
│  9.1 Compute model bounding box                                             │
│  9.2 Generate 3D grid of cutting planes                                     │
│  9.3 For each grid cell:                                                    │
│      - Boolean intersection with cube                                       │
│      - Add registration features (pins/holes, dovetails)                    │
│      - Generate unique ID / label                                           │
│  9.4 Export individual segment STLs                                         │
│  9.5 Generate assembly map / manifest                                       │
│  Output: Multiple STL files + assembly instructions                         │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Stage Details

### Stage 1: Path Definition

**Purpose**: Create the mathematical representation of the track centerline before generating geometry.

```python
import numpy as np
from scipy.interpolate import BSpline, splprep, splev
from dataclasses import dataclass
from typing import List, Tuple

@dataclass
class PathPoint:
    position: np.ndarray      # (x, y, z)
    tangent: np.ndarray       # direction at this point
    curvature: float          # 1/radius at this point
    arc_length: float         # distance from start

@dataclass  
class TrackPath:
    spline: BSpline
    points: List[PathPoint]
    total_length: float
    
def create_track_path(
    control_points: List[Tuple[float, float, float]],
    smoothness: float = 0.0
) -> TrackPath:
    """
    Create a smooth spline path through control points.
    
    Args:
        control_points: List of (x, y, z) waypoints
        smoothness: 0 = interpolate exactly, >0 = smooth approximation
    """
    pts = np.array(control_points)
    
    # Fit B-spline to points
    tck, u = splprep([pts[:,0], pts[:,1], pts[:,2]], s=smoothness, k=3)
    
    # Sample at high resolution for analysis
    n_samples = 1000
    u_fine = np.linspace(0, 1, n_samples)
    
    # Evaluate spline and derivatives
    positions = np.array(splev(u_fine, tck)).T
    velocities = np.array(splev(u_fine, tck, der=1)).T  # First derivative
    accelerations = np.array(splev(u_fine, tck, der=2)).T  # Second derivative
    
    # Compute path properties
    path_points = []
    arc_length = 0.0
    
    for i in range(n_samples):
        pos = positions[i]
        vel = velocities[i]
        acc = accelerations[i]
        
        # Tangent (unit vector)
        speed = np.linalg.norm(vel)
        tangent = vel / speed if speed > 0 else np.array([1, 0, 0])
        
        # Curvature: κ = |v × a| / |v|³
        cross = np.cross(vel, acc)
        curvature = np.linalg.norm(cross) / (speed ** 3) if speed > 0 else 0
        
        # Arc length (approximate)
        if i > 0:
            arc_length += np.linalg.norm(pos - positions[i-1])
        
        path_points.append(PathPoint(
            position=pos,
            tangent=tangent,
            curvature=curvature,
            arc_length=arc_length
        ))
    
    return TrackPath(
        spline=tck,
        points=path_points,
        total_length=arc_length
    )
```

---

### Stage 2: Physics Simulation

**Purpose**: Compute velocity and banking angle along the entire track, validate feasibility.

```python
import numpy as np
from dataclasses import dataclass
from typing import List, Optional
from enum import Enum

class ValidationStatus(Enum):
    OK = "ok"
    WARNING = "warning"
    ERROR = "error"

@dataclass
class PhysicsPoint:
    arc_length: float
    height: float
    velocity: float
    bank_angle: float          # radians
    centripetal_accel: float   # g's
    radius: float              # curvature radius (1/κ)
    min_radius: float          # minimum safe radius at this velocity

@dataclass
class ValidationIssue:
    status: ValidationStatus
    location: float            # arc length
    message: str
    suggestion: Optional[str] = None

class PhysicsSimulator:
    def __init__(
        self,
        marble_diameter: float = 0.016,  # 16mm marble
        efficiency: float = 0.85,         # Energy retention (friction + rolling)
        max_bank_angle: float = 50.0,     # degrees
        friction_coeff: float = 0.4,
        g: float = 9.81
    ):
        self.marble_d = marble_diameter
        self.eta = efficiency
        self.theta_max = np.radians(max_bank_angle)
        self.mu = friction_coeff
        self.g = g
    
    def simulate(self, path: 'TrackPath') -> Tuple[List[PhysicsPoint], List[ValidationIssue]]:
        """
        Simulate marble physics along the track path.
        Returns physics data at each point and any validation issues.
        """
        physics_points = []
        issues = []
        
        # Get starting height (first point)
        h_start = path.points[0].position[2]
        
        for pt in path.points:
            h = pt.position[2]
            delta_h = h_start - h  # Height dropped
            
            # Velocity from energy conservation
            # KE = η × m × g × Δh, and KE = (7/10)mv² for rolling sphere
            # v = √(10/7 × η × g × Δh)
            if delta_h > 0:
                v = np.sqrt((10/7) * self.eta * self.g * delta_h)
            else:
                # Going uphill - velocity decreases
                v_squared = (10/7) * self.eta * self.g * delta_h
                v = np.sqrt(max(0, v_squared))
            
            # Curvature radius
            radius = 1 / pt.curvature if pt.curvature > 1e-6 else float('inf')
            
            # Required bank angle: tan(θ) = v² / (r × g)
            if radius < float('inf') and v > 0:
                tan_theta = (v ** 2) / (radius * self.g)
                bank_angle = np.arctan(tan_theta)
            else:
                bank_angle = 0.0
            
            # Centripetal acceleration in g's
            if radius < float('inf'):
                centripetal_g = (v ** 2) / (radius * self.g)
            else:
                centripetal_g = 0.0
            
            # Minimum safe radius at this velocity
            # r_min = v² / (g × (tan(θ_max) + μ))
            min_radius = (v ** 2) / (self.g * (np.tan(self.theta_max) + self.mu))
            
            physics_points.append(PhysicsPoint(
                arc_length=pt.arc_length,
                height=h,
                velocity=v,
                bank_angle=bank_angle,
                centripetal_accel=centripetal_g,
                radius=radius,
                min_radius=min_radius
            ))
            
            # Validation checks
            if v < 0.1 and delta_h > 0.01:  # Marble stopped unexpectedly
                issues.append(ValidationIssue(
                    status=ValidationStatus.ERROR,
                    location=pt.arc_length,
                    message=f"Marble velocity too low ({v:.3f} m/s)",
                    suggestion="Increase starting height or reduce friction"
                ))
            
            if radius < min_radius and radius < float('inf'):
                issues.append(ValidationIssue(
                    status=ValidationStatus.ERROR,
                    location=pt.arc_length,
                    message=f"Curve too tight: radius {radius:.1f}mm < min {min_radius:.1f}mm",
                    suggestion=f"Increase curve radius to at least {min_radius:.1f}mm"
                ))
            
            if bank_angle > self.theta_max:
                issues.append(ValidationIssue(
                    status=ValidationStatus.WARNING,
                    location=pt.arc_length,
                    message=f"Bank angle {np.degrees(bank_angle):.1f}° exceeds max {np.degrees(self.theta_max):.1f}°",
                    suggestion="Reduce velocity or increase curve radius"
                ))
            
            if centripetal_g > 3.0:
                issues.append(ValidationIssue(
                    status=ValidationStatus.WARNING,
                    location=pt.arc_length,
                    message=f"High centripetal force: {centripetal_g:.1f}g",
                    suggestion="May cause marble to jump track"
                ))
        
        return physics_points, issues
    
    def validate_loop(
        self, 
        entry_velocity: float, 
        loop_radius: float,
        loop_type: str = "clothoid"
    ) -> ValidationIssue:
        """Validate that a loop is feasible."""
        # Critical velocity at top of loop
        v_critical = np.sqrt(loop_radius * self.g)
        
        # Velocity at top after climbing 2r (for clothoid) or 2r (circular)
        climb_height = 2 * loop_radius if loop_type == "clothoid" else 2 * loop_radius
        energy_at_top = 0.5 * entry_velocity**2 - self.g * climb_height * (1/self.eta)
        
        if energy_at_top < 0.5 * v_critical**2:
            return ValidationIssue(
                status=ValidationStatus.ERROR,
                location=0,
                message=f"Insufficient velocity for loop. Need {np.sqrt(5*loop_radius*self.g):.2f} m/s, have {entry_velocity:.2f} m/s",
                suggestion=f"Increase drop height before loop by {(0.5*v_critical**2 - energy_at_top)/(self.g*self.eta):.3f}m"
            )
        
        return ValidationIssue(
            status=ValidationStatus.OK,
            location=0,
            message="Loop is feasible"
        )
```

---

### Stage 3: Collision Detection

**Purpose**: Detect self-intersections and classify them as errors or intentional features.

```python
import numpy as np
from scipy.spatial import cKDTree
from dataclasses import dataclass
from typing import List, Tuple, Set
from enum import Enum

class IntersectionType(Enum):
    COLLISION = "collision"       # Illegal self-intersection
    SWITCHBACK = "switchback"     # Intentional vertical drop
    NEAR_MISS = "near_miss"       # Close but valid
    CLEAR = "clear"               # No issue

@dataclass
class Intersection:
    type: IntersectionType
    location_a: float             # Arc length of first point
    location_b: float             # Arc length of second point
    distance: float               # Actual distance between segments
    position: np.ndarray          # 3D position of intersection
    
@dataclass
class CollisionReport:
    intersections: List[Intersection]
    is_valid: bool
    switchback_locations: List[float]
    min_clearance: float

class CollisionDetector:
    def __init__(
        self,
        channel_radius: float,      # Half-width of track channel
        marble_diameter: float,
        min_clearance: float = 2.0, # mm additional clearance
        switchback_min_drop: float = 20.0,  # mm vertical drop for switchback
    ):
        self.channel_r = channel_radius
        self.marble_d = marble_diameter
        self.min_gap = marble_diameter + min_clearance
        self.switchback_drop = switchback_min_drop
    
    def detect(self, path: 'TrackPath') -> CollisionReport:
        """
        Detect all self-intersections and near-misses in the track.
        """
        positions = np.array([p.position for p in path.points])
        arc_lengths = np.array([p.arc_length for p in path.points])
        n_points = len(positions)
        
        # Build KD-tree for spatial queries
        tree = cKDTree(positions)
        
        # Query radius = channel diameter + marble + clearance
        query_radius = 2 * self.channel_r + self.min_gap
        
        intersections = []
        checked_pairs: Set[Tuple[int, int]] = set()
        min_clearance = float('inf')
        
        for i in range(n_points):
            # Find all points within query radius
            nearby_indices = tree.query_ball_point(positions[i], query_radius)
            
            for j in nearby_indices:
                # Skip self and already-checked pairs
                if j <= i:
                    continue
                    
                pair = (min(i, j), max(i, j))
                if pair in checked_pairs:
                    continue
                checked_pairs.add(pair)
                
                # Skip adjacent points (they're supposed to be close)
                arc_distance = abs(arc_lengths[j] - arc_lengths[i])
                if arc_distance < path.total_length * 0.05:  # Within 5% arc length
                    continue
                
                # Compute actual distance
                dist = np.linalg.norm(positions[j] - positions[i])
                min_clearance = min(min_clearance, dist)
                
                # Classify the intersection
                intersection_type = self._classify_intersection(
                    positions[i], positions[j],
                    arc_lengths[i], arc_lengths[j],
                    dist
                )
                
                if intersection_type != IntersectionType.CLEAR:
                    intersections.append(Intersection(
                        type=intersection_type,
                        location_a=arc_lengths[i],
                        location_b=arc_lengths[j],
                        distance=dist,
                        position=(positions[i] + positions[j]) / 2
                    ))
        
        # Check validity
        has_collisions = any(
            i.type == IntersectionType.COLLISION 
            for i in intersections
        )
        
        switchbacks = [
            i.location_b for i in intersections 
            if i.type == IntersectionType.SWITCHBACK
        ]
        
        return CollisionReport(
            intersections=intersections,
            is_valid=not has_collisions,
            switchback_locations=switchbacks,
            min_clearance=min_clearance
        )
    
    def _classify_intersection(
        self,
        pos_a: np.ndarray,
        pos_b: np.ndarray,
        arc_a: float,
        arc_b: float,
        distance: float
    ) -> IntersectionType:
        """Classify an intersection based on geometry."""
        
        # Check vertical separation
        z_diff = abs(pos_a[2] - pos_b[2])
        horizontal_dist = np.linalg.norm(pos_a[:2] - pos_b[:2])
        
        # If mostly vertical separation and enough drop, it's a switchback
        if z_diff > self.switchback_drop and horizontal_dist < self.channel_r * 3:
            return IntersectionType.SWITCHBACK
        
        # If actual collision (tracks would intersect)
        track_separation = distance - 2 * self.channel_r
        if track_separation < 0:
            return IntersectionType.COLLISION
        
        # If too close for marble to fit
        if track_separation < self.min_gap:
            # Could be intentional if vertical
            if z_diff > self.marble_d * 2:
                return IntersectionType.NEAR_MISS
            return IntersectionType.COLLISION
        
        return IntersectionType.CLEAR


class SwitchbackFeature:
    """
    Represents an intentional direction reversal where the marble
    drops from an upper track to a lower track going the opposite direction.
    """
    def __init__(
        self,
        upper_location: float,     # Arc length on upper track
        lower_location: float,     # Arc length on lower track  
        drop_height: float,        # Vertical distance
        catch_angle: float = 30.0  # Angle of catching ramp (degrees)
    ):
        self.upper_loc = upper_location
        self.lower_loc = lower_location
        self.drop_h = drop_height
        self.catch_angle = catch_angle
    
    def validate(self, upper_velocity: float) -> bool:
        """
        Validate the marble will land safely on the lower track.
        """
        g = 9.81
        
        # Time to fall
        t_fall = np.sqrt(2 * self.drop_h / g)
        
        # Horizontal distance traveled during fall
        horizontal_travel = upper_velocity * t_fall
        
        # Impact velocity (vertical component)
        v_impact = g * t_fall
        
        # Total impact velocity
        v_total = np.sqrt(upper_velocity**2 + v_impact**2)
        
        # Check if catching ramp angle is appropriate
        impact_angle = np.degrees(np.arctan2(v_impact, upper_velocity))
        
        # The catch angle should be close to the impact angle for smooth landing
        angle_diff = abs(impact_angle - self.catch_angle)
        
        return angle_diff < 20  # Within 20 degrees is acceptable
```

---

### Stage 4: Track Generation (CadQuery/Build123d)

**Recommended Library**: Build123d (more Pythonic) or CadQuery (larger community)

**Why BREP over mesh**: 
- Native spline/NURBS support for smooth paths
- Exact boolean operations
- Parametric constraints
- Direct STEP export for CAD interoperability

```python
# Example: Build123d track generation
from build123d import *

# Parameters
MARBLE_DIAMETER = 16.0  # mm
CHANNEL_RADIUS = MARBLE_DIAMETER / 2 + 1.0  # 1mm clearance
WALL_THICKNESS = 2.0

# Define track path
track_path = Spline(
    (0, 0, 100),      # Start high
    (50, 20, 80),     # Curve out
    (100, 0, 60),     # Back in
    (150, -20, 40),   # Curve other way
    (200, 0, 20),     # Final descent
    tangents=[...]    # Control tangent directions
)

# Create channel profile (U-shape or full tube)
with BuildSketch(Plane.XY) as profile:
    with BuildLine():
        Arc((-CHANNEL_RADIUS, 0), (0, -CHANNEL_RADIUS), (CHANNEL_RADIUS, 0))
        Line((CHANNEL_RADIUS, 0), (CHANNEL_RADIUS, WALL_THICKNESS))
        Line((CHANNEL_RADIUS, WALL_THICKNESS), (-CHANNEL_RADIUS, WALL_THICKNESS))
        Line((-CHANNEL_RADIUS, WALL_THICKNESS), (-CHANNEL_RADIUS, 0))
    make_face()

# Sweep along path
with BuildPart() as track:
    sweep(profile, track_path)

# Extract attachment points (sample along path)
attachment_points = [
    track_path.position_at(t) 
    for t in np.linspace(0, 1, 10)
]
```

**Key outputs**:
- `track_solid`: BREP solid geometry
- `attachment_points`: List of (x, y, z) tuples where supports should connect
- `attachment_normals`: Surface normals at attachment points (for blending)

---

### Stage 1.5: Track Validation & Physics Constraints

Before proceeding to support generation, the track must be validated for:
1. **Self-intersection** (geometry cannot pass through itself)
2. **Minimum radius** (marble must stay on track)
3. **Banking/superelevation** (prevent marble from flying off curves)
4. **Special features** (direction reversals, drops, jumps)

#### 1.5.1 Self-Intersection Detection

For swept surfaces along splines, self-intersection occurs when:
- The spline path crosses itself
- The swept profile overlaps due to tight curvature

**Approach: Bounding Volume Hierarchy (BVH) + Subdivision**

```python
import numpy as np
from scipy.spatial import cKDTree

class TrackValidator:
    def __init__(self, spline, profile_radius: float):
        self.spline = spline
        self.profile_radius = profile_radius
    
    def check_self_intersection(self, n_samples: int = 500) -> list:
        """
        Detect self-intersections using sampled centerline.
        Returns list of (t1, t2) parameter pairs where intersections occur.
        """
        # Sample points along spline
        t_values = np.linspace(0, 1, n_samples)
        points = np.array([self.spline.evaluate(t) for t in t_values])
        
        # Build KD-tree for fast proximity queries
        tree = cKDTree(points)
        
        intersections = []
        min_arc_distance = 10  # Minimum samples apart to consider
        
        for i, point in enumerate(points):
            # Find all points within 2x profile radius
            nearby = tree.query_ball_point(point, self.profile_radius * 2)
            
            for j in nearby:
                # Skip adjacent points (they're supposed to be close)
                if abs(i - j) < min_arc_distance:
                    continue
                
                # Check actual distance
                dist = np.linalg.norm(points[i] - points[j])
                if dist < self.profile_radius * 2:
                    intersections.append((t_values[i], t_values[j], dist))
        
        return intersections
    
    def check_curvature_vs_profile(self) -> list:
        """
        Check if curvature radius is smaller than profile radius.
        This would cause the swept surface to self-intersect.
        """
        violations = []
        t_values = np.linspace(0, 1, 200)
        
        for t in t_values:
            curvature = self.spline.curvature_at(t)
            if curvature > 0:
                radius_of_curvature = 1.0 / curvature
                if radius_of_curvature < self.profile_radius * 1.5:
                    violations.append({
                        't': t,
                        'curvature_radius': radius_of_curvature,
                        'profile_radius': self.profile_radius,
                        'position': self.spline.evaluate(t)
                    })
        
        return violations
```

**Advanced: Exact Intersection via Subdivision**

For production quality, use recursive bounding box subdivision:

```python
def detect_intersection_subdivision(spline, tol=0.001):
    """
    Recursively subdivide spline segments and check bounding box overlaps.
    Based on: "Self-intersection detection and elimination in freeform 
    curves and surfaces" (Pekerman et al., 2008)
    """
    def subdivide_and_check(seg1, seg2, depth=0, max_depth=10):
        # Get bounding boxes
        bb1 = seg1.bounding_box()
        bb2 = seg2.bounding_box()
        
        # No overlap = no intersection possible
        if not boxes_overlap(bb1, bb2):
            return []
        
        # Both segments small enough = potential intersection
        if seg1.length() < tol and seg2.length() < tol:
            return [(seg1.t_mid, seg2.t_mid)]
        
        # Subdivide larger segment and recurse
        if seg1.length() > seg2.length():
            left, right = seg1.split()
            return (subdivide_and_check(left, seg2, depth+1) + 
                    subdivide_and_check(right, seg2, depth+1))
        else:
            left, right = seg2.split()
            return (subdivide_and_check(seg1, left, depth+1) + 
                    subdivide_and_check(seg1, right, depth+1))
    
    # Compare all non-adjacent segment pairs
    segments = spline.to_bezier_segments()
    intersections = []
    
    for i, seg1 in enumerate(segments):
        for j, seg2 in enumerate(segments):
            if j <= i + 1:  # Skip self and adjacent
                continue
            intersections.extend(subdivide_and_check(seg1, seg2))
    
    return intersections
```

#### 1.5.2 Minimum Radius Constraint

The marble must not fly off the track. The minimum radius depends on:
- Marble velocity at that point
- Whether the curve is banked
- Friction coefficient

**Physics:**
```
Centripetal acceleration: a_c = v² / r
For marble to stay on track: a_c ≤ μg (flat) or a_c ≤ g·tan(θ) + μg (banked)
```

**Minimum radius calculation:**

```python
import numpy as np

class MarblePhysics:
    def __init__(
        self,
        marble_diameter: float = 16.0,  # mm
        marble_mass: float = 5.0,       # grams
        friction_coeff: float = 0.1,    # rolling friction
        gravity: float = 9810.0         # mm/s²
    ):
        self.diameter = marble_diameter
        self.mass = marble_mass
        self.mu = friction_coeff
        self.g = gravity
    
    def velocity_at_height(self, start_height: float, current_height: float) -> float:
        """
        Calculate velocity using energy conservation.
        Assumes marble starts from rest at start_height.
        v = sqrt(2 * g * delta_h)
        """
        delta_h = start_height - current_height
        if delta_h <= 0:
            return 0.0
        
        # Account for rotational kinetic energy of sphere
        # For solid sphere: v = sqrt(10/7 * g * h) instead of sqrt(2gh)
        return np.sqrt((10.0 / 7.0) * self.g * delta_h)
    
    def min_radius_flat(self, velocity: float, max_g: float = 1.5) -> float:
        """
        Minimum curve radius for flat (unbanked) track.
        Based on maximum lateral g-force the channel can contain.
        
        r_min = v² / (max_g * g)
        """
        if velocity <= 0:
            return 0.0
        return velocity ** 2 / (max_g * self.g)
    
    def min_radius_banked(self, velocity: float, bank_angle: float) -> float:
        """
        Minimum radius for banked curve at given velocity.
        For ideal banking (no friction needed):
        
        tan(θ) = v² / (r * g)
        r = v² / (g * tan(θ))
        """
        if velocity <= 0 or bank_angle <= 0:
            return 0.0
        return velocity ** 2 / (self.g * np.tan(np.radians(bank_angle)))
    
    def required_bank_angle(self, velocity: float, radius: float) -> float:
        """
        Calculate required bank angle for a given velocity and radius.
        
        θ = atan(v² / (r * g))
        """
        if radius <= 0:
            return 90.0  # Impossible curve
        return np.degrees(np.arctan(velocity ** 2 / (radius * self.g)))
    
    def validate_track_radii(
        self, 
        spline, 
        start_height: float,
        max_lateral_g: float = 2.0
    ) -> list:
        """
        Check all points along track for minimum radius violations.
        """
        violations = []
        t_values = np.linspace(0, 1, 200)
        
        for t in t_values:
            pos = spline.evaluate(t)
            height = pos[2]  # Assuming Z is up
            
            velocity = self.velocity_at_height(start_height, height)
            curvature = spline.curvature_at(t)
            
            if curvature > 0:
                actual_radius = 1.0 / curvature
                min_radius = self.min_radius_flat(velocity, max_lateral_g)
                
                if actual_radius < min_radius:
                    violations.append({
                        't': t,
                        'position': pos,
                        'velocity': velocity,
                        'actual_radius': actual_radius,
                        'min_radius': min_radius,
                        'required_bank': self.required_bank_angle(velocity, actual_radius)
                    })
        
        return violations
```

#### 1.5.3 Automatic Banking (Superelevation)

Bank the track profile based on local velocity and curvature:

```python
def compute_banking_along_track(
    spline,
    physics: MarblePhysics,
    start_height: float,
    channel_width: float,
    max_bank_angle: float = 45.0
) -> list:
    """
    Compute required bank angle at each point along the track.
    
    Superelevation formula:
    tan(θ) = v² / (r * g)
    
    Returns list of (t, bank_angle, position) tuples.
    """
    banking_data = []
    t_values = np.linspace(0, 1, 500)
    
    for t in t_values:
        pos = spline.evaluate(t)
        tangent = spline.tangent_at(t)
        normal = spline.normal_at(t)  # Principal normal (toward center of curvature)
        binormal = np.cross(tangent, normal)
        
        height = pos[2]
        velocity = physics.velocity_at_height(start_height, height)
        curvature = spline.curvature_at(t)
        
        if curvature > 0 and velocity > 0:
            radius = 1.0 / curvature
            ideal_bank = np.degrees(np.arctan(velocity ** 2 / (radius * physics.g)))
            
            # Clamp to maximum bank angle
            bank_angle = min(ideal_bank, max_bank_angle)
            
            # Determine bank direction from curve direction
            # Positive curvature = bank toward center
        else:
            bank_angle = 0.0
        
        banking_data.append({
            't': t,
            'position': pos,
            'bank_angle': bank_angle,
            'velocity': velocity,
            'tangent': tangent,
            'binormal': binormal  # Axis of rotation for banking
        })
    
    return banking_data


def apply_banking_to_profile(profile, banking_data):
    """
    Create a swept solid with varying bank angle along the path.
    
    In Build123d/CadQuery, this requires:
    1. Creating multiple cross-sections at different t values
    2. Each section rotated by the local bank angle around the tangent
    3. Lofting through the sections
    """
    from build123d import *
    
    sections = []
    
    for data in banking_data:
        # Create rotated profile at this position
        section = profile.copy()
        
        # Rotate around tangent vector by bank angle
        section.rotate(
            axis=data['tangent'],
            angle=data['bank_angle']
        )
        
        # Translate to position
        section.translate(data['position'])
        
        sections.append(section)
    
    # Loft through sections
    track = loft(sections)
    
    return track
```

#### 1.5.4 Special Track Features

**Direction Reversal (Marble Drop)**

A direction reversal allows the marble to change direction by dropping into a lower channel:

```python
class TrackFeatures:
    @staticmethod
    def create_drop_reversal(
        entry_point: tuple,
        exit_point: tuple,
        drop_height: float,
        channel_radius: float
    ):
        """
        Create a direction reversal where marble drops into lower track.
        
        Layout:
        ──────►           Entry track
              │
              ▼  Drop
              │
        ◄──────           Exit track (opposite direction)
        """
        from build123d import *
        
        # Entry ramp (marble rolls to edge)
        entry_ramp = create_ramp_to_edge(entry_point, channel_radius)
        
        # Catch basin at bottom
        basin_center = (
            (entry_point[0] + exit_point[0]) / 2,
            (entry_point[1] + exit_point[1]) / 2,
            entry_point[2] - drop_height
        )
        
        # Funnel to guide marble into exit track
        funnel = create_catch_funnel(
            center=basin_center,
            entry_radius=channel_radius * 2,
            exit_radius=channel_radius,
            height=drop_height * 0.3
        )
        
        # Exit track (direction reversed)
        exit_channel = create_channel_segment(basin_center, exit_point)
        
        return union(entry_ramp, funnel, exit_channel)
    
    @staticmethod
    def create_spiral_drop(
        center: tuple,
        start_height: float,
        end_height: float,
        turns: float,
        radius: float,
        channel_radius: float
    ):
        """
        Create a helical spiral descent.
        """
        from build123d import *
        
        # Parametric helix
        def helix_point(t):
            angle = t * turns * 2 * np.pi
            z = start_height + t * (end_height - start_height)
            x = center[0] + radius * np.cos(angle)
            y = center[1] + radius * np.sin(angle)
            return (x, y, z)
        
        # Create spline through helix points
        helix_points = [helix_point(t) for t in np.linspace(0, 1, int(turns * 20))]
        helix_spline = Spline(*helix_points)
        
        # Sweep channel profile
        with BuildSketch(Plane.XY) as profile:
            Circle(channel_radius)
        
        with BuildPart() as spiral:
            sweep(profile, helix_spline)
        
        return spiral
    
    @staticmethod
    def create_jump(
        launch_point: tuple,
        launch_angle: float,  # degrees above horizontal
        landing_radius: float,
        channel_radius: float,
        physics: MarblePhysics,
        start_height: float
    ):
        """
        Create a jump feature with launch ramp and catch basin.
        
        Uses projectile motion to calculate landing zone.
        """
        # Calculate launch velocity
        velocity = physics.velocity_at_height(start_height, launch_point[2])
        
        # Projectile motion
        vx = velocity * np.cos(np.radians(launch_angle))
        vz = velocity * np.sin(np.radians(launch_angle))
        
        # Time to land (simplified, assuming landing at same height)
        t_flight = 2 * vz / physics.g
        
        # Horizontal distance
        jump_distance = vx * t_flight
        
        # Landing point (along launch direction)
        # Simplified: assume launch in +X direction
        landing_point = (
            launch_point[0] + jump_distance,
            launch_point[1],
            launch_point[2]  # Same height for simplicity
        )
        
        # Create launch ramp
        ramp = create_launch_ramp(launch_point, launch_angle, channel_radius)
        
        # Create landing funnel (larger to catch marble)
        landing_funnel = create_catch_funnel(
            center=landing_point,
            entry_radius=landing_radius,
            exit_radius=channel_radius,
            height=channel_radius * 2
        )
        
        return {
            'launch_ramp': ramp,
            'landing_funnel': landing_funnel,
            'jump_distance': jump_distance,
            'flight_time': t_flight,
            'landing_point': landing_point
        }
```

#### 1.5.5 Constraint Solver Integration

For complex tracks, use a constraint solver to ensure all physics requirements are met:

```python
from scipy.optimize import minimize, NonlinearConstraint

class TrackOptimizer:
    def __init__(self, physics: MarblePhysics, start_height: float):
        self.physics = physics
        self.start_height = start_height
    
    def optimize_control_points(
        self,
        initial_points: list,
        fixed_points: list,  # Indices of points that cannot move
        constraints: dict
    ):
        """
        Optimize spline control points to satisfy constraints:
        - Minimum radius at all points
        - No self-intersection
        - Maximum bank angle limits
        - Height monotonicity (optional)
        """
        
        def objective(flat_points):
            """Minimize total track length (or other objective)."""
            points = flat_points.reshape(-1, 3)
            spline = create_spline(points)
            return spline.arc_length()
        
        def min_radius_constraint(flat_points):
            """All curvature radii must exceed minimum."""
            points = flat_points.reshape(-1, 3)
            spline = create_spline(points)
            
            violations = []
            for t in np.linspace(0, 1, 100):
                pos = spline.evaluate(t)
                vel = self.physics.velocity_at_height(self.start_height, pos[2])
                curvature = spline.curvature_at(t)
                
                if curvature > 0:
                    actual_r = 1.0 / curvature
                    min_r = self.physics.min_radius_flat(vel, constraints['max_g'])
                    violations.append(actual_r - min_r)  # Must be >= 0
                else:
                    violations.append(1.0)  # Straight section, always OK
            
            return min(violations)
        
        def no_intersection_constraint(flat_points):
            """Track must not self-intersect."""
            points = flat_points.reshape(-1, 3)
            spline = create_spline(points)
            
            # Sample points and check min distance
            samples = np.array([spline.evaluate(t) for t in np.linspace(0, 1, 200)])
            
            min_dist = float('inf')
            for i in range(len(samples)):
                for j in range(i + 20, len(samples)):  # Skip nearby points
                    dist = np.linalg.norm(samples[i] - samples[j])
                    min_dist = min(min_dist, dist)
            
            # Must be greater than 2x channel radius
            return min_dist - constraints['channel_radius'] * 2
        
        # Set up constraints
        radius_constraint = NonlinearConstraint(
            min_radius_constraint, 0, np.inf
        )
        intersection_constraint = NonlinearConstraint(
            no_intersection_constraint, 0, np.inf
        )
        
        # Flatten initial points
        x0 = np.array(initial_points).flatten()
        
        # Fixed point constraints (equality)
        # ... implementation depends on which points are fixed
        
        result = minimize(
            objective,
            x0,
            method='SLSQP',
            constraints=[radius_constraint, intersection_constraint]
        )
        
        return result.x.reshape(-1, 3)
```

---

### Stage 2: Support Volume Definition

Define where organic supports can grow. The volume should:
- Start from a base plane (floor / print bed)
- Extend toward track attachment points
- Allow natural branching patterns

```python
import numpy as np
from scipy.spatial import ConvexHull

def generate_attractor_volume(
    attachment_points: list,
    floor_z: float = 0,
    density: int = 50,  # attractors per attachment point
    cone_angle: float = 30,  # degrees
):
    """Generate attractor points in cones below attachment points."""
    attractors = []
    
    for pt in attachment_points:
        x, y, z = pt
        height = z - floor_z
        
        # Generate points in inverted cone
        for _ in range(density):
            # Random height within cone
            h = np.random.uniform(0, height)
            # Radius at this height (cone expands toward base)
            r_max = (height - h) * np.tan(np.radians(cone_angle))
            r = np.random.uniform(0, r_max)
            theta = np.random.uniform(0, 2 * np.pi)
            
            px = x + r * np.cos(theta)
            py = y + r * np.sin(theta)
            pz = floor_z + h
            
            attractors.append([px, py, pz])
    
    return np.array(attractors)
```

---

### Stage 3: Space Colonization

**Recommended Library**: `jomiq/space_col` or custom implementation

**Algorithm Parameters**:
| Parameter | Description | Typical Value |
|-----------|-------------|---------------|
| `kill_distance` | Remove attractor when branch gets this close | 2-5mm |
| `influence_radius` | How far attractors can pull branches | 20-50mm |
| `step_size` | Length of each branch segment | 2-5mm |
| `tropism` | Directional bias vector | (0, 0, 0.1) for upward |

```python
import SCA
from SCA.util import Param

def grow_supports(
    attractors: np.ndarray,
    root_position: np.ndarray,
    params: dict
) -> 'SpaceColony':
    """Run space colonization to generate support skeleton."""
    
    sca_params = Param(
        kill_distance=params.get('kill_distance', 3.0),
        influence_radius=params.get('influence_radius', 30.0),
        step_size=params.get('step_size', 3.0),
        tropism=params.get('tropism', np.array([0, 0, 0.05]))
    )
    
    tree = SCA.SpaceColony(
        points=attractors,
        parameters=sca_params,
        root_position=root_position,
        trunk_lim=5  # Min nodes before branching starts
    )
    
    # Iterate until done
    max_iterations = params.get('max_iterations', 500)
    tree.iterate(max_iterations)
    
    # Compute edge connectivity and radii
    tree.walk()
    
    return tree
```

**Branch Radius Calculation** (Murray's Law):
```python
def compute_radii(tree, min_radius=1.0, max_radius=5.0):
    """
    Murray's law: r_parent^3 = r_child1^3 + r_child2^3
    Terminal branches get min_radius, propagate up.
    """
    # Start from leaves
    for node in tree.leaves:
        node.radius = min_radius
    
    # Propagate to root
    for node in tree.nodes_reverse_bfs():
        if node.children:
            child_sum = sum(c.radius**3 for c in node.children)
            node.radius = min(child_sum ** (1/3), max_radius)
```

---

### Stage 4: Skeleton to Mesh

**Recommended Library**: trimesh

```python
import trimesh
import numpy as np

def skeleton_to_mesh(tree, segments_per_circle=12):
    """Convert skeleton graph to mesh geometry."""
    meshes = []
    
    for edge in tree.edges:
        start = edge.start_node.position
        end = edge.end_node.position
        r_start = edge.start_node.radius
        r_end = edge.end_node.radius
        
        # Create tapered cylinder (frustum)
        length = np.linalg.norm(end - start)
        direction = (end - start) / length
        
        # Use capsule for smoother junctions
        mesh = create_tapered_capsule(
            start, end, r_start, r_end, segments_per_circle
        )
        meshes.append(mesh)
    
    # Boolean union (use manifold or blender engine for robustness)
    combined = trimesh.boolean.union(meshes, engine='blender')
    
    return combined

def create_tapered_capsule(p0, p1, r0, r1, segments=12):
    """Create a capsule with different radii at each end."""
    # Implementation: create cylinder + spherical caps
    # Or use trimesh.creation.cylinder with transform
    direction = p1 - p0
    length = np.linalg.norm(direction)
    
    # Create cylinder aligned with Z
    cyl = trimesh.creation.cylinder(
        radius=r0,  # Will need to manually taper
        height=length,
        sections=segments
    )
    
    # TODO: Apply tapering by scaling vertices
    # TODO: Transform to align with direction
    
    return cyl
```

---

### Stage 5: SDF Blending

**Recommended Library**: libfive (more mature) or Fidget (faster)

**Purpose**: Create smooth, organic transitions at:
- Support-to-track attachment points
- Branch junctions (if not handled in mesh stage)
- Base plate connections

```python
# libfive approach (Python bindings)
from libfive.shape import *

def blend_supports_to_track(
    track_mesh_path: str,
    support_mesh_path: str,
    blend_radius: float = 5.0
) -> 'Shape':
    """
    Blend support structure into track using smooth union.
    """
    # Convert meshes to SDFs
    track_sdf = mesh_to_sdf(track_mesh_path)
    support_sdf = mesh_to_sdf(support_mesh_path)
    
    # Smooth union (organic blend)
    # k controls blend radius
    blended = smooth_union(track_sdf, support_sdf, k=blend_radius)
    
    return blended

def smooth_union(a, b, k):
    """
    Attempt at approximating a smooth blending of two SDFs.
    Note: this is GLSL-style pseudocode - actual libfive syntax differs
    """
    # smooth_min: h = max(k - abs(a-b), 0) / k
    #             return min(a, b) - h*h*k/4
    pass

# Alternative: Fidget approach
# Fidget is faster but has less mature Python bindings
# See: https://github.com/mkeeter/fidget
# Python bindings: https://github.com/alexneufeld/fidgetpy
```

**Mesh to SDF Options**:
1. **libfive**: Native support via `mesh_to_sdf()`
2. **OpenVDB**: `pip install pyopenvdb`, then `vdb.tools.meshToLevelSet()`
3. **trimesh**: `mesh.nearest.signed_distance()` (query-based, not a true SDF)

---

### Stage 6: Cube Segmentation

**Purpose**: Split large models into printable segments with registration features.

```python
import trimesh
import numpy as np
from typing import List, Tuple

class CubeSegmenter:
    def __init__(
        self,
        cube_size: float = 200.0,  # mm - typical print bed size
        overlap: float = 0.0,       # mm - overlap between segments
        registration: str = 'pins'  # 'pins', 'dovetail', or 'none'
    ):
        self.cube_size = cube_size
        self.overlap = overlap
        self.registration = registration
    
    def segment(self, mesh: trimesh.Trimesh) -> List[dict]:
        """
        Slice mesh into cube segments.
        Returns list of {mesh, grid_position, filename}
        """
        bounds = mesh.bounds
        min_corner = bounds[0]
        max_corner = bounds[1]
        
        # Calculate grid dimensions
        size = max_corner - min_corner
        grid_dims = np.ceil(size / self.cube_size).astype(int)
        
        segments = []
        
        for ix in range(grid_dims[0]):
            for iy in range(grid_dims[1]):
                for iz in range(grid_dims[2]):
                    # Calculate cube bounds
                    cube_min = min_corner + np.array([ix, iy, iz]) * self.cube_size
                    cube_max = cube_min + self.cube_size
                    
                    # Add overlap
                    cube_min -= self.overlap
                    cube_max += self.overlap
                    
                    # Create cutting box
                    cube = trimesh.creation.box(
                        bounds=[cube_min.tolist(), cube_max.tolist()]
                    )
                    
                    # Boolean intersection
                    try:
                        segment_mesh = trimesh.boolean.intersection(
                            [mesh, cube], engine='blender'
                        )
                    except Exception:
                        continue  # Empty intersection
                    
                    if segment_mesh.is_empty:
                        continue
                    
                    # Add registration features
                    if self.registration != 'none':
                        segment_mesh = self._add_registration(
                            segment_mesh, 
                            grid_pos=(ix, iy, iz),
                            grid_dims=grid_dims
                        )
                    
                    segments.append({
                        'mesh': segment_mesh,
                        'grid_position': (ix, iy, iz),
                        'filename': f'segment_{ix}_{iy}_{iz}.stl'
                    })
        
        return segments
    
    def _add_registration(
        self, 
        mesh: trimesh.Trimesh,
        grid_pos: Tuple[int, int, int],
        grid_dims: Tuple[int, int, int]
    ) -> trimesh.Trimesh:
        """Add pins/holes for alignment with neighbors."""
        ix, iy, iz = grid_pos
        
        # Pin parameters
        pin_radius = 3.0
        pin_height = 5.0
        pin_clearance = 0.2  # For holes
        
        # For each face that has a neighbor, add registration
        # +X face: add pins if ix < grid_dims[0]-1
        # -X face: add holes if ix > 0
        # Similarly for Y and Z
        
        # TODO: Implement pin/hole placement
        # This requires careful boolean operations
        
        return mesh
    
    def export_segments(
        self, 
        segments: List[dict], 
        output_dir: str
    ) -> str:
        """Export all segments and generate assembly manifest."""
        import os
        import json
        
        os.makedirs(output_dir, exist_ok=True)
        
        manifest = {
            'cube_size': self.cube_size,
            'segments': []
        }
        
        for seg in segments:
            filepath = os.path.join(output_dir, seg['filename'])
            seg['mesh'].export(filepath)
            
            manifest['segments'].append({
                'filename': seg['filename'],
                'grid_position': seg['grid_position'],
                'bounds': seg['mesh'].bounds.tolist()
            })
        
        # Write manifest
        manifest_path = os.path.join(output_dir, 'assembly_manifest.json')
        with open(manifest_path, 'w') as f:
            json.dump(manifest, f, indent=2)
        
        return manifest_path
```

---

## Complete Pipeline Example

```python
#!/usr/bin/env python3
"""
Marble Contraption Generator - Main Pipeline
"""

import numpy as np
from pathlib import Path

# Stage 1: Track Generation
from track_generator import create_track, extract_attachment_points

# Stage 2-3: Support Generation  
from support_generator import generate_attractor_volume, grow_supports

# Stage 4: Mesh Conversion
from mesh_utils import skeleton_to_mesh

# Stage 5: SDF Blending
from sdf_blender import blend_supports_to_track

# Stage 6: Segmentation
from segmenter import CubeSegmenter


def main():
    # === CONFIGURATION ===
    config = {
        # Track parameters
        'marble_diameter': 16.0,
        'channel_clearance': 1.0,
        'wall_thickness': 2.0,
        
        # Support parameters
        'floor_z': 0.0,
        'attractor_density': 50,
        'kill_distance': 3.0,
        'influence_radius': 30.0,
        'step_size': 3.0,
        
        # Blending parameters
        'blend_radius': 5.0,
        
        # Segmentation parameters
        'cube_size': 200.0,
        'registration': 'pins',
        
        # Output
        'output_dir': Path('./output')
    }
    
    config['output_dir'].mkdir(exist_ok=True)
    
    # === STAGE 1: TRACK GENERATION ===
    print("Stage 1: Generating track...")
    
    track_points = [
        (0, 0, 100),
        (50, 20, 80),
        (100, 0, 60),
        (150, -20, 40),
        (200, 0, 20),
    ]
    
    track_solid = create_track(
        control_points=track_points,
        marble_diameter=config['marble_diameter'],
        clearance=config['channel_clearance'],
        wall_thickness=config['wall_thickness']
    )
    
    attachment_points = extract_attachment_points(track_solid, n_points=10)
    
    # Export track mesh
    track_mesh_path = config['output_dir'] / 'track.stl'
    track_solid.export_stl(str(track_mesh_path))
    
    # === STAGE 2: SUPPORT VOLUME ===
    print("Stage 2: Defining support volume...")
    
    attractors = generate_attractor_volume(
        attachment_points=attachment_points,
        floor_z=config['floor_z'],
        density=config['attractor_density']
    )
    
    # === STAGE 3: SPACE COLONIZATION ===
    print("Stage 3: Growing support skeleton...")
    
    # Root at center of base
    root_pos = np.array([100, 0, config['floor_z']])
    
    tree = grow_supports(
        attractors=attractors,
        root_position=root_pos,
        params={
            'kill_distance': config['kill_distance'],
            'influence_radius': config['influence_radius'],
            'step_size': config['step_size'],
            'tropism': np.array([0, 0, 0.05])
        }
    )
    
    # === STAGE 4: SKELETON TO MESH ===
    print("Stage 4: Converting skeleton to mesh...")
    
    support_mesh = skeleton_to_mesh(tree)
    support_mesh_path = config['output_dir'] / 'supports.stl'
    support_mesh.export(str(support_mesh_path))
    
    # === STAGE 5: SDF BLENDING ===
    print("Stage 5: Blending with SDF...")
    
    blended_sdf = blend_supports_to_track(
        track_mesh_path=str(track_mesh_path),
        support_mesh_path=str(support_mesh_path),
        blend_radius=config['blend_radius']
    )
    
    # Mesh the SDF
    final_mesh_path = config['output_dir'] / 'contraption.stl'
    blended_sdf.save_mesh(str(final_mesh_path), resolution=0.5)
    
    # === STAGE 6: SEGMENTATION ===
    print("Stage 6: Segmenting for printing...")
    
    import trimesh
    final_mesh = trimesh.load(str(final_mesh_path))
    
    segmenter = CubeSegmenter(
        cube_size=config['cube_size'],
        registration=config['registration']
    )
    
    segments = segmenter.segment(final_mesh)
    
    segments_dir = config['output_dir'] / 'segments'
    manifest_path = segmenter.export_segments(segments, str(segments_dir))
    
    print(f"\nComplete! Generated {len(segments)} segments.")
    print(f"Assembly manifest: {manifest_path}")


if __name__ == '__main__':
    main()
```

---

## Dependencies

### Required
```
# Core geometry
build123d>=0.5.0        # or cadquery>=2.4
trimesh[easy]>=4.0.0
numpy>=1.24.0
scipy>=1.10.0

# Space colonization
# Install from: https://github.com/jomiq/space_col
# pip install git+https://github.com/jomiq/space_col.git

# SDF operations (choose one)
libfive                 # pip install libfive (if available)
# OR
fidgetpy               # pip install git+https://github.com/alexneufeld/fidgetpy.git
```

### Optional
```
# Better boolean operations
blender                 # For trimesh boolean engine
manifold3d>=2.0.0       # Alternative boolean engine

# Visualization
pyvista>=0.40.0
pythreejs>=2.4.0
```

---

## Future Enhancements

1. **Constraint Solver Integration**
   - Add geometric constraints (parallel, perpendicular, tangent)
   - Support for parametric relationships between features

2. **Multi-Path Tracks**
   - Branching marble paths
   - Merge/split junctions
   - Racing configurations

3. **Advanced Support Patterns**
   - Lattice infill options
   - Variable density based on load analysis
   - Topology optimization integration

4. **Print Optimization**
   - Automatic orientation per segment
   - Support structure generation for overhangs
   - Material usage estimation

5. **Interactive Design**
   - Real-time preview
   - Drag-and-drop track point editing
   - Parameter sliders with live update
