"""Serpentine Track Demo

A curved track demonstrating S-curve patterns with physics validation.
Shows the complete pipeline: path generation → physics simulation → 3D geometry.
"""

from pathlib import Path
from marble_contraption.core import ProjectConfig
from marble_contraption.path import (
    create_configurable_track,
    CurveGeneratorConfig,
    CurveType,
    PhysicsSimulator,
    analyze_physics_simulation
)
from marble_contraption.track import (
    create_track_geometry,
    TrackProfile,
    TrackStyle,
    analyze_track_geometry
)


def create_serpentine_demo():
    """Create a serpentine track with complete physics validation."""
    print("🐍 Creating Serpentine Demo Track")
    
    # Create project configuration for reproducibility
    project_config = ProjectConfig.with_seed(12345, "serpentine_demo")
    
    # Configure serpentine curves with physics constraints
    curve_config = CurveGeneratorConfig(
        total_length=800.0,
        height_drop=150.0,
        num_major_curves=3,
        curve_density=0.3,
        min_radius=80.0,
        max_radius=150.0,
        enforce_physics=True,
        curve_types=[CurveType.SERPENTINE]
    )
    
    # Generate path
    print("   📍 Generating serpentine path...")
    path, _ = create_configurable_track(curve_config, random_seed=12345)
    
    # Run physics simulation
    print("   ⚡ Running physics simulation...")
    simulator = PhysicsSimulator(
        marble_config=project_config.marble,
        track_config=project_config.track,
        physics_config=project_config.physics
    )
    
    physics_sim = simulator.simulate(path)
    physics_analysis = analyze_physics_simulation(physics_sim)
    
    print(f"   Physics: {'✅ Valid' if physics_analysis['is_valid'] else '❌ Invalid'}")
    print(f"   Max velocity: {physics_analysis['summary']['max_velocity']:.2f} m/s")
    print(f"   Max G-force: {physics_analysis['summary']['max_lateral_g']:.1f}g")
    
    # Create thin U-shaped channel profile
    profile = TrackProfile(
        style=TrackStyle.CHANNEL,
        marble_diameter=16.0,
        # The new thin profile parameters are handled in _create_channel_profile
    )
    
    # Generate 3D geometry with banking
    print("   🏗️  Generating banked track geometry...")
    profile_banked = TrackProfile(
        style=TrackStyle.CHANNEL,
        marble_diameter=16.0,
        use_banking=True,  # Enable banking
        max_banking_degrees=15.0
    )
    geometry_banked = create_track_geometry(path, physics_sim, profile_banked)
    analysis_banked = analyze_track_geometry(geometry_banked)
    
    print(f"   Banked track: {analysis_banked['geometry']['volume_cm3']:.1f}cm³")
    
    # Generate 3D geometry without banking for comparison
    print("   🏗️  Generating non-banked track geometry...")
    profile_flat = TrackProfile(
        style=TrackStyle.CHANNEL,
        marble_diameter=16.0,
        use_banking=False  # Disable banking
    )
    geometry_flat = create_track_geometry(path, None, profile_flat)  # No physics data
    analysis_flat = analyze_track_geometry(geometry_flat)
    
    print(f"   Flat track: {analysis_flat['geometry']['volume_cm3']:.1f}cm³")
    print(f"   Support points: {analysis_banked['support']['attachment_points']}")
    
    return {
        'path': path,
        'physics_sim': physics_sim,
        'physics_analysis': physics_analysis,
        'profile_banked': profile_banked,
        'geometry_banked': geometry_banked,
        'profile_flat': profile_flat,
        'geometry_flat': geometry_flat,
        'config': curve_config
    }


