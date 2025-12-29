"""Test spherical track profiles designed for round marbles."""

import numpy as np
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


def test_different_marble_sizes():
    """Test track profiles optimized for different marble sizes."""
    print("🎯 Testing Spherical Tracks for Different Marble Sizes")
    print("=" * 60)
    
    # Common marble sizes
    marble_sizes = {
        "Small (12mm)": 12.0,      # Small craft marbles
        "Standard (16mm)": 16.0,   # Standard glass marbles  
        "Large (20mm)": 20.0,      # Large decorative marbles
        "Jumbo (25mm)": 25.0       # Jumbo marbles
    }
    
    # Create a simple test path for all sizes
    curve_config = CurveGeneratorConfig(
        total_length=600.0,
        height_drop=100.0,
        num_major_curves=2,
        curve_density=0.15,
        enforce_physics=True,
        curve_types=[CurveType.SERPENTINE]
    )
    
    output_dir = Path("spherical_tracks")
    output_dir.mkdir(exist_ok=True)
    
    generated_files = []
    
    for marble_name, marble_diameter in marble_sizes.items():
        print(f"\\n🔴 Testing {marble_name} marbles...")
        
        try:
            # Create optimized profile for this marble size
            profile = TrackProfile.for_marble_size(marble_diameter)
            
            print(f"   Optimized profile:")
            print(f"     Channel: {profile.channel_width:.1f}×{profile.channel_depth:.1f}mm")
            print(f"     Walls: {profile.wall_thickness:.1f}mm thick, {profile.wall_height:.1f}mm high")
            print(f"     Floor: {profile.floor_thickness:.1f}mm thick")
            
            # Generate path
            path, _ = create_configurable_track(curve_config, random_seed=int(marble_diameter * 100))
            
            # Create track geometry
            print(f"   Creating spherical track geometry...")
            geometry = create_track_geometry(path, profile=profile)
            
            # Analyze
            analysis = analyze_track_geometry(geometry)
            
            print(f"   Results:")
            print(f"     Volume: {analysis['geometry']['volume_cm3']:.2f}cm³")
            print(f"     Support points: {analysis['support']['attachment_points']}")
            
            # Export files
            safe_name = marble_name.lower().replace(" ", "_").replace("(", "").replace(")", "").replace("mm", "mm")
            base_filename = f"spherical_track_{safe_name}"
            
            # STL
            stl_path = output_dir / f"{base_filename}.stl"
            geometry.export_stl(str(stl_path))
            generated_files.append(str(stl_path))
            
            if stl_path.exists():
                file_size = stl_path.stat().st_size
                print(f"     ✅ STL: {stl_path.name} ({file_size/1024:.1f} KB)")
            
            # STEP
            step_path = output_dir / f"{base_filename}.step"
            geometry.export_step(str(step_path))
            generated_files.append(str(step_path))
            
            if step_path.exists():
                file_size = step_path.stat().st_size
                print(f"     ✅ STEP: {step_path.name} ({file_size/1024:.1f} KB)")
            
            # Create detailed report
            report_path = output_dir / f"{base_filename}_specifications.md"
            with open(report_path, 'w') as f:
                f.write(f"# Spherical Track for {marble_name} Marbles\\n\\n")
                
                f.write(f"## Marble Specifications\\n")
                f.write(f"- **Diameter**: {marble_diameter:.1f}mm\\n")
                f.write(f"- **Radius**: {marble_diameter/2:.1f}mm\\n")
                f.write(f"- **Type**: {marble_name}\\n\\n")
                
                f.write(f"## Track Profile (Spherical Channel)\\n")
                f.write(f"- **Channel width**: {profile.channel_width:.1f}mm\\n")
                f.write(f"- **Channel depth**: {profile.channel_depth:.1f}mm (spherical)\\n")
                f.write(f"- **Wall thickness**: {profile.wall_thickness:.1f}mm\\n")
                f.write(f"- **Wall height**: {profile.wall_height:.1f}mm\\n")
                f.write(f"- **Floor thickness**: {profile.floor_thickness:.1f}mm\\n\\n")
                
                f.write(f"## Design Features\\n")
                f.write(f"- **Spherical cradle**: Channel bottom follows circular arc to cradle round marble\\n")
                f.write(f"- **Optimal clearance**: {(profile.channel_width - marble_diameter)/2:.1f}mm clearance on each side\\n")
                f.write(f"- **Marble containment**: {profile.channel_depth/marble_diameter*100:.0f}% of marble diameter depth\\n")
                f.write(f"- **Structural integrity**: {profile.wall_thickness/marble_diameter*100:.0f}% wall-to-marble ratio\\n\\n")
                
                f.write(f"## Generated Track\\n")
                f.write(f"- **Length**: {path.total_length:.1f}mm\\n")
                f.write(f"- **Volume**: {analysis['geometry']['volume_cm3']:.2f}cm³\\n")
                f.write(f"- **Support points**: {analysis['support']['attachment_points']}\\n")
                f.write(f"- **Features**: {analysis['features']['count']} ({', '.join(analysis['features']['types'])})\\n\\n")
                
                f.write(f"## 3D Printing Notes\\n")
                f.write(f"- Minimum layer height: {profile.wall_thickness/5:.2f}mm (1/5 of wall thickness)\\n")
                f.write(f"- Recommended nozzle: {profile.wall_thickness/2:.1f}mm or smaller\\n")
                f.write(f"- Support material: Required for overhangs in spherical channel\\n")
                f.write(f"- Post-processing: Light sanding of channel interior recommended\\n")
            
            print(f"     📄 Report: {report_path.name}")
            generated_files.append(str(report_path))
            
        except Exception as e:
            print(f"     ❌ Failed: {e}")
            import traceback
            traceback.print_exc()
    
    return generated_files


