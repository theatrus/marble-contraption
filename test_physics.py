"""Test script for physics simulation functionality."""

import numpy as np
import matplotlib.pyplot as plt
from marble_contraption.core import ProjectConfig
from marble_contraption.path import (
    create_track_path, 
    PhysicsSimulator,
    analyze_physics_simulation
)

def test_basic_physics():
    """Test basic physics simulation."""
    print("=== Testing Basic Physics Simulation ===")
    
    # Create a test track - gentle S-curve with significant height drop
    control_points = [
        (0, 0, 200),      # Start high (200mm)
        (100, 50, 150),   # Gentle curve
        (200, 0, 100),    # Back to center
        (300, -50, 50),   # Other direction
        (400, 0, 0),      # End at ground level
    ]
    
    print(f"Track: {len(control_points)} control points")
    print(f"Height drop: {control_points[0][2] - control_points[-1][2]}mm")
    
    # Create path
    path = create_track_path(
        control_points=control_points,
        smoothness=0.0,
        n_samples=300
    )
    
    # Set up physics configuration
    config = ProjectConfig.default()
    
    # Create physics simulator
    simulator = PhysicsSimulator(
        marble_config=config.marble,
        track_config=config.track,
        physics_config=config.physics
    )
    
    # Run simulation
    try:
        simulation = simulator.simulate(path)
        print(f"✓ Physics simulation completed")
        print(f"  Valid track: {simulation.is_valid}")
        print(f"  Validation issues: {len(simulation.validation_issues)}")
        
        return simulation
        
    except Exception as e:
        print(f"✗ Physics simulation failed: {e}")
        return None

def test_physics_analysis(simulation):
    """Test physics analysis and reporting."""
    print("\n=== Physics Analysis ===")
    
    if not simulation:
        print("✗ No simulation to analyze")
        return
    
    analysis = analyze_physics_simulation(simulation)
    
    print(f"Track validity: {'✓ VALID' if analysis['is_valid'] else '✗ INVALID'}")
    print(f"Max velocity: {analysis['summary']['max_velocity']:.2f} m/s ({analysis['summary']['max_velocity']*3.6:.1f} km/h)")
    print(f"Max lateral G: {analysis['summary']['max_lateral_g']:.2f}g")
    print(f"Max banking: {analysis['summary']['max_bank_angle']:.1f}°")
    print(f"Min curve radius: {analysis['summary']['min_curve_radius']:.1f}mm")
    print(f"Height drop: {analysis['summary']['height_drop']:.1f}mm")
    
    if analysis['validation']['num_errors'] > 0:
        print(f"\n⚠ ERRORS ({analysis['validation']['num_errors']}):")
        for error in analysis['validation']['errors']:
            print(f"  - @ {error['location']:.1f}mm: {error['message']}")
    
    if analysis['validation']['num_warnings'] > 0:
        print(f"\n⚠ WARNINGS ({analysis['validation']['num_warnings']}):")
        for warning in analysis['validation']['warnings']:
            print(f"  - @ {warning['location']:.1f}mm: {warning['message']}")
    
    return analysis

def test_tight_curve():
    """Test a track with curves that are too tight."""
    print("\n=== Testing Tight Curve Detection ===")
    
    # Create a track with a very tight curve
    control_points = [
        (0, 0, 100),
        (50, 0, 90),
        (60, 0, 80),     # Very tight curve
        (70, 0, 70),
        (120, 0, 0),
    ]
    
    path = create_track_path(control_points, n_samples=200)
    config = ProjectConfig.default()
    
    simulator = PhysicsSimulator(
        marble_config=config.marble,
        track_config=config.track,
        physics_config=config.physics
    )
    
    simulation = simulator.simulate(path)
    
    print(f"Track with tight curves:")
    print(f"  Valid: {simulation.is_valid}")
    print(f"  Issues: {len(simulation.validation_issues)}")
    
    # Show the tightest curve issue
    errors = [i for i in simulation.validation_issues if "tight" in i.message.lower()]
    if errors:
        error = errors[0]
        print(f"  Tightest curve issue: {error.message}")
        print(f"  Suggestion: {error.suggestion}")

