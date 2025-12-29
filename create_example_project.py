"""Create a comprehensive example marble contraption project."""

import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

from marble_contraption.core import (
    ProjectConfig, MarbleConfig, TrackConfig, PhysicsConfig,
    ProjectManager, create_reproducible_project
)
from marble_contraption.path import (
    create_track_path,
    PhysicsSimulator, 
    analyze_physics_simulation,
    smooth_path_curvature
)

def design_serpentine_track():
    """Design an interesting serpentine track with multiple features."""
    print("=== Designing Serpentine Track Layout ===")
    
    # Create a serpentine (S-curve) track that descends through multiple levels
    # This design will test various aspects of our physics simulation
    
    control_points = [
        # Start platform - high and stable
        (0, 0, 300),          # Starting point (300mm high)
        (50, 0, 295),         # Gentle start
        
        # First major curve - sweeping right turn
        (120, 40, 280),       # Begin right turn, slight descent
        (200, 80, 260),       # Peak of right turn, more descent
        (280, 60, 240),       # Exit right turn
        
        # Transition section with banking
        (350, 20, 220),       # Straighten out
        (420, -10, 200),      # Begin left setup
        
        # Second major curve - sweeping left turn (more aggressive)
        (480, -50, 180),      # Enter left turn with speed
        (520, -100, 160),     # Peak of left turn (tight radius)
        (580, -120, 140),     # Continue left turn
        (650, -90, 120),      # Begin exit from left
        
        # Speed section - straight descent
        (720, -50, 100),      # Straighten for speed run
        (800, -20, 80),       # Continue descent
        (880, 10, 60),        # Slight right curve
        
        # Final approach - controlled landing
        (950, 20, 40),        # Gentle approach
        (1020, 15, 20),       # Slow down
        (1080, 5, 10),        # Almost at ground
        (1150, 0, 0),         # Final destination
    ]
    
    print(f"Track design: {len(control_points)} control points")
    print(f"Total height drop: {control_points[0][2] - control_points[-1][2]:.1f}mm")
    print(f"Horizontal span: {control_points[-1][0] - control_points[0][0]:.1f}mm")
    
    # Calculate approximate track features
    max_x = max(p[0] for p in control_points)
    max_y = max(abs(p[1]) for p in control_points)
    min_y = min(p[1] for p in control_points)
    
    print(f"Footprint: {max_x:.0f}mm × {max_y - min_y:.0f}mm")
    
    return control_points

def create_custom_project_config():
    """Create a custom project configuration optimized for our example track."""
    print("\n=== Creating Custom Project Configuration ===")
    
    # Start with defaults but customize for our specific track
    config = ProjectConfig.with_seed(
        master_seed=2024,  # Year seed for reproducibility
        project_name="serpentine_showcase"
    )
    
    # Customize marble properties for interesting physics
    config.marble.diameter = 18.0  # Slightly larger marble (18mm)
    config.marble.mass = 8.5       # Heavier for momentum (8.5g steel marble)
    
    # Adjust track parameters for the serpentine design
    config.track.channel_clearance = 1.5      # Bit more clearance for larger marble
    config.track.wall_thickness = 2.5         # Slightly thicker walls
    config.track.max_bank_angle = 55.0        # Allow steeper banking for tight turns
    config.track.friction_coefficient = 0.35   # Smooth track surface
    
    # Physics tuned for exciting but realistic behavior
    config.physics.efficiency = 0.88          # Good energy retention
    config.physics.gravity = 9.81             # Standard gravity
    config.physics.max_lateral_g = 2.5        # Allow higher g-forces for excitement
    
    # Support structure optimized for this track
    config.supports.attractor_density = 60    # Dense support structure
    config.supports.cone_angle = 25.0         # Narrower cones for tall structure
    config.supports.kill_distance = 2.5       # Fine detail
    config.supports.influence_radius = 35.0   # Good reach
    config.supports.step_size = 2.5           # Small steps for detail
    
    # SDF blending for smooth organic look
    config.blending.blend_radius = 4.0        # Moderate blending
    config.blending.resolution = 0.4          # Fine resolution for quality
    
    # Printing optimized for large model
    config.printing.cube_size = 150.0         # Smaller cubes for better detail
    config.printing.overlap = 2.0             # Small overlap for alignment
    config.printing.registration_type = "pins" # Pin registration for precision
    
    # Custom output directory
    config.output_dir = "./examples/serpentine_showcase"
    
    print(f"Custom configuration created:")
    print(f"  Marble: {config.marble.diameter}mm diameter, {config.marble.mass}g")
    print(f"  Max banking: {config.track.max_bank_angle}°")
    print(f"  Max G-force: {config.physics.max_lateral_g}g")
    print(f"  Print cubes: {config.printing.cube_size}mm")
    
    return config

