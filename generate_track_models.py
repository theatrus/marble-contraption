"""Generate actual 3D track models for review."""

import os
from pathlib import Path

from marble_contraption.path import (
    create_configurable_track, 
    CurveGeneratorConfig, 
    CurveType
)
from marble_contraption.track import (
    create_track_geometry,
    analyze_track_geometry, 
    TrackProfile,
    TrackStyle
)


def generate_sample_tracks():
    """Generate several sample track designs and export them."""
    print("🏗️ Generating Sample Track Models for Review")
    print("=" * 50)
    
    # Create output directory
    output_dir = Path("generated_models")
    output_dir.mkdir(exist_ok=True)
    
    # Define different track configurations to demonstrate
    track_configs = {
        "simple_serpentine": {
            "curve_config": CurveGeneratorConfig(
                total_length=800.0,
                height_drop=120.0,
                num_major_curves=3,
                curve_density=0.3,
                min_radius=60.0,
                max_radius=120.0,
                curve_types=[CurveType.SERPENTINE],
                enforce_physics=True
            ),
            "track_profile": TrackProfile(
                style=TrackStyle.CHANNEL,
                channel_width=20.0,
                channel_depth=8.0,
                wall_thickness=2.5,
                wall_height=12.0
            )
        },
        
        "racing_spiral": {
            "curve_config": CurveGeneratorConfig(
                total_length=1200.0,
                height_drop=200.0,
                num_major_curves=4,
                curve_density=0.5,
                min_radius=80.0,
                max_radius=150.0,
                curve_types=[CurveType.SPIRAL, CurveType.CHICANE],
                enforce_physics=True
            ),
            "track_profile": TrackProfile(
                style=TrackStyle.CHANNEL,
                channel_width=22.0,
                channel_depth=10.0,
                wall_thickness=3.0,
                wall_height=14.0
            )
        },
        
        "compact_demo": {
            "curve_config": CurveGeneratorConfig(
                total_length=600.0,
                height_drop=80.0,
                num_major_curves=2,
                curve_density=0.2,
                min_radius=50.0,
                max_radius=90.0,
                curve_types=[CurveType.WAVE],
                enforce_physics=True
            ),
            "track_profile": TrackProfile(
                style=TrackStyle.CHANNEL,
                channel_width=18.0,
                channel_depth=7.0,
                wall_thickness=2.0,
                wall_height=10.0
            )
        },
        
        "tube_track": {
            "curve_config": CurveGeneratorConfig(
                total_length=500.0,
                height_drop=60.0,
                num_major_curves=2,
                curve_density=0.15,
                min_radius=70.0,
                max_radius=100.0,
                curve_types=[CurveType.SERPENTINE],
                enforce_physics=True
            ),
            "track_profile": TrackProfile(
                style=TrackStyle.TUBE,
                marble_diameter=16.0,
                channel_width=20.0,  # Used as reference diameter
                wall_thickness=2.0
            )
        }
    }
    
    generated_files = []
    
    for track_name, config in track_configs.items():
        print(f"\\n🎢 Generating '{track_name}'...")
        
        try:
            # Generate path
            curve_config = config["curve_config"]
            track_profile = config["track_profile"]
            
            print(f"   📍 Creating path: {curve_config.total_length:.0f}mm long, {curve_config.height_drop:.0f}mm drop")
            path, _ = create_configurable_track(curve_config, random_seed=hash(track_name) % 10000)
            
            # Generate track geometry
            print(f"   🏗️  Creating {track_profile.style.value} geometry...")
            geometry = create_track_geometry(path, profile=track_profile)
            
            # Analyze the track
            analysis = analyze_track_geometry(geometry)
            print(f"   📊 Analysis: {analysis['geometry']['volume_cm3']:.1f}cm³, {analysis['support']['attachment_points']} supports")
            
            # Export files
            base_filename = f"{track_name}_track"
            
            try:
                # Try STL export (most commonly supported)
                stl_path = output_dir / f"{base_filename}.stl"
                geometry.export_stl(str(stl_path))
                generated_files.append(str(stl_path))
                print(f"   ✅ STL exported: {stl_path.name}")
                
                # Check file size
                if stl_path.exists():
                    file_size = stl_path.stat().st_size
                    print(f"      File size: {file_size:,} bytes ({file_size/1024:.1f} KB)")
                
            except Exception as e:
                print(f"   ⚠️  STL export failed: {e}")
            
            try:
                # Try STEP export (for CAD software)
                step_path = output_dir / f"{base_filename}.step"
                geometry.export_step(str(step_path))
                generated_files.append(str(step_path))
                print(f"   ✅ STEP exported: {step_path.name}")
                
                # Check file size
                if step_path.exists():
                    file_size = step_path.stat().st_size
                    print(f"      File size: {file_size:,} bytes ({file_size/1024:.1f} KB)")
                
            except Exception as e:
                print(f"   ⚠️  STEP export failed: {e}")
            
            # Create a summary report
            report_path = output_dir / f"{base_filename}_report.txt"
            with open(report_path, 'w') as f:
                f.write(f"Track Report: {track_name}\\n")
                f.write("=" * 40 + "\\n\\n")
                f.write(f"Path Configuration:\\n")
                f.write(f"  Length: {path.total_length:.1f}mm\\n")
                f.write(f"  Height drop: {curve_config.height_drop:.0f}mm\\n")
                f.write(f"  Major curves: {curve_config.num_major_curves}\\n")
                f.write(f"  Curve density: {curve_config.curve_density:.1%}\\n")
                f.write(f"  Min radius: {curve_config.min_radius:.0f}mm\\n")
                f.write(f"  Curve types: {[t.value for t in curve_config.curve_types]}\\n\\n")
                
                f.write(f"Track Profile ({track_profile.style.value}):\\n")
                f.write(f"  Channel: {track_profile.channel_width:.1f}×{track_profile.channel_depth:.1f}mm\\n")
                f.write(f"  Wall thickness: {track_profile.wall_thickness:.1f}mm\\n")
                f.write(f"  Wall height: {track_profile.wall_height:.1f}mm\\n\\n")
                
                f.write(f"Generated Geometry:\\n")
                f.write(f"  Volume: {analysis['geometry']['volume_cm3']:.1f}cm³\\n")
                f.write(f"  Surface area: {analysis['geometry']['surface_area_cm2']:.1f}cm²\\n")
                f.write(f"  Support points: {analysis['support']['attachment_points']}\\n")
                f.write(f"  Features: {analysis['features']['count']} ({', '.join(analysis['features']['types'])})\\n")
                
                if analysis['bounding_box']['dimensions']:
                    dims = analysis['bounding_box']['dimensions']
                    f.write(f"  Bounding box: {dims[0]*1000:.0f}×{dims[1]*1000:.0f}×{dims[2]*1000:.0f}mm\\n")
            
            print(f"   📄 Report saved: {report_path.name}")
            
        except Exception as e:
            print(f"   ❌ Failed to generate {track_name}: {e}")
            import traceback
            traceback.print_exc()
    
    return generated_files, output_dir


