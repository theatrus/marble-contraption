"""Profile viewer CLI command for visualizing track cross-sections."""

import matplotlib.pyplot as plt
from pathlib import Path
import argparse

def render_with_python_3d(stl_file, output_file):
    """Try to render STL using Python 3D libraries."""
    try:
        # Try using trimesh + matplotlib for 3D rendering
        import trimesh
        import matplotlib.pyplot as plt
        from mpl_toolkits.mplot3d import Axes3D
        
        # Load the STL mesh
        mesh = trimesh.load(str(stl_file))
        
        # Debug: print mesh info to understand orientation
        print(f"   Mesh bounds: {mesh.bounds}")
        print(f"   Mesh extents: {mesh.extents}")
        
        # Create 3D plot
        fig = plt.figure(figsize=(12, 10))
        ax = fig.add_subplot(111, projection='3d')
        
        # Plot the mesh
        vertices = mesh.vertices
        faces = mesh.faces
        
        # Create a 3D mesh plot
        ax.plot_trisurf(vertices[:, 0], vertices[:, 1], vertices[:, 2], 
                       triangles=faces, alpha=0.8, color='lightblue', 
                       edgecolor='blue', linewidth=0.1)
        
        # Set labels and title
        ax.set_xlabel('X (mm)')
        ax.set_ylabel('Y (mm)')
        ax.set_zlabel('Z (mm)')
        ax.set_title(f'Track Profile Cross-Section')
        
        # Set equal aspect ratio
        max_range = max(vertices.max(axis=0) - vertices.min(axis=0))
        center = (vertices.max(axis=0) + vertices.min(axis=0)) / 2
        ax.set_xlim(center[0] - max_range/2, center[0] + max_range/2)
        ax.set_ylim(center[1] - max_range/2, center[1] + max_range/2)
        ax.set_zlim(center[2] - max_range/2, center[2] + max_range/2)
        
        # Set viewing angle to show the U-shaped cross-section clearly  
        # Based on mesh bounds: X=width (-11.6 to 11.6), Y=height (-8.5 to 5.0), Z=extrusion (0 to 2)
        # The U-shape profile is in the X-Y plane, so we want to look along the Z-axis to see it face-on
        # But we need to see it from the "front" to see the U-shape opening upward
        
        # Look directly at the front face of the cross-section (the U-shaped end)
        # The profile face is in the X-Y plane at Z=0 or Z=2, so look along Z-axis
        ax.view_init(elev=90, azim=0)  # Top-down view to see X-Y plane (the profile shape)
        
        plt.tight_layout()
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        plt.close()
        
        return True
        
    except ImportError:
        # Try using open3d if available
        try:
            import open3d as o3d
            import numpy as np
            
            # Load mesh
            mesh = o3d.io.read_triangle_mesh(str(stl_file))
            
            # Create visualizer
            vis = o3d.visualization.Visualizer()
            vis.create_window(visible=False, width=1200, height=800)
            vis.add_geometry(mesh)
            
            # Set camera view
            ctr = vis.get_view_control()
            ctr.set_front([0, 0, -1])
            ctr.set_up([0, 1, 0])
            
            # Capture screenshot
            vis.capture_screen_image(str(output_file))
            vis.destroy_window()
            
            return True
            
        except ImportError:
            return False
    except Exception:
        return False