def create_and_analyze_example():
    """Create the complete example project with full analysis."""
    print("\n🎢 Creating Serpentine Showcase Marble Contraption\n")
    
    # Design the track layout
    control_points = design_serpentine_track()
    
    # Create custom configuration
    config = create_custom_project_config()
    
    # Create project manager
    project = ProjectManager(config)
    
    print(f"\n=== Generating Track Path ===")
    
    # Generate the track path with high resolution for smooth curves
    path = create_track_path(
        control_points=control_points,
        smoothness=0.1,  # Slight smoothing to avoid sharp corners
        degree=3,        # Cubic splines for smooth curves
        n_samples=800,   # High resolution for detailed physics
        random_seed=config.reproducibility.get_path_seed()
    )
    
    print(f"✓ Track path generated: {path.total_length:.1f}mm total length")
    
    # Analyze path properties
    from marble_contraption.path.definition import analyze_path_properties
    path_analysis = analyze_path_properties(path)
    
    print(f"  Curvature range: {path_analysis['curvature']['max']:.4f} (min radius: {path_analysis['minimum_radius']:.1f}mm)")
    
    # Apply curvature smoothing if needed
    if path_analysis['minimum_radius'] < 50:  # If any radius is very tight
        print("  Applying curvature smoothing for better physics...")
        path = smooth_path_curvature(path, window_size=7)
        path_analysis = analyze_path_properties(path)
        print(f"  After smoothing - min radius: {path_analysis['minimum_radius']:.1f}mm")
    
    print(f"\n=== Running Physics Simulation ===")
    
    # Run physics simulation
    simulator = PhysicsSimulator(
        marble_config=config.marble,
        track_config=config.track,
        physics_config=config.physics
    )
    
    simulation = simulator.simulate(path)
    analysis = analyze_physics_simulation(simulation)
    
    # Print comprehensive analysis
    print(f"✓ Physics simulation complete")
    print(f"  Track validity: {'✅ VALID' if analysis['is_valid'] else '❌ INVALID'}")
    print(f"  Max velocity: {analysis['summary']['max_velocity']:.2f} m/s ({analysis['summary']['max_velocity']*3.6:.1f} km/h)")
    print(f"  Max lateral G: {analysis['summary']['max_lateral_g']:.2f}g")
    print(f"  Max banking required: {analysis['summary']['max_bank_angle']:.1f}°")
    print(f"  Minimum curve radius: {analysis['summary']['min_curve_radius']:.1f}mm")
    
    if analysis['validation']['num_errors'] > 0:
        print(f"\n⚠️  {analysis['validation']['num_errors']} physics errors found:")
        for error in analysis['validation']['errors']:
            print(f"    - @ {error['location']:.0f}mm: {error['message']}")
    
    if analysis['validation']['num_warnings'] > 0:
        print(f"\n⚠️  {analysis['validation']['num_warnings']} warnings:")
        for warning in analysis['validation']['warnings'][:3]:  # Show first 3
            print(f"    - @ {warning['location']:.0f}mm: {warning['message']}")
    
    # Save project and data
    print(f"\n=== Saving Project Data ===")
    
    project_file = project.save_project(overwrite=True)
    print(f"✓ Project saved: {project_file}")
    
    # Save path data
    path_data = {
        'control_points': control_points,
        'path_analysis': path_analysis,
        'total_length': path.total_length,
        'num_points': len(path.points)
    }
    
    path_file = project.save_path_data(path_data)
    physics_file = project.save_physics_data(analysis)
    
    print(f"✓ Path data saved: {path_file.name}")
    print(f"✓ Physics data saved: {physics_file.name}")
    
    return project, path, simulation, analysis

