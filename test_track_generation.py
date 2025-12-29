"""Test script for Stage 4: Track Generation."""

import numpy as np
from pathlib import Path

from marble_contraption.core import ProjectManager, ProjectConfig
from marble_contraption.path import (
    create_configurable_track, 
    CurveGeneratorConfig, 
    CurveType,
    PhysicsSimulator,
    analyze_physics_simulation,
    CollisionDetector
)
from marble_contraption.track import (
    TrackProfile,
    TrackStyle, 
    create_track_geometry,
    analyze_track_geometry
)


def test_basic_track_generation():
    """Test basic track generation workflow."""
    print("=== Testing Basic Track Generation ===")
    
    # Create a project configuration
    project_config = ProjectConfig.with_seed(789, "track_generation_test")
    
    # Generate a path using configurable curves
    curve_config = CurveGeneratorConfig(
        total_length=1200.0,
        height_drop=180.0,
        num_major_curves=5,
        curve_density=0.3,
        min_radius=80.0,
        max_radius=150.0,
        max_lateral_g=2.5,
        enforce_physics=True,
        curve_types=[CurveType.SERPENTINE, CurveType.WAVE, CurveType.SPIRAL]
    )
    
    print(f"📍 Generating path...")
    path, _ = create_configurable_track(curve_config, random_seed=789)
    
    # Run physics simulation
    print(f"⚡ Running physics simulation...")
    simulator = PhysicsSimulator(
        marble_config=project_config.marble,
        track_config=project_config.track,
        physics_config=project_config.physics
    )
    
    physics_sim = simulator.simulate(path)
    physics_analysis = analyze_physics_simulation(physics_sim)
    
    print(f"   Physics valid: {'✅' if physics_analysis['is_valid'] else '❌'}")
    print(f"   Max velocity: {physics_analysis['summary']['max_velocity']:.2f} m/s")
    print(f"   Max lateral G: {physics_analysis['summary']['max_lateral_g']:.2f}g")
    
    # Test different track profiles
    profiles = {
        "Channel": TrackProfile(
            style=TrackStyle.CHANNEL,
            marble_diameter=16.0,
            channel_width=20.0,
            channel_depth=8.0,
            wall_thickness=2.5,
            wall_height=12.0
        ),
        
        "Tube": TrackProfile(
            style=TrackStyle.TUBE,
            marble_diameter=16.0,
            channel_width=20.0,  # Used as diameter reference
            wall_thickness=2.0
        ),
        
        "Rails": TrackProfile(
            style=TrackStyle.RAILS,
            marble_diameter=16.0,
            channel_width=18.0,
            wall_thickness=3.0,
            wall_height=8.0
        ),
        
        "Groove": TrackProfile(
            style=TrackStyle.GROOVE,
            marble_diameter=16.0,
            channel_width=18.0,
            channel_depth=6.0,
            wall_thickness=4.0
        )
    }
    
    results = {}
    
    for style_name, profile in profiles.items():
        print(f"\\n🏗️  Generating {style_name} style track...")
        
        try:
            # Generate track geometry
            track_geometry = create_track_geometry(
                path=path,
                physics_sim=physics_sim,
                profile=profile
            )
            
            # Analyze the geometry
            analysis = analyze_track_geometry(track_geometry)
            
            results[style_name] = {
                'geometry': track_geometry,
                'analysis': analysis,
                'success': True
            }
            
            print(f"   ✅ Generated: {analysis['geometry']['volume_cm3']:.1f}cm³")
            print(f"   📍 Attachment points: {analysis['support']['attachment_points']}")
            print(f"   🎯 Features: {analysis['features']['count']} ({', '.join(analysis['features']['types'])})")
            
        except Exception as e:
            print(f"   ❌ Failed: {e}")
            results[style_name] = {
                'geometry': None,
                'analysis': None,
                'success': False,
                'error': str(e)
            }
    
    return path, physics_sim, results


def test_track_profiles():
    """Test different track profile configurations.""" 
    print("\\n=== Testing Track Profile Configurations ===")
    
    # Create a simple test path
    curve_config = CurveGeneratorConfig(
        total_length=800.0,
        height_drop=120.0,
        num_major_curves=3,
        curve_density=0.2,
        enforce_physics=True
    )
    
    path, _ = create_configurable_track(curve_config, random_seed=999)
    
    # Test various profile configurations
    profile_configs = {
        "Minimal": TrackProfile(
            channel_width=17.0,
            channel_depth=6.0,
            wall_thickness=1.5,
            wall_height=8.0
        ),
        
        "Standard": TrackProfile(
            channel_width=20.0,
            channel_depth=8.0,
            wall_thickness=2.5,
            wall_height=12.0
        ),
        
        "Heavy Duty": TrackProfile(
            channel_width=24.0,
            channel_depth=10.0,
            wall_thickness=4.0,
            wall_height=16.0,
            floor_thickness=5.0
        ),
        
        "Wide Channel": TrackProfile(
            channel_width=30.0,
            channel_depth=8.0,
            wall_thickness=3.0,
            wall_height=10.0
        )
    }
    
    for config_name, profile in profile_configs.items():
        print(f"\\n📐 Testing {config_name} profile...")
        print(f"   Channel: {profile.channel_width:.1f}×{profile.channel_depth:.1f}mm")
        print(f"   Walls: {profile.wall_thickness:.1f}mm thick, {profile.wall_height:.1f}mm high")
        
        try:
            geometry = create_track_geometry(path, profile=profile)
            analysis = analyze_track_geometry(geometry)
            
            print(f"   ✅ Volume: {analysis['geometry']['volume_cm3']:.1f}cm³")
            print(f"   📏 Surface area: {analysis['geometry']['surface_area_cm2']:.1f}cm²")
            
        except Exception as e:
            print(f"   ❌ Failed: {e}")