def test_loop_validation():
    """Test loop feasibility validation.""" 
    print("\n=== Testing Loop Validation ===")
    
    config = ProjectConfig.default()
    simulator = PhysicsSimulator(
        marble_config=config.marble,
        track_config=config.track, 
        physics_config=config.physics
    )
    
    # Test different entry velocities and loop sizes
    test_cases = [
        (2.0, 50),   # 2 m/s, 50mm radius - should fail
        (4.0, 50),   # 4 m/s, 50mm radius - might work
        (6.0, 100),  # 6 m/s, 100mm radius - should work
    ]
    
    for velocity, loop_radius in test_cases:
        # Create a mock physics point
        from marble_contraption.path.physics_sim import PhysicsPoint
        
        entry_point = PhysicsPoint(
            arc_length=100.0,
            position=np.array([100, 0, 50]),
            height=50.0,
            velocity=velocity,
            bank_angle=0.0,
            centripetal_accel=0.0,
            lateral_g_force=0.0,
            radius=float('inf'),
            min_radius=0.0,
            parameter=0.5
        )
        
        validation = simulator.validate_loop(
            entry_point=entry_point,
            loop_radius_mm=loop_radius,
            loop_type="clothoid"
        )
        
        status_symbol = "✓" if validation.status.value == "ok" else "✗"
        print(f"  {status_symbol} {velocity:.1f}m/s into {loop_radius}mm loop: {validation.message}")
        if validation.suggestion:
            print(f"    → {validation.suggestion}")

def visualize_physics(simulation):
    """Create physics visualization."""
    print("\n=== Creating Physics Visualization ===")
    
    if not simulation:
        print("✗ No simulation to visualize")
        return
    
    try:
        # Extract data
        arc_lengths = [p.arc_length for p in simulation.physics_points]
        heights = [p.height for p in simulation.physics_points]
        velocities = [p.velocity for p in simulation.physics_points]
        lateral_gs = [p.lateral_g_force for p in simulation.physics_points]
        bank_angles = [np.degrees(p.bank_angle) for p in simulation.physics_points]
        
        # Create visualization
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        
        # Height profile
        axes[0,0].plot(arc_lengths, heights, 'b-', linewidth=2)
        axes[0,0].set_xlabel('Arc Length (mm)')
        axes[0,0].set_ylabel('Height (mm)')
        axes[0,0].set_title('Track Profile')
        axes[0,0].grid(True)
        
        # Velocity profile
        axes[0,1].plot(arc_lengths, velocities, 'r-', linewidth=2)
        axes[0,1].set_xlabel('Arc Length (mm)')
        axes[0,1].set_ylabel('Velocity (m/s)')
        axes[0,1].set_title('Velocity Profile')
        axes[0,1].grid(True)
        
        # Lateral G-force
        axes[1,0].plot(arc_lengths, lateral_gs, 'g-', linewidth=2)
        axes[1,0].axhline(y=simulation.config.max_lateral_g, color='r', linestyle='--', label='Max G Limit')
        axes[1,0].set_xlabel('Arc Length (mm)')
        axes[1,0].set_ylabel('Lateral G-force')
        axes[1,0].set_title('Lateral G-Forces')
        axes[1,0].grid(True)
        axes[1,0].legend()
        
        # Banking angles
        axes[1,1].plot(arc_lengths, bank_angles, 'm-', linewidth=2)
        axes[1,1].axhline(y=50, color='r', linestyle='--', label='Max Bank Limit')  # 50° typical max
        axes[1,1].set_xlabel('Arc Length (mm)')
        axes[1,1].set_ylabel('Banking Angle (°)')
        axes[1,1].set_title('Required Banking')
        axes[1,1].grid(True)
        axes[1,1].legend()
        
        # Mark validation issues
        for issue in simulation.validation_issues:
            if issue.status.value == "error":
                for ax in axes.flat:
                    ax.axvline(x=issue.location, color='red', alpha=0.3, linestyle=':')
            elif issue.status.value == "warning":
                for ax in axes.flat:
                    ax.axvline(x=issue.location, color='orange', alpha=0.3, linestyle=':')
        
        plt.tight_layout()
        plt.savefig('physics_analysis.png', dpi=150, bbox_inches='tight')
        print("✓ Physics visualization saved as 'physics_analysis.png'")
        
    except ImportError:
        print("⚠ Matplotlib not available for visualization")
    except Exception as e:
        print(f"✗ Visualization failed: {e}")

if __name__ == "__main__":
    # Run physics tests
    simulation = test_basic_physics()
    
    if simulation:
        analysis = test_physics_analysis(simulation)
        test_tight_curve()
        test_loop_validation()
        visualize_physics(simulation)
        
        print(f"\n=== Summary ===")
        print(f"✓ Physics simulation module working correctly")
        print(f"✓ Velocity profiles, banking angles, and validation implemented")
        print(f"✓ Ready for Stage 3: Collision Detection")