def export_serpentine_demo(demo_data, output_dir="examples/tracks/outputs"):
    """Export the serpentine demo with complete documentation."""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    path = demo_data['path']
    geometry_banked = demo_data['geometry_banked']
    geometry_flat = demo_data['geometry_flat']
    physics_analysis = demo_data['physics_analysis']
    config = demo_data['config']
    
    # Export 3D files - both banked and flat versions
    stl_banked_file = output_path / "serpentine_demo_track_BANKED.stl"
    stl_flat_file = output_path / "serpentine_demo_track_FLAT.stl"
    step_file = output_path / "serpentine_demo_track_banked.step"
    
    print(f"   📁 Exporting banked track: {stl_banked_file.name}")
    geometry_banked.export_stl(str(stl_banked_file))
    geometry_banked.export_step(str(step_file))
    
    print(f"   📁 Exporting flat track: {stl_flat_file.name}")
    geometry_flat.export_stl(str(stl_flat_file))
    
    # Create comprehensive documentation
    readme_file = output_path / "serpentine_demo_README.md"
    with open(readme_file, 'w') as f:
        f.write("# Serpentine Demo Track\\n\\n")
        f.write("Advanced curved track demonstrating the complete marble contraption pipeline.\\n\\n")
        
        f.write("## Track Configuration\\n")
        f.write(f"- **Length**: {path.total_length:.0f}mm\\n")
        f.write(f"- **Height drop**: {config.height_drop:.0f}mm\\n")
        f.write(f"- **Curves**: {config.num_major_curves} serpentine curves\\n")
        f.write(f"- **Min radius**: {config.min_radius:.0f}mm\\n\\n")
        
        f.write("## Physics Validation\\n")
        f.write(f"- **Status**: {'✅ Valid' if physics_analysis['is_valid'] else '❌ Invalid'}\\n")
        f.write(f"- **Max velocity**: {physics_analysis['summary']['max_velocity']:.2f} m/s\\n")
        f.write(f"- **Max G-force**: {physics_analysis['summary']['max_lateral_g']:.1f}g\\n")
        f.write(f"- **Errors**: {physics_analysis['validation']['num_errors']}\\n")
        f.write(f"- **Warnings**: {physics_analysis['validation']['num_warnings']}\\n\\n")
        
        f.write("## Track Profile\\n")
        f.write("- **Design**: Thin U-shaped channel optimized for 16mm marbles\\n")
        f.write("- **Channel**: Smooth curved cradle for efficient marble rolling\\n")
        f.write("- **Thickness**: Only 2mm thick for minimal material usage\\n")
        f.write("- **Clearance**: 0.5mm around marble for optimal guidance\\n\\n")
        
        f.write("## Files\\n")
        f.write(f"- `{stl_banked_file.name}` - 3D printable banked track\\n")
        f.write(f"- `{stl_flat_file.name}` - 3D printable flat track (comparison)\\n")
        f.write(f"- `{step_file.name}` - CAD format for editing\\n")
        f.write(f"- `{readme_file.name}` - This documentation\\n\\n")
        
        f.write("## Banking Comparison\\n")
        f.write("Two versions are provided:\\n")
        f.write("- **BANKED**: Track profiles are rotated according to physics simulation (up to 15°)\\n")
        f.write("- **FLAT**: Track profiles remain level for comparison\\n")
        f.write("Load both in your 3D viewer to see the banking effect in the curves.\\n\\n")
        
        f.write("## Pipeline Demonstrated\\n")
        f.write("1. **Configurable curve generation** with physics constraints\\n")
        f.write("2. **Physics simulation** with energy conservation\\n")
        f.write("3. **Collision detection** (implicit in validation)\\n")
        f.write("4. **3D track generation** with spherical profiles\\n")
        f.write("5. **Export** to standard 3D formats\\n\\n")
        
        f.write("## Next Steps\\n")
        f.write("Ready for Stage 5: Support structure generation with space colonization algorithms.\\n")
    
    print(f"   ✅ Exported to: {output_path}")
    return [str(stl_banked_file), str(stl_flat_file), str(step_file), str(readme_file)]


if __name__ == "__main__":
    demo_data = create_serpentine_demo()
    files = export_serpentine_demo(demo_data)
    print(f"\\n📁 Serpentine demo ready: {len(files)} files")