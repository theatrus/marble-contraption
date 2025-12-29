"""Stage 1: Path Definition - Create mathematical representations of track centerlines."""

import numpy as np
from dataclasses import dataclass
from typing import List, Tuple, Optional, Union
from scipy.interpolate import splprep, splev, BSpline
import warnings


@dataclass
class PathPoint:
    """Represents a point along the track path with computed properties."""
    position: np.ndarray      # (x, y, z) coordinates
    tangent: np.ndarray       # Unit tangent vector at this point
    curvature: float          # Curvature κ (1/radius) at this point
    torsion: float           # Torsion τ at this point
    arc_length: float        # Distance from start along the path
    parameter: float         # Spline parameter value (0 to 1)


@dataclass  
class TrackPath:
    """Complete track path with spline representation and sampled points."""
    control_points: np.ndarray    # Original control points
    tck: Tuple                    # Spline representation (t, c, k)
    points: List[PathPoint]       # High-resolution sampled points
    total_length: float           # Total arc length
    smoothness: float             # Smoothness parameter used
    degree: int                   # Spline degree
    
    def evaluate_at(self, t: float) -> np.ndarray:
        """Evaluate spline position at parameter t (0 to 1)."""
        return np.array(splev(t, self.tck))
    
    def evaluate_derivative_at(self, t: float, order: int = 1) -> np.ndarray:
        """Evaluate spline derivative at parameter t."""
        return np.array(splev(t, self.tck, der=order))
    
    def find_closest_point(self, query_point: np.ndarray) -> Tuple[PathPoint, float]:
        """Find the closest point on the path to a query point."""
        query_point = np.asarray(query_point)
        min_distance = float('inf')
        closest_point = self.points[0]
        closest_index = 0
        
        for i, point in enumerate(self.points):
            distance = np.linalg.norm(point.position - query_point)
            if distance < min_distance:
                min_distance = distance
                closest_point = point
                closest_index = i
                
        return closest_point, min_distance


class PathDefinitionError(Exception):
    """Raised when path definition fails."""
    pass


def create_track_path(
    control_points: Union[List[Tuple[float, float, float]], np.ndarray],
    smoothness: float = 0.0,
    degree: int = 3,
    n_samples: int = 1000,
    closed: bool = False,
    random_seed: Optional[int] = None
) -> TrackPath:
    """
    Create a smooth spline path through control points.
    
    Args:
        control_points: List of (x, y, z) waypoints or numpy array
        smoothness: Smoothing factor (0 = interpolate exactly, >0 = smooth approximation)
        degree: Spline degree (1=linear, 2=quadratic, 3=cubic, etc.)
        n_samples: Number of points to sample for analysis
        closed: Whether the path should be closed (loop)
        random_seed: Random seed for any stochastic operations (currently unused but future-proofing)
    
    Returns:
        TrackPath: Complete path representation
        
    Raises:
        PathDefinitionError: If path creation fails
    """
    # Set random seed if provided (for any future stochastic path operations)
    if random_seed is not None:
        np.random.seed(random_seed)
    # Convert and validate input
    pts = np.asarray(control_points, dtype=float)
    if pts.shape[1] != 3:
        raise PathDefinitionError(f"Control points must be 3D, got shape {pts.shape}")
    
    if len(pts) < 2:
        raise PathDefinitionError(f"Need at least 2 control points, got {len(pts)}")
    
    # Ensure minimum points for spline degree
    if len(pts) <= degree:
        warnings.warn(f"Only {len(pts)} points for degree {degree} spline. Reducing degree to {len(pts)-1}")
        degree = max(1, len(pts) - 1)
    
    try:
        # Fit B-spline to points
        # splprep returns (tck, u) where tck is the spline and u are parameter values
        if closed:
            # For closed curves, add periodicity
            tck, u = splprep([pts[:,0], pts[:,1], pts[:,2]], 
                            s=smoothness, k=degree, per=True)
        else:
            tck, u = splprep([pts[:,0], pts[:,1], pts[:,2]], 
                            s=smoothness, k=degree)
    except Exception as e:
        raise PathDefinitionError(f"Failed to create spline: {e}")
    
    # Sample at high resolution for analysis
    try:
        u_fine = np.linspace(0, 1, n_samples)
        
        # Evaluate spline and derivatives
        positions = np.array(splev(u_fine, tck)).T  # Shape: (n_samples, 3)
        velocities = np.array(splev(u_fine, tck, der=1)).T  # First derivative
        accelerations = np.array(splev(u_fine, tck, der=2)).T  # Second derivative
        
        # For torsion, we need the third derivative
        try:
            third_derivatives = np.array(splev(u_fine, tck, der=3)).T
        except:
            # If third derivative fails, set torsion to zero
            third_derivatives = np.zeros_like(accelerations)
            
    except Exception as e:
        raise PathDefinitionError(f"Failed to evaluate spline: {e}")
    
    # Compute path properties at each sample point
    path_points = []
    arc_length = 0.0
    
    for i in range(n_samples):
        pos = positions[i]
        vel = velocities[i]
        acc = accelerations[i]
        third_der = third_derivatives[i]
        
        # Tangent (unit vector)
        speed = np.linalg.norm(vel)
        if speed > 1e-10:
            tangent = vel / speed
        else:
            # Handle degenerate case
            if i > 0:
                tangent = path_points[i-1].tangent
            else:
                tangent = np.array([1.0, 0.0, 0.0])
        
        # Curvature: κ = |v × a| / |v|³
        if speed > 1e-10:
            cross = np.cross(vel, acc)
            curvature = np.linalg.norm(cross) / (speed ** 3)
        else:
            curvature = 0.0
        
        # Torsion: τ = (v × a) · a' / |v × a|²
        if speed > 1e-10 and curvature > 1e-10:
            cross = np.cross(vel, acc)
            cross_magnitude_sq = np.dot(cross, cross)
            if cross_magnitude_sq > 1e-10:
                torsion = np.dot(cross, third_der) / cross_magnitude_sq
            else:
                torsion = 0.0
        else:
            torsion = 0.0
        
        # Arc length (approximate using chord length)
        if i > 0:
            arc_length += np.linalg.norm(pos - positions[i-1])
        
        path_points.append(PathPoint(
            position=pos,
            tangent=tangent,
            curvature=curvature,
            torsion=torsion,
            arc_length=arc_length,
            parameter=u_fine[i]
        ))
    
    return TrackPath(
        control_points=pts,
        tck=tck,
        points=path_points,
        total_length=arc_length,
        smoothness=smoothness,
        degree=degree
    )