def create_comprehensive_visualizations(project, path, simulation, analysis):
    """Create comprehensive visualizations of the example track."""
    print(f"\n=== Creating Comprehensive Visualizations ===")
    
    try:
        # Extract data for plotting
        positions = np.array([p.position for p in path.points])
        arc_lengths = np.array([p.arc_length for p in path.points])
        curvatures = np.array([p.curvature for p in path.points])
        
        physics_points = simulation.physics_points
        velocities = np.array([p.velocity for p in physics_points])
        heights = np.array([p.height for p in physics_points])
        lateral_gs = np.array([p.lateral_g_force for p in physics_points])
        bank_angles = np.array([np.degrees(p.bank_angle) for p in physics_points])
        
        # Create comprehensive figure
        fig = plt.figure(figsize=(20, 12))
        
        # 1. 3D Track Overview
        ax1 = fig.add_subplot(231, projection='3d')
        ax1.plot(positions[:, 0], positions[:, 1], positions[:, 2], 'b-', linewidth=3, label='Track Path')
        
        # Highlight control points
        control_positions = np.array([p for p in path.control_points])
        ax1.scatter(control_positions[:, 0], control_positions[:, 1], control_positions[:, 2], 
                   color='red', s=50, label='Control Points', alpha=0.8)
        
        # Mark start and end
        ax1.scatter(*positions[0], color='green', s=100, label='Start', marker='o')
        ax1.scatter(*positions[-1], color='orange', s=100, label='Finish', marker='s')
        
        ax1.set_xlabel('X (mm)')
        ax1.set_ylabel('Y (mm)')
        ax1.set_zlabel('Height (mm)')
        ax1.set_title('3D Track Overview')
        ax1.legend()
        ax1.view_init(elev=20, azim=45)
        
        # 2. Track Profile (side view)
        ax2 = fig.add_subplot(232)
        ax2.plot(positions[:, 0], positions[:, 2], 'b-', linewidth=2)
        ax2.scatter(control_positions[:, 0], control_positions[:, 2], color='red', s=30, alpha=0.7)
        ax2.set_xlabel('X Distance (mm)')
        ax2.set_ylabel('Height (mm)')
        ax2.set_title('Track Profile (Side View)')
        ax2.grid(True, alpha=0.3)
        
        # 3. Velocity Profile
        ax3 = fig.add_subplot(233)
        ax3.plot(arc_lengths, velocities, 'r-', linewidth=2)
        ax3.set_xlabel('Arc Length (mm)')
        ax3.set_ylabel('Velocity (m/s)')
        ax3.set_title('Velocity Profile')
        ax3.grid(True, alpha=0.3)
        
        # Add secondary axis for km/h
        ax3_kmh = ax3.twinx()
        ax3_kmh.plot(arc_lengths, velocities * 3.6, 'r--', alpha=0.6)
        ax3_kmh.set_ylabel('Velocity (km/h)', color='red')
        ax3_kmh.tick_params(axis='y', labelcolor='red')
        
        # 4. Curvature Analysis
        ax4 = fig.add_subplot(234)
        radii = 1.0 / np.maximum(curvatures, 1e-10)  # Avoid division by zero
        radii = np.minimum(radii, 1000)  # Cap at 1m for visualization
        ax4.plot(arc_lengths, radii, 'g-', linewidth=2)
        ax4.set_xlabel('Arc Length (mm)')
        ax4.set_ylabel('Curve Radius (mm)')
        ax4.set_title('Curvature Analysis')
        ax4.grid(True, alpha=0.3)
        
        # Highlight minimum radius requirement
        min_radius_line = np.array([p.min_radius * 1000 for p in physics_points])  # Convert to mm
        ax4.plot(arc_lengths, min_radius_line, 'r--', alpha=0.7, label='Min Safe Radius')
        ax4.legend()
        
        # 5. G-Forces and Banking
        ax5 = fig.add_subplot(235)
        ax5.plot(arc_lengths, lateral_gs, 'purple', linewidth=2, label='Lateral G-Force')
        ax5.axhline(y=project.config.physics.max_lateral_g, color='red', linestyle='--', alpha=0.7, label='G Limit')
        ax5.set_xlabel('Arc Length (mm)')
        ax5.set_ylabel('Lateral G-Force')
        ax5.set_title('G-Forces')
        ax5.grid(True, alpha=0.3)
        ax5.legend()
        
        # 6. Banking Angles
        ax6 = fig.add_subplot(236)
        ax6.plot(arc_lengths, bank_angles, 'orange', linewidth=2)
        ax6.axhline(y=project.config.track.max_bank_angle, color='red', linestyle='--', alpha=0.7, label='Bank Limit')
        ax6.set_xlabel('Arc Length (mm)')
        ax6.set_ylabel('Banking Angle (°)')
        ax6.set_title('Required Banking')
        ax6.grid(True, alpha=0.3)
        ax6.legend()
        
        # Mark validation issues on all plots
        error_locations = [issue.location for issue in simulation.validation_issues 
                          if issue.status.value == "error"]
        warning_locations = [issue.location for issue in simulation.validation_issues 
                           if issue.status.value == "warning"]
        
        for ax in [ax2, ax3, ax4, ax5, ax6]:
            for loc in error_locations:
                ax.axvline(x=loc, color='red', alpha=0.3, linestyle=':')
            for loc in warning_locations:
                ax.axvline(x=loc, color='orange', alpha=0.2, linestyle=':')
        
        plt.tight_layout()
        
        # Save visualization
        viz_path = project.get_output_path("serpentine_showcase_analysis.png")
        plt.savefig(viz_path, dpi=200, bbox_inches='tight')
        print(f"✓ Comprehensive visualization saved: {viz_path}")
        
        # Create a summary report
        create_summary_report(project, analysis, viz_path)
        
    except ImportError:
        print("⚠️  Matplotlib not available - skipping visualizations")
    except Exception as e:
        print(f"❌ Visualization failed: {e}")

