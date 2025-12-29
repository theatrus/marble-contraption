"""Debug track generation with a simple linear track."""

import numpy as np
from pathlib import Path

from marble_contraption.path import create_track_path, analyze_path_properties
from marble_contraption.track import (
    create_track_geometry, 
    analyze_track_geometry,
    TrackProfile,
    TrackStyle,
    TrackGenerator
)


def create_simple_linear_path():
    """Create the simplest possible path - a straight line."""
    print("🛤️ Creating simple linear path...")
    
    # Just 3 control points in a straight line
    control_points = [
        (0.0, 0.0, 100.0),    # Start: 100mm high
        (150.0, 0.0, 50.0),   # Middle: 50mm high
        (300.0, 0.0, 0.0),    # End: 0mm high (ground level)
    ]
    
    print(f"   Control points: {control_points}")
    
    # Create path with minimal smoothing
    path = create_track_path(
        control_points=control_points,
        smoothness=0.0,  # No smoothing for straight line
        n_samples=50,    # Fewer samples for debugging
        degree=2         # Quadratic spline
    )
    
    print(f"   ✅ Path created: {path.total_length:.1f}mm long")
    print(f"   Sample points: {len(path.points)}")
    
    # Analyze path properties
    analysis = analyze_path_properties(path)
    print(f"   Min radius: {analysis['minimum_radius']:.1f}mm")
    print(f"   Max curvature: {analysis['curvature']['max']:.6f}")
    
    return path


def debug_track_profile_creation():
    """Test creating track profiles in isolation.""" 
    print("\\n🔧 Debugging track profile creation...")
    
    profile = TrackProfile(
        style=TrackStyle.CHANNEL,
        marble_diameter=16.0,
        channel_width=20.0,
        channel_depth=8.0,
        wall_thickness=2.5,
        wall_height=12.0,
        floor_thickness=3.0
    )
    
    print(f"   Profile: {profile.style.value}")
    print(f"   Channel: {profile.channel_width}×{profile.channel_depth}mm")
    print(f"   Walls: {profile.wall_thickness}mm thick, {profile.wall_height}mm high")
    
    # Test profile creation
    try:
        from marble_contraption.track.generation import BUILD123D_AVAILABLE
        print(f"   Build123d available: {BUILD123D_AVAILABLE}")
        
        if BUILD123D_AVAILABLE:
            generator = TrackGenerator(profile)
            
            # Test profile sketch creation
            print(f"   🎨 Testing profile sketch creation...")
            profile_sketch = generator._create_profile_sketch()
            print(f"       ✅ Profile sketch created successfully")
            
            # Check if we can get basic properties
            try:
                print(f"       Profile type: {type(profile_sketch)}")
                
                # Try to get area (basic property check)
                area = profile_sketch.area
                print(f"       Profile area: {area:.2f}mm²")
                
            except Exception as e:
                print(f"       ⚠️  Could not get profile properties: {e}")
        
        else:
            print(f"   ⚠️  Build123d not available, using mockup mode")
    
    except Exception as e:
        print(f"   ❌ Profile creation failed: {e}")
        import traceback
        traceback.print_exc()
    
    return profile


