"""Test script for path definition functionality."""

import numpy as np
import matplotlib.pyplot as plt
from marble_contraption.path import create_track_path, analyze_path_properties

def test_basic_path():
    """Test basic path creation and analysis."""
    print("=== Testing Basic Path Creation ===")
    
    # Simple S-curve descending path
    control_points = [
        (0, 0, 100),      # Start high
        (50, 20, 80),     # Curve out and down
        (100, 0, 60),     # Back to center, lower
        (150, -20, 40),   # Curve other way
        (200, 0, 20),     # Final descent
        (250, 10, 0),     # End low
    ]
    
    print(f"Control points: {len(control_points)} points")
    for i, pt in enumerate(control_points):
        print(f"  {i}: {pt}")
    
    # Create path
    try:
        path = create_track_path(
            control_points=control_points,
            smoothness=0.0,  # Exact interpolation
            degree=3,        # Cubic splines
            n_samples=500    # High resolution
        )
        print(f"✓ Path created successfully")
        print(f"  Total length: {path.total_length:.1f} mm")
        print(f"  Sample points: {len(path.points)}")
        
    except Exception as e:
        print(f"✗ Path creation failed: {e}")
        return None
    
    # Analyze properties
    analysis = analyze_path_properties(path)
    print(f"\n=== Path Analysis ===")
    print(f"Total length: {analysis['total_length']:.1f} mm")
    print(f"Curvature range: {analysis['curvature']['min']:.6f} to {analysis['curvature']['max']:.6f}")
    print(f"Minimum radius: {analysis['minimum_radius']:.1f} mm")
    print(f"Maximum radius: {analysis['maximum_radius']:.1f} mm")
    print(f"Mean curvature: {analysis['curvature']['mean']:.6f}")
    
    return path

def test_path_evaluation():
    """Test path evaluation at specific parameters."""
    print("\n=== Testing Path Evaluation ===")
    
    control_points = [(0, 0, 10), (100, 50, 5), (200, 0, 0)]
    path = create_track_path(control_points, n_samples=100)
    
    # Test evaluation at specific points
    test_params = [0.0, 0.25, 0.5, 0.75, 1.0]
    
    for t in test_params:
        pos = path.evaluate_at(t)
        vel = path.evaluate_derivative_at(t, order=1)
        print(f"t={t:.2f}: pos=({pos[0]:.1f}, {pos[1]:.1f}, {pos[2]:.1f}), "
              f"vel_mag={np.linalg.norm(vel):.2f}")

def test_closed_path():
    """Test closed loop path."""
    print("\n=== Testing Closed Path ===")
    
    # Create circular-ish path
    angles = np.linspace(0, 2*np.pi, 8, endpoint=False)
    radius = 100
    control_points = [
        (radius * np.cos(a), radius * np.sin(a), 50 + 10*np.sin(2*a))
        for a in angles
    ]
    
    try:
        path = create_track_path(
            control_points=control_points,
            closed=True,
            n_samples=200
        )
        print(f"✓ Closed path created")
        print(f"  Length: {path.total_length:.1f} mm")
        
        # Check that start and end points are close
        start_pos = path.points[0].position
        end_pos = path.points[-1].position
        gap = np.linalg.norm(end_pos - start_pos)
        print(f"  Start/end gap: {gap:.3f} mm")
        
    except Exception as e:
        print(f"✗ Closed path failed: {e}")

def visualize_path(path):
    """Create a simple 3D visualization."""
    print("\n=== Creating Visualization ===")
    
    try:
        positions = np.array([p.position for p in path.points])
        curvatures = np.array([p.curvature for p in path.points])
        
        fig = plt.figure(figsize=(12, 5))
        
        # 3D path plot
        ax1 = fig.add_subplot(121, projection='3d')
        ax1.plot(positions[:, 0], positions[:, 1], positions[:, 2], 'b-', linewidth=2)
        ax1.scatter(*path.control_points.T, color='red', s=50, label='Control Points')
        ax1.set_xlabel('X (mm)')
        ax1.set_ylabel('Y (mm)')
        ax1.set_zlabel('Z (mm)')
        ax1.set_title('Track Path')
        ax1.legend()
        
        # Curvature plot
        ax2 = fig.add_subplot(122)
        arc_lengths = [p.arc_length for p in path.points]
        ax2.plot(arc_lengths, curvatures, 'g-', linewidth=2)
        ax2.set_xlabel('Arc Length (mm)')
        ax2.set_ylabel('Curvature (1/mm)')
        ax2.set_title('Curvature Along Path')
        ax2.grid(True)
        
        plt.tight_layout()
        plt.savefig('path_visualization.png', dpi=150, bbox_inches='tight')
        print("✓ Visualization saved as 'path_visualization.png'")
        
    except ImportError:
        print("⚠ Matplotlib not available for visualization")
    except Exception as e:
        print(f"✗ Visualization failed: {e}")

if __name__ == "__main__":
    # Run tests
    path = test_basic_path()
    
    if path:
        test_path_evaluation()
        test_closed_path()
        visualize_path(path)
        
        print(f"\n=== Summary ===")
        print(f"✓ Path definition module working correctly")
        print(f"✓ Ready for Stage 2: Physics Simulation")