def create_comparison_summary(generated_files, output_dir):
    """Create a summary of all generated models."""
    print(f"\\n📋 Creating comparison summary...")
    
    summary_path = output_dir / "model_summary.md"
    with open(summary_path, 'w') as f:
        f.write("# Generated Track Models Summary\\n\\n")
        f.write("This directory contains 3D track models generated by the Marble Contraption system.\\n\\n")
        
        f.write("## Files Generated\\n\\n")
        for file_path in sorted(generated_files):
            file_name = Path(file_path).name
            if Path(file_path).exists():
                file_size = Path(file_path).stat().st_size
                f.write(f"- **{file_name}** ({file_size/1024:.1f} KB)\\n")
            else:
                f.write(f"- **{file_name}** (file not found)\\n")
        
        f.write(f"\\n## Track Styles\\n\\n")
        f.write(f"- **Channel tracks**: Open U-shaped channels, most common for marble runs\\n")
        f.write(f"- **Tube tracks**: Enclosed circular tubes for continuous contact\\n")
        f.write(f"- **Different curves**: Serpentine, spiral, wave, and chicane patterns\\n")
        f.write(f"- **Physics-validated**: All tracks respect velocity and G-force limits\\n")
        
        f.write(f"\\n## Viewing the Models\\n\\n")
        f.write(f"- **STL files**: Can be opened in any 3D printing slicer (PrusaSlicer, Cura, etc.)\\n")
        f.write(f"- **STEP files**: Can be opened in CAD software (FreeCAD, Fusion 360, SolidWorks, etc.)\\n")
        f.write(f"- **Online viewers**: Upload STL files to online viewers like view3d.online\\n")
        
        f.write(f"\\n## Next Steps\\n\\n")
        f.write(f"These tracks are ready for Stage 5 (Support Structure Generation) where organic\\n")
        f.write(f"support structures will be created beneath them using space colonization algorithms.\\n")
    
    print(f"   ✅ Summary created: {summary_path.name}")
    return summary_path


if __name__ == "__main__":
    try:
        print("Starting 3D model generation...")
        generated_files, output_dir = generate_sample_tracks()
        summary_path = create_comparison_summary(generated_files, output_dir)
        
        print(f"\\n🎉 Model Generation Complete!")
        print(f"📁 Generated {len(generated_files)} files in: {output_dir}")
        print(f"📄 Summary: {summary_path}")
        
        if generated_files:
            print(f"\\n🔍 Files ready for review:")
            for file_path in generated_files[:5]:  # Show first 5
                if Path(file_path).exists():
                    print(f"   ✅ {Path(file_path).name}")
                else:
                    print(f"   ❌ {Path(file_path).name} (not found)")
            if len(generated_files) > 5:
                print(f"   ... and {len(generated_files) - 5} more files")
        else:
            print(f"\\n⚠️  No files were successfully generated.")
            print(f"   This may be due to Build123d not being available or other CAD issues.")
            print(f"   The system can still work in mockup mode for pipeline testing.")
        
    except Exception as e:
        print(f"\\n❌ Generation failed: {e}")
        import traceback
        traceback.print_exc()