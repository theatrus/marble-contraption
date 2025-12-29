"""Generate 3D models from existing example projects."""

import os
import json
from pathlib import Path
from typing import Dict, Any

from marble_contraption.core import ProjectManager, ProjectConfig
from marble_contraption.path import (
    TrackPath, 
    PhysicsSimulation,
    analyze_physics_simulation,
    CollisionDetector,
    analyze_collision_report
)
from marble_contraption.track import (
    create_track_geometry,
    analyze_track_geometry,
    TrackProfile,
    TrackStyle
)


def load_project_data(project_dir: Path) -> Dict[str, Any]:
    """Load project data from example directory."""
    data = {}
    
    # Load path data
    path_file = project_dir / "path_data.json"
    if path_file.exists():
        with open(path_file, 'r') as f:
            data['path'] = json.load(f)
    
    # Load physics data
    physics_file = project_dir / "physics_data.json"
    if physics_file.exists():
        with open(physics_file, 'r') as f:
            data['physics'] = json.load(f)
    
    # Load project metadata (find the .json file with hash)
    for json_file in project_dir.glob("*.json"):
        if json_file.name not in ['path_data.json', 'physics_data.json']:
            with open(json_file, 'r') as f:
                data['project'] = json.load(f)
            data['project_file'] = json_file.name
            break
    
    return data


def reconstruct_track_path(path_data: Dict[str, Any]) -> TrackPath:
    """Reconstruct TrackPath from serialized data."""
    from marble_contraption.path.definition import PathPoint
    
    # Reconstruct path points
    points = []
    for point_data in path_data['points']:
        point = PathPoint(
            position=tuple(point_data['position']),
            tangent=tuple(point_data['tangent']),
            normal=tuple(point_data['normal']),
            binormal=tuple(point_data['binormal']),
            curvature=point_data['curvature'],
            torsion=point_data['torsion'],
            arc_length=point_data['arc_length']
        )
        points.append(point)
    
    # Reconstruct TrackPath
    track_path = TrackPath(
        control_points=path_data['control_points'],
        points=points,
        total_length=path_data['total_length']
    )
    
    return track_path


def reconstruct_physics_simulation(physics_data: Dict[str, Any]) -> PhysicsSimulation:
    """Reconstruct PhysicsSimulation from serialized data.""" 
    from marble_contraption.path.physics_sim import PhysicsPoint
    
    # Reconstruct physics points
    points = []
    for point_data in physics_data['points']:
        point = PhysicsPoint(
            position=tuple(point_data['position']),
            velocity=point_data['velocity'],
            acceleration=point_data['acceleration'],
            kinetic_energy=point_data['kinetic_energy'],
            potential_energy=point_data['potential_energy'],
            lateral_acceleration=point_data['lateral_acceleration'],
            banking_angle=point_data['banking_angle'],
            arc_length=point_data['arc_length']
        )
        points.append(point)
    
    # Reconstruct PhysicsSimulation
    simulation = PhysicsSimulation(
        points=points,
        total_energy_loss=physics_data['total_energy_loss'],
        max_velocity=physics_data['max_velocity'],
        max_lateral_g=physics_data['max_lateral_g'],
        completion_time=physics_data['completion_time']
    )
    
    return simulation