def render_profile_cross_section(marble_size: float = 16.0, output_dir: str = "profile_outputs", floor_thickness: float = 1.5):
    """Render the track profile cross-section to see the actual shape."""
    from marble_contraption.track import TrackProfile, TrackGenerator
    from build123d import export_stl, extrude
    
    # Create profile for specified marble
    profile = TrackProfile.for_marble_size(marble_size)
    generator = TrackGenerator(profile=profile)
    
    # Store floor thickness for the generator to use
    generator._floor_thickness = floor_thickness
    
    # Get the profile sketch
    profile_sketch = generator._create_profile_sketch()
    
    # Create output directory
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True)
    
    # Export as STL for external viewing
    profile_3d = extrude(profile_sketch, amount=5)  # 5mm thick slice
    stl_file = output_path / f"profile_{marble_size}mm.stl"
    export_stl(profile_3d, str(stl_file))
    
    print(f"✅ Profile cross-section saved as {stl_file}")
    
    # Generate a proper image using external STL rendering software
    try:
        # First, create a small cross-section extrusion for validation
        cross_section_3d = extrude(profile_sketch, amount=2)  # 2mm thick cross-section
        
        # Export the cross-section STL
        cross_section_stl = output_path / f"cross_section_{marble_size}mm.stl"
        export_stl(cross_section_3d, str(cross_section_stl))
        print(f"✅ Cross-section STL saved as {cross_section_stl}")
        
        # Try to render the STL to an image using external software
        image_file = output_path / f"profile_{marble_size}mm_rendered.png"
        
        # Check if we have any STL viewers/renderers available
        import subprocess
        import shutil
        
        rendered = False
        
        # Try different STL rendering approaches
        renderers = [
            # Try meshlab (if available)
            lambda: subprocess.run([
                'meshlabserver', '-i', str(cross_section_stl), 
                '-o', str(image_file.with_suffix('.png')), 
                '-s', 'render_screenshot.mlx'
            ], capture_output=True),
            
            # Try blender (if available) 
            lambda: subprocess.run([
                'blender', '--background', '--python-expr',
                f"import bpy; bpy.ops.import_mesh.stl(filepath='{cross_section_stl}'); bpy.ops.render.render(write_still=True, filepath='{image_file}')"
            ], capture_output=True),
            
            # Try using Python libraries for 3D rendering
            lambda: render_with_python_3d(cross_section_stl, image_file)
        ]
        
        for renderer in renderers:
            try:
                result = renderer()
                if hasattr(result, 'returncode') and result.returncode == 0:
                    rendered = True
                    print(f"✅ STL rendered to image: {image_file}")
                    break
                elif result is True:  # Python renderer succeeded
                    rendered = True
                    break
            except (subprocess.CalledProcessError, FileNotFoundError, Exception):
                continue
        
        if not rendered:
            print(f"   Note: No external STL renderers available. Using STL file directly.")
            print(f"   Suggestion: View {cross_section_stl} in a 3D viewer like:")
            print(f"   - FreeCAD, Blender, MeshLab, or online STL viewers")
            print(f"   - Or use online STL viewers like viewstl.com")
        else:
            print(f"✅ 3D rendered image saved as {image_file}")
            
        return str(cross_section_stl)
            
    except Exception as e:
        print(f"   Note: Could not extract 2D profile data: {e}")
        return None

def main():
    """CLI entry point for profile viewer."""
    parser = argparse.ArgumentParser(description='View track profile cross-sections')
    parser.add_argument('--marble-size', type=float, default=16.0, 
                       help='Marble diameter in mm (default: 16.0)')
    parser.add_argument('--output-dir', type=str, default='profile_outputs',
                       help='Output directory for files (default: profile_outputs)')
    parser.add_argument('--floor-thickness', type=float, default=1.5,
                       help='Floor thickness under marble in mm (default: 1.5mm)')
    
    args = parser.parse_args()
    
    print(f"🎨 Generating track profile for {args.marble_size}mm marble...")
    
    vertices = render_profile_cross_section(args.marble_size, args.output_dir, args.floor_thickness)
    
    print(f"\n📐 Profile Analysis:")
    from marble_contraption.track import TrackProfile
    profile = TrackProfile.for_marble_size(args.marble_size)
    print(f"   Marble diameter: {profile.marble_diameter}mm")
    print(f"   Channel width: {profile.channel_width}mm") 
    print(f"   Wall thickness: {profile.wall_thickness}mm")
    print(f"   Floor thickness: {profile.floor_thickness}mm")
    
    if vertices:
        print(f"   Profile vertices: {len(vertices)}")
        
    print("\n✨ Profile generation complete!")
    print("   - View the STL in a 3D viewer to see the actual profile shape")
    print("   - Check the PNG for a 2D cross-section view")

if __name__ == "__main__":
    main()