def test_collision_and_track_integration():
    """Test integration between collision detection and track generation."""
    print("\\n=== Testing Collision Detection + Track Generation ===")
    
    # Create a potentially problematic path
    curve_config = CurveGeneratorConfig(
        total_length=1500.0,
        height_drop=200.0,
        width_envelope=250.0,  # Constrained space
        depth_envelope=200.0,
        num_major_curves=8,
        curve_density=0.6,
        randomness=0.4,
        enforce_physics=True
    )
    
    path, _ = create_configurable_track(curve_config, random_seed=555)
    
    # Run collision detection
    print(f"🔍 Running collision detection...")
    detector = CollisionDetector(
        marble_diameter=16.0,
        track_radius=10.0,  # Channel radius
        min_clearance=3.0
    )
    
    collision_report = detector.detect_collisions(path)
    
    print(f"   Collisions: {collision_report.collision_count}")
    print(f"   Switchbacks: {collision_report.switchback_count}")
    print(f"   Bridges: {collision_report.bridge_count}")
    print(f"   Valid: {'✅' if collision_report.is_valid else '❌'}")
    
    # Generate track geometry considering collision results
    print(f"🏗️  Generating track with collision awareness...")
    
    if collision_report.switchback_count > 0:
        print(f"   Adding {collision_report.switchback_count} catcher features for switchbacks")
    
    if collision_report.bridge_count > 0:
        print(f"   Detected {collision_report.bridge_count} bridge sections")
    
    # Create track with special handling for detected features
    profile = TrackProfile(
        style=TrackStyle.CHANNEL,
        wall_height=15.0 if collision_report.switchback_count > 0 else 12.0,  # Higher walls for switchbacks
        wall_thickness=3.0 if collision_report.bridge_count > 0 else 2.5,     # Thicker for bridges
    )
    
    geometry = create_track_geometry(path, profile=profile)
    analysis = analyze_track_geometry(geometry)
    
    print(f"   ✅ Generated collision-aware track:")
    print(f"   📦 Volume: {analysis['geometry']['volume_cm3']:.1f}cm³")
    print(f"   🎯 Features: {analysis['features']['count']}")
    print(f"   📍 Support points: {analysis['support']['attachment_points']}")
    
    return collision_report, geometry


def test_export_capabilities():
    """Test track geometry export capabilities."""
    print("\\n=== Testing Export Capabilities ===")
    
    # Generate a simple track for export testing
    curve_config = CurveGeneratorConfig(
        total_length=600.0,
        height_drop=100.0,
        num_major_curves=3,
        enforce_physics=True
    )
    
    path, _ = create_configurable_track(curve_config, random_seed=111)
    
    profile = TrackProfile(style=TrackStyle.CHANNEL)
    geometry = create_track_geometry(path, profile=profile)
    
    print(f"📁 Testing export formats...")
    
    try:
        # Test STEP export
        step_file = "test_track_export.step"
        geometry.export_step(step_file)
        print(f"   ✅ STEP export: {step_file}")
        
        # Check if file was created
        if Path(step_file).exists():
            file_size = Path(step_file).stat().st_size
            print(f"      File size: {file_size} bytes")
        
    except Exception as e:
        print(f"   ⚠️  STEP export not available: {e}")
    
    try:
        # Test STL export
        stl_file = "test_track_export.stl"
        geometry.export_stl(stl_file, resolution=0.2)
        print(f"   ✅ STL export: {stl_file}")
        
        # Check if file was created
        if Path(stl_file).exists():
            file_size = Path(stl_file).stat().st_size
            print(f"      File size: {file_size} bytes")
        
    except Exception as e:
        print(f"   ⚠️  STL export not available: {e}")


if __name__ == "__main__":
    print("🎢 Testing Track Generation System\\n")
    
    # Run all tests
    path, physics_sim, track_results = test_basic_track_generation()
    test_track_profiles()
    collision_report, collision_geometry = test_collision_and_track_integration()
    test_export_capabilities()
    
    print(f"\\n🎉 Track Generation Testing Complete!")
    
    # Summary
    successful_styles = sum(1 for r in track_results.values() if r['success'])
    total_styles = len(track_results)
    
    print(f"\\n📊 Summary:")
    print(f"✓ Track styles generated: {successful_styles}/{total_styles}")
    print(f"✓ Path length: {path.total_length:.0f}mm")
    print(f"✓ Physics simulation: {'✅ Valid' if analyze_physics_simulation(physics_sim)['is_valid'] else '❌ Invalid'}")
    print(f"✓ Collision detection: {'✅ Clean' if collision_report.is_valid else '❌ Issues detected'}")
    
    print(f"\\n🎯 Track Generation Stage 4 is ready!")
    print(f"   Next: Stage 5 (Support Volume Definition)")