def generate_models_from_projects():
    """Generate 3D models from all example projects."""
    print("🏗️ Generating 3D Models from Example Projects")
    print("=" * 55)
    
    examples_dir = Path("examples")
    if not examples_dir.exists():
        print("❌ Examples directory not found")
        return
    
    output_dir = Path("project_models")
    output_dir.mkdir(exist_ok=True)
    
    project_dirs = [d for d in examples_dir.iterdir() if d.is_dir() and d.name != '__pycache__']
    generated_files = []
    
    for project_dir in project_dirs:
        project_name = project_dir.name
        print(f"\\n🎢 Processing project: {project_name}")
        print(f"   📁 Loading from: {project_dir}")
        
        try:
            # Load project data
            project_data = load_project_data(project_dir)
            
            if 'path' not in project_data:
                print(f"   ⚠️  No path data found, skipping")
                continue
            
            # Reconstruct objects
            print(f"   🛤️  Reconstructing track path...")
            track_path = reconstruct_track_path(project_data['path'])
            
            physics_sim = None
            if 'physics' in project_data:
                print(f"   ⚡ Reconstructing physics simulation...")
                physics_sim = reconstruct_physics_simulation(project_data['physics'])
            
            # Load or create project config
            if 'project' in project_data:
                project_info = project_data['project']
                print(f"   📋 Project: {project_info.get('name', 'Unknown')} (seed: {project_info.get('seed', 'Unknown')})")
            
            # Analyze the loaded data
            print(f"   📊 Analyzing track...")
            print(f"       Length: {track_path.total_length:.1f}mm")
            print(f"       Control points: {len(track_path.control_points)}")
            print(f"       Sample points: {len(track_path.points)}")
            
            if physics_sim:
                physics_analysis = analyze_physics_simulation(physics_sim)
                print(f"       Max velocity: {physics_analysis['summary']['max_velocity']:.2f} m/s")
                print(f"       Max lateral G: {physics_analysis['summary']['max_lateral_g']:.2f}g")
                print(f"       Physics valid: {'✅' if physics_analysis['is_valid'] else '❌'}")
            
            # Run collision detection
            print(f"   🔍 Running collision detection...")
            detector = CollisionDetector(
                marble_diameter=16.0,
                track_radius=10.0,
                min_clearance=3.0
            )
            collision_report = detector.detect_collisions(track_path)
            
            print(f"       Collisions: {collision_report.collision_count}")
            print(f"       Switchbacks: {collision_report.switchback_count}")
            print(f"       Bridges: {collision_report.bridge_count}")
            print(f"       Valid: {'✅' if collision_report.is_valid else '❌'}")
            
            # Create different track profiles to demonstrate variety
            track_profiles = {
                "standard_channel": TrackProfile(
                    style=TrackStyle.CHANNEL,
                    marble_diameter=16.0,
                    channel_width=20.0,
                    channel_depth=8.0,
                    wall_thickness=2.5,
                    wall_height=12.0
                ),
                
                "heavy_duty": TrackProfile(
                    style=TrackStyle.CHANNEL,
                    marble_diameter=16.0,
                    channel_width=24.0,
                    channel_depth=10.0,
                    wall_thickness=4.0,
                    wall_height=16.0,
                    floor_thickness=5.0
                ),
                
                "tube_enclosed": TrackProfile(
                    style=TrackStyle.TUBE,
                    marble_diameter=16.0,
                    channel_width=20.0,
                    wall_thickness=3.0
                )
            }
            
            # Generate models for each profile
            for profile_name, profile in track_profiles.items():
                print(f"\\n   🏗️  Creating {profile_name} geometry...")
                
                try:
                    # Generate track geometry
                    geometry = create_track_geometry(
                        path=track_path,
                        physics_sim=physics_sim,
                        profile=profile
                    )
                    
                    # Analyze geometry
                    analysis = analyze_track_geometry(geometry)
                    
                    print(f"       Volume: {analysis['geometry']['volume_cm3']:.1f}cm³")
                    print(f"       Support points: {analysis['support']['attachment_points']}")
                    print(f"       Features: {analysis['features']['count']}")
                    
                    # Create file names
                    base_name = f"{project_name}_{profile_name}"
                    
                    # Export STL
                    try:
                        stl_path = output_dir / f"{base_name}.stl"
                        geometry.export_stl(str(stl_path))
                        generated_files.append(str(stl_path))
                        
                        if stl_path.exists():
                            file_size = stl_path.stat().st_size
                            print(f"       ✅ STL: {stl_path.name} ({file_size/1024:.1f} KB)")
                        
                    except Exception as e:
                        print(f"       ⚠️  STL export failed: {e}")
                    
                    # Export STEP
                    try:
                        step_path = output_dir / f"{base_name}.step"
                        geometry.export_step(str(step_path))
                        generated_files.append(str(step_path))
                        
                        if step_path.exists():
                            file_size = step_path.stat().st_size
                            print(f"       ✅ STEP: {step_path.name} ({file_size/1024:.1f} KB)")
                        
                    except Exception as e:
                        print(f"       ⚠️  STEP export failed: {e}")
                    
                    # Create detailed report
                    report_path = output_dir / f"{base_name}_report.txt"
                    with open(report_path, 'w') as f:
                        f.write(f"3D Model Report: {project_name} - {profile_name}\\n")
                        f.write("=" * 60 + "\\n\\n")
                        
                        f.write(f"Source Project:\\n")
                        f.write(f"  Name: {project_name}\\n")
                        f.write(f"  Original files: {project_dir}\\n")
                        if 'project' in project_data:
                            proj_info = project_data['project']
                            f.write(f"  Seed: {proj_info.get('seed', 'Unknown')}\\n")
                            f.write(f"  Created: {proj_info.get('timestamp', 'Unknown')}\\n")
                        f.write(f"\\n")
                        
                        f.write(f"Track Path:\\n")
                        f.write(f"  Total length: {track_path.total_length:.1f}mm\\n")
                        f.write(f"  Control points: {len(track_path.control_points)}\\n")
                        f.write(f"  Sample points: {len(track_path.points)}\\n")
                        f.write(f"\\n")
                        
                        if physics_sim:
                            f.write(f"Physics Simulation:\\n")
                            f.write(f"  Max velocity: {physics_analysis['summary']['max_velocity']:.2f} m/s\\n")
                            f.write(f"  Max lateral G: {physics_analysis['summary']['max_lateral_g']:.2f}g\\n")
                            f.write(f"  Energy loss: {physics_sim.total_energy_loss:.3f}J\\n")
                            f.write(f"  Completion time: {physics_sim.completion_time:.2f}s\\n")
                            f.write(f"  Valid: {'Yes' if physics_analysis['is_valid'] else 'No'}\\n")
                            f.write(f"\\n")
                        
                        f.write(f"Collision Analysis:\\n")
                        f.write(f"  Total intersections: {len(collision_report.intersections)}\\n")
                        f.write(f"  Collisions: {collision_report.collision_count}\\n")
                        f.write(f"  Switchbacks: {collision_report.switchback_count}\\n")
                        f.write(f"  Bridges: {collision_report.bridge_count}\\n")
                        f.write(f"  Min clearance: {collision_report.min_clearance:.1f}mm\\n")
                        f.write(f"  Valid: {'Yes' if collision_report.is_valid else 'No'}\\n")
                        f.write(f"\\n")
                        
                        f.write(f"Track Profile ({profile.style.value}):\\n")
                        f.write(f"  Marble diameter: {profile.marble_diameter:.1f}mm\\n")
                        f.write(f"  Channel: {profile.channel_width:.1f}×{profile.channel_depth:.1f}mm\\n")
                        f.write(f"  Wall thickness: {profile.wall_thickness:.1f}mm\\n")
                        f.write(f"  Wall height: {profile.wall_height:.1f}mm\\n")
                        f.write(f"  Floor thickness: {profile.floor_thickness:.1f}mm\\n")
                        f.write(f"\\n")
                        
                        f.write(f"Generated Geometry:\\n")
                        f.write(f"  Volume: {analysis['geometry']['volume_cm3']:.2f}cm³\\n")
                        f.write(f"  Surface area: {analysis['geometry']['surface_area_cm2']:.1f}cm²\\n")
                        f.write(f"  Support points: {analysis['support']['attachment_points']}\\n")
                        f.write(f"  Features: {analysis['features']['count']} ({', '.join(analysis['features']['types'])})\\n")
                        
                        if analysis['bounding_box']['dimensions']:
                            dims = analysis['bounding_box']['dimensions']
                            f.write(f"  Bounding box: {dims[0]*1000:.0f}×{dims[1]*1000:.0f}×{dims[2]*1000:.0f}mm\\n")
                    
                    print(f"       📄 Report: {report_path.name}")
                    
                except Exception as e:
                    print(f"       ❌ Geometry generation failed: {e}")
                    import traceback
                    traceback.print_exc()
            
        except Exception as e:
            print(f"   ❌ Project processing failed: {e}")
            import traceback
            traceback.print_exc()
    
    # Create summary
    create_project_summary(output_dir, generated_files)
    
    return generated_files, output_dir