def create_summary_report(project, analysis, viz_path):
    """Create a markdown summary report."""
    report_path = project.get_output_path("PROJECT_SUMMARY.md")
    
    with open(report_path, 'w') as f:
        f.write(f"""# Serpentine Showcase - Marble Contraption Project

## Project Overview
- **Name**: {project.config.project_name}
- **Project Hash**: {project.config.get_project_hash()}
- **Master Seed**: {project.config.reproducibility.master_seed}
- **Created**: Interactive example for marble contraption development

## Track Design
- **Total Length**: {analysis['summary']['total_length']:.1f}mm
- **Height Drop**: {analysis['summary']['height_drop']:.1f}mm
- **Footprint**: ~1150mm × 240mm
- **Features**: Serpentine curves, banking transitions, speed sections

## Performance Analysis
- **Validity**: {'✅ VALID TRACK' if analysis['is_valid'] else '❌ INVALID TRACK'}
- **Max Velocity**: {analysis['summary']['max_velocity']:.2f} m/s ({analysis['summary']['max_velocity']*3.6:.1f} km/h)
- **Max Lateral G**: {analysis['summary']['max_lateral_g']:.2f}g (limit: {project.config.physics.max_lateral_g}g)
- **Max Banking**: {analysis['summary']['max_bank_angle']:.1f}° (limit: {project.config.track.max_bank_angle}°)
- **Min Radius**: {analysis['summary']['min_curve_radius']:.1f}mm

## Validation Results
- **Errors**: {analysis['validation']['num_errors']}
- **Warnings**: {analysis['validation']['num_warnings']}

## Configuration
- **Marble**: {project.config.marble.diameter}mm diameter, {project.config.marble.mass}g mass
- **Physics**: {project.config.physics.efficiency*100:.0f}% efficiency, max {project.config.physics.max_lateral_g}g
- **Supports**: {project.config.supports.attractor_density} attractors/point, {project.config.supports.kill_distance}mm precision

## Files Generated
- `{project.config.project_name}_{project.config.get_project_hash()}.json` - Complete project configuration
- `path_data.json` - Track path and geometric analysis
- `physics_data.json` - Physics simulation results
- `serpentine_showcase_analysis.png` - Comprehensive visualizations
- `PROJECT_SUMMARY.md` - This summary report

## Reproducibility
This project is completely reproducible using seed `{project.config.reproducibility.master_seed}`. 
Running the generation with the same configuration will produce identical results.

## Next Steps
This example project serves as a foundation for:
1. Collision detection testing (Stage 3)
2. CAD geometry generation (Stage 4)  
3. Support structure generation (Stages 5-7)
4. SDF blending and printing prep (Stages 8-9)

---
Generated by Marble Contraption Generator v0.1.0
""")
    
    print(f"✓ Summary report saved: {report_path}")

if __name__ == "__main__":
    print("🎢 Creating Serpentine Showcase Example Project")
    print("=" * 60)
    
    # Create the complete example
    project, path, simulation, analysis = create_and_analyze_example()
    
    # Generate visualizations
    create_comprehensive_visualizations(project, path, simulation, analysis)
    
    print(f"\n🎉 Serpentine Showcase Project Created!")
    print(f"📁 Location: {project.project_dir}")
    print(f"🆔 Project Hash: {project.config.get_project_hash()}")
    print(f"🌱 Seed: {project.config.reproducibility.master_seed}")
    
    # Show summary
    summary = project.create_project_summary()
    print(f"\n📊 Quick Stats:")
    print(f"   Max Velocity: {analysis['summary']['max_velocity']:.1f} m/s")
    print(f"   Track Length: {analysis['summary']['total_length']:.0f}mm")
    print(f"   Is Valid: {'✅' if analysis['is_valid'] else '❌'}")
    
    print(f"\nThis project can be used for testing and developing the remaining pipeline stages!")