def debug_geometry_generation_step_by_step():
    """Step through geometry generation to find the issue."""
    print("\\n🔬 Step-by-step geometry generation debugging...")
    
    # Create simple path and profile
    path = create_simple_linear_path()
    profile = debug_track_profile_creation()
    
    try:
        from marble_contraption.track.generation import BUILD123D_AVAILABLE
        if not BUILD123D_AVAILABLE:
            print("   ❌ Build123d not available - cannot debug geometry")
            return None
        
        generator = TrackGenerator(profile)
        
        # Step 1: Create profile sketch
        print("\\n   Step 1: Creating profile sketch...")
        try:
            profile_sketch = generator._create_profile_sketch()
            print(f"       ✅ Profile sketch created")
            print(f"       Type: {type(profile_sketch)}")
            print(f"       Area: {profile_sketch.area:.2f}mm²")
        except Exception as e:
            print(f"       ❌ Profile sketch failed: {e}")
            return None
        
        # Step 2: Create path for sweeping
        print("\\n   Step 2: Preparing path for sweeping...")
        try:
            from build123d import Vector, Spline
            
            # Use fewer points and convert to meters
            step = max(1, len(path.points) // 10)  # Use only 10 points
            path_points = [
                Vector(p.position[0]/1000, p.position[1]/1000, p.position[2]/1000)
                for p in path.points[::step]
            ]
            
            print(f"       Path points for sweeping: {len(path_points)}")
            for i, pt in enumerate(path_points[:3]):  # Show first 3
                print(f"         {i}: ({pt.X:.3f}, {pt.Y:.3f}, {pt.Z:.3f})m")
            
            # Create spline
            path_spline = Spline(*path_points)
            print(f"       ✅ Path spline created")
            print(f"       Type: {type(path_spline)}")
            
        except Exception as e:
            print(f"       ❌ Path preparation failed: {e}")
            return None
        
        # Step 3: Try sweeping operation
        print("\\n   Step 3: Attempting sweep operation...")
        try:
            from build123d import sweep
            
            print(f"       Sweeping profile along path...")
            swept_solid = sweep(profile_sketch, path_spline)
            print(f"       ✅ Sweep operation successful!")
            print(f"       Type: {type(swept_solid)}")
            
            # Check basic properties
            try:
                volume = swept_solid.volume
                print(f"       Volume: {volume:.6f}m³ = {volume * 1e6:.2f}cm³")
                
                surface_area = swept_solid.area  
                print(f"       Surface area: {surface_area:.6f}m² = {surface_area * 1e4:.2f}cm²")
                
                # Check bounding box
                bbox = swept_solid.bounding_box()
                print(f"       Bounding box: {bbox}")
                
                return swept_solid
                
            except Exception as e:
                print(f"       ⚠️  Could not get geometry properties: {e}")
                return swept_solid
        
        except Exception as e:
            print(f"       ❌ Sweep operation failed: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    except Exception as e:
        print(f"   ❌ Debugging failed: {e}")
        import traceback
        traceback.print_exc()
        return None


def test_minimal_geometry_export():
    """Test exporting the debugged geometry."""
    print("\\n💾 Testing geometry export...")
    
    geometry = debug_geometry_generation_step_by_step()
    
    if geometry is None:
        print("   ❌ No geometry to export")
        return
    
    try:
        from build123d import export_stl, export_step
        
        # Create output directory
        output_dir = Path("debug_models")
        output_dir.mkdir(exist_ok=True)
        
        # Export STL
        stl_path = output_dir / "linear_track_debug.stl"
        export_stl(geometry, str(stl_path))
        
        if stl_path.exists():
            file_size = stl_path.stat().st_size
            print(f"   ✅ STL exported: {stl_path.name} ({file_size/1024:.1f} KB)")
        
        # Export STEP
        step_path = output_dir / "linear_track_debug.step" 
        export_step(geometry, str(step_path))
        
        if step_path.exists():
            file_size = step_path.stat().st_size
            print(f"   ✅ STEP exported: {step_path.name} ({file_size/1024:.1f} KB)")
        
        return [str(stl_path), str(step_path)]
        
    except Exception as e:
        print(f"   ❌ Export failed: {e}")
        import traceback
        traceback.print_exc()
        return []


def create_project_from_linear_track():
    """Create a complete project from the linear track."""
    print("\\n📦 Creating complete project from linear track...")
    
    from marble_contraption.core import ProjectConfig, ProjectManager
    from marble_contraption.path import PhysicsSimulator
    
    # Create project
    project_config = ProjectConfig.with_seed(999, "linear_debug")
    manager = ProjectManager(project_config)
    
    # Create the linear path
    path = create_simple_linear_path()
    
    # Run physics simulation
    print("   ⚡ Running physics simulation...")
    simulator = PhysicsSimulator(
        marble_config=project_config.marble,
        track_config=project_config.track,
        physics_config=project_config.physics
    )
    
    physics_sim = simulator.simulate(path)
    print(f"       Max velocity: {physics_sim.max_velocity:.2f} m/s")
    print(f"       Max G-force: {physics_sim.max_lateral_g:.2f}g")
    
    # Create 3D geometry
    print("   🏗️  Generating 3D geometry...")
    profile = TrackProfile(style=TrackStyle.CHANNEL)
    geometry = create_track_geometry(path, physics_sim, profile)
    
    analysis = analyze_track_geometry(geometry)
    print(f"       Volume: {analysis['geometry']['volume_cm3']:.2f}cm³")
    print(f"       Support points: {analysis['support']['attachment_points']}")
    
    # Save project
    print("   💾 Saving project...")
    project_data = {
        'name': 'linear_debug',
        'description': 'Simple linear track for debugging 3D geometry generation',
        'config': project_config,
        'path': path,
        'physics_simulation': physics_sim,
        'track_geometry': geometry,
        'track_profile': profile
    }
    
    project_hash = manager.save_project(project_data, "examples/linear_debug")
    print(f"       ✅ Project saved with hash: {project_hash[:8]}")
    
    return project_data, geometry


if __name__ == "__main__":
    print("🐛 Debug: Linear Track Generation")
    print("=" * 40)
    
    try:
        # Test each step
        exported_files = test_minimal_geometry_export()
        
        if exported_files:
            print(f"\\n✅ Debug successful!")
            print(f"   Generated files: {len(exported_files)}")
            for file_path in exported_files:
                print(f"     - {Path(file_path).name}")
        else:
            print(f"\\n❌ Debug failed - no files exported")
        
        # Create complete project
        project_data, geometry = create_project_from_linear_track()
        
        print(f"\\n🎯 Linear track debugging complete!")
        print(f"   Next: Review generated files and fix any geometry issues")
        
    except Exception as e:
        print(f"\\n❌ Debug script failed: {e}")
        import traceback
        traceback.print_exc()