def create_project_summary(output_dir: Path, generated_files):
    """Create a summary of all generated project models."""
    print(f"\\n📋 Creating project models summary...")
    
    summary_path = output_dir / "project_models_summary.md"
    with open(summary_path, 'w') as f:
        f.write("# 3D Models from Example Projects\\n\\n")
        f.write("This directory contains 3D track models generated from the existing example projects ")
        f.write("in the marble contraption system.\\n\\n")
        
        f.write("## Source Projects\\n\\n")
        f.write("These models were generated from the complete project pipeline:\\n")
        f.write("1. **Path Definition** - Loaded from saved path data\\n")
        f.write("2. **Physics Simulation** - Loaded from saved physics data\\n")
        f.write("3. **Collision Detection** - Re-run during model generation\\n")
        f.write("4. **Track Generation** - New 3D geometry created with different profiles\\n\\n")
        
        f.write("## Track Profiles Generated\\n\\n")
        f.write("For each project, multiple track styles were created:\\n")
        f.write("- **standard_channel**: 20×8mm channel with 2.5mm walls\\n")
        f.write("- **heavy_duty**: 24×10mm channel with 4mm walls\\n")
        f.write("- **tube_enclosed**: Circular tube with 3mm wall thickness\\n\\n")
        
        f.write("## Files Generated\\n\\n")
        project_files = {}
        for file_path in generated_files:
            file_name = Path(file_path).name
            project_name = file_name.split('_')[0]
            
            if project_name not in project_files:
                project_files[project_name] = []
            project_files[project_name].append(file_name)
        
        for project_name, files in sorted(project_files.items()):
            f.write(f"### {project_name.replace('_', ' ').title()}\\n")
            for file_name in sorted(files):
                if Path(output_dir / file_name).exists():
                    file_size = Path(output_dir / file_name).stat().st_size
                    f.write(f"- **{file_name}** ({file_size/1024:.1f} KB)\\n")
                else:
                    f.write(f"- **{file_name}** (file not found)\\n")
            f.write("\\n")
        
        f.write("## Complete Pipeline Demonstration\\n\\n")
        f.write("These models represent the full workflow:\\n")
        f.write("- ✅ **Configurable curve generation** with physics constraints\\n")
        f.write("- ✅ **Physics simulation** with energy conservation and G-force validation\\n")
        f.write("- ✅ **Collision detection** with switchback and bridge identification\\n")
        f.write("- ✅ **3D track generation** with parametric cross-sections\\n")
        f.write("- 🔄 **Support structure generation** (Stage 5 - coming next)\\n\\n")
        
        f.write("## Next Steps\\n\\n")
        f.write("These tracks are ready for Stage 5 (Support Volume Definition) where:\\n")
        f.write("- Attachment points will be used to define support locations\\n")
        f.write("- Space colonization will create organic support structures\\n")
        f.write("- Complete printable assemblies will be generated\\n")
    
    print(f"   ✅ Summary created: {summary_path.name}")
    return summary_path


if __name__ == "__main__":
    try:
        generated_files, output_dir = generate_models_from_projects()
        
        print(f"\\n🎉 Project Model Generation Complete!")
        print(f"📁 Generated {len(generated_files)} files in: {output_dir}")
        
        if generated_files:
            print(f"\\n🔍 Files ready for review:")
            # Group by project
            projects = set()
            for file_path in generated_files:
                project_name = Path(file_path).stem.split('_')[0]
                projects.add(project_name)
            
            for project in sorted(projects):
                project_files = [f for f in generated_files if f"/{project}_" in f]
                print(f"   📦 {project.replace('_', ' ').title()}: {len(project_files)} files")
        
        print(f"\\n✅ Complete project pipeline demonstrated:")
        print(f"   Path → Physics → Collision → 3D Geometry")
        
    except Exception as e:
        print(f"\\n❌ Generation failed: {e}")
        import traceback
        traceback.print_exc()