def analyze_path_properties(path: TrackPath) -> dict:
    """
    Analyze path properties for validation and reporting.
    
    Args:
        path: TrackPath to analyze
        
    Returns:
        Dictionary with analysis results
    """
    curvatures = [p.curvature for p in path.points]
    torsions = [p.torsion for p in path.points]
    speeds = []
    
    # Compute local speeds (derivative magnitudes)
    for i in range(1, len(path.points)):
        dt = path.points[i].parameter - path.points[i-1].parameter
        if dt > 0:
            ds = path.points[i].arc_length - path.points[i-1].arc_length
            speed = ds / dt
            speeds.append(speed)
    
    return {
        'total_length': path.total_length,
        'num_points': len(path.points),
        'curvature': {
            'min': min(curvatures),
            'max': max(curvatures),
            'mean': np.mean(curvatures),
            'std': np.std(curvatures)
        },
        'torsion': {
            'min': min(torsions),
            'max': max(torsions), 
            'mean': np.mean(torsions),
            'std': np.std(torsions)
        },
        'minimum_radius': 1.0 / max(curvatures) if max(curvatures) > 0 else float('inf'),
        'maximum_radius': 1.0 / min(curvatures) if min(curvatures) > 0 else float('inf'),
        'parameter_speed': {
            'min': min(speeds) if speeds else 0,
            'max': max(speeds) if speeds else 0,
            'mean': np.mean(speeds) if speeds else 0
        }
    }


def smooth_path_curvature(path: TrackPath, window_size: int = 5) -> TrackPath:
    """
    Apply smoothing to path curvature to reduce numerical noise.
    
    Args:
        path: Original path
        window_size: Size of smoothing window
        
    Returns:
        New TrackPath with smoothed curvature
    """
    # Apply moving average to curvature values
    curvatures = np.array([p.curvature for p in path.points])
    
    # Pad the array for boundary handling
    padded = np.pad(curvatures, window_size//2, mode='edge')
    
    # Apply moving average
    smoothed = np.convolve(padded, np.ones(window_size)/window_size, mode='valid')
    
    # Create new path points with smoothed curvature
    new_points = []
    for i, point in enumerate(path.points):
        new_point = PathPoint(
            position=point.position,
            tangent=point.tangent,
            curvature=smoothed[i],
            torsion=point.torsion,
            arc_length=point.arc_length,
            parameter=point.parameter
        )
        new_points.append(new_point)
    
    return TrackPath(
        control_points=path.control_points,
        tck=path.tck,
        points=new_points,
        total_length=path.total_length,
        smoothness=path.smoothness,
        degree=path.degree
    )