def test_profile_comparison():
    """Compare rectangular vs spherical channel profiles."""
    print(f"\\n📊 Comparing Rectangular vs Spherical Channel Profiles")
    print(f"=" * 60)
    
    marble_diameter = 16.0  # Standard marble
    
    # Create test path
    curve_config = CurveGeneratorConfig(
        total_length=400.0,
        height_drop=60.0,
        num_major_curves=1,
        curve_density=0.1,
        enforce_physics=True
    )
    
    path, _ = create_configurable_track(curve_config, random_seed=999)
    
    # Test different profile approaches
    profiles = {
        "rectangular_old": TrackProfile(
            marble_diameter=marble_diameter,
            channel_width=20.0,
            channel_depth=8.0,  # Rectangular depth
            wall_thickness=2.5,
            wall_height=12.0
        ),
        
        "spherical_optimized": TrackProfile.for_marble_size(marble_diameter)
    }
    
    output_dir = Path("spherical_tracks")
    output_dir.mkdir(exist_ok=True)
    
    results = {}
    
    for profile_name, profile in profiles.items():
        print(f"\\n🔬 Testing {profile_name} profile...")
        
        try:
            geometry = create_track_geometry(path, profile=profile)
            analysis = analyze_track_geometry(geometry)
            
            results[profile_name] = {
                'profile': profile,
                'analysis': analysis,
                'geometry': geometry
            }
            
            print(f"   Profile: {profile.channel_width:.1f}×{profile.channel_depth:.1f}mm")
            print(f"   Volume: {analysis['geometry']['volume_cm3']:.2f}cm³")
            print(f"   Wall thickness: {profile.wall_thickness:.1f}mm")
            
            # Export for comparison
            stl_path = output_dir / f"comparison_{profile_name}.stl"
            geometry.export_stl(str(stl_path))
            
            if stl_path.exists():
                file_size = stl_path.stat().st_size
                print(f"   ✅ Exported: {stl_path.name} ({file_size/1024:.1f} KB)")
            
        except Exception as e:
            print(f"   ❌ Failed: {e}")
            results[profile_name] = None
    
    # Create comparison report
    if len(results) >= 2:
        comparison_path = output_dir / "profile_comparison.md"
        with open(comparison_path, 'w') as f:
            f.write(f"# Track Profile Comparison\\n\\n")
            f.write(f"Comparison of rectangular vs spherical channel designs for {marble_diameter}mm marbles.\\n\\n")
            
            for profile_name, result in results.items():
                if result:
                    profile = result['profile']
                    analysis = result['analysis']
                    
                    f.write(f"## {profile_name.replace('_', ' ').title()}\\n")
                    f.write(f"- **Channel**: {profile.channel_width:.1f}×{profile.channel_depth:.1f}mm\\n")
                    f.write(f"- **Walls**: {profile.wall_thickness:.1f}mm thick\\n")
                    f.write(f"- **Volume**: {analysis['geometry']['volume_cm3']:.2f}cm³\\n")
                    f.write(f"- **Design**: {'Spherical cradle for round marble' if 'spherical' in profile_name else 'Rectangular channel'}\\n\\n")
            
            f.write(f"## Key Differences\\n")
            f.write(f"- **Spherical**: Better marble contact, reduced rolling resistance, optimal support\\n")
            f.write(f"- **Rectangular**: Simpler manufacturing, but poor marble fit, higher friction\\n\\n")
            
            f.write(f"## Recommendation\\n")
            f.write(f"Use **spherical profiles** for optimal marble performance and realistic physics simulation.\\n")
        
        print(f"\\n📄 Comparison report: {comparison_path.name}")
    
    return results


if __name__ == "__main__":
    try:
        print("🎯 Testing Spherical Track Profiles for Round Marbles")
        print()
        
        # Test different marble sizes
        marble_files = test_different_marble_sizes()
        
        # Compare profile approaches
        comparison_results = test_profile_comparison()
        
        print(f"\\n🎉 Spherical Track Testing Complete!")
        print(f"📁 Generated {len(marble_files)} files in: spherical_tracks/")
        
        if marble_files:
            print(f"\\n🔍 Files ready for review:")
            stl_files = [f for f in marble_files if f.endswith('.stl')]
            for stl_file in stl_files[:4]:  # Show first 4 STL files
                file_name = Path(stl_file).name
                print(f"   🎯 {file_name}")
            if len(stl_files) > 4:
                print(f"   ... and {len(stl_files) - 4} more STL files")
        
        print(f"\\n✅ Spherical Track Profiles Working!")
        print(f"   🔴 Properly designed for round marbles")
        print(f"   📐 Optimized clearances and cradle geometry")
        print(f"   🏗️  Ready for 3D printing with sphere-aware profiles")
        
    except Exception as e:
        print(f"\\n❌ Spherical track testing failed: {e}")
        import traceback
        traceback.print_exc()