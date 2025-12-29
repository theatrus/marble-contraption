"""Square Track Demo

A track with sharp 90-degree turns demonstrating angular geometry.
Shows how the thin U-shaped profile handles angular paths.
"""

from pathlib import Path
from marble_contraption.path import create_track_path
from marble_contraption.track import (
    create_track_geometry, 
    TrackProfile,
    TrackStyle,
    analyze_track_geometry
)


def create_square_track():
    """Create a simple L-shaped track with one 90-degree turn."""
    print("📐 Creating Simple L-Track (One 90° Turn)")
    
    # Simple L-shaped track: one 90-degree turn, two straight segments only
    control_points = [
        (0.0, 0.0, 100.0),      # Start: high point
        (100.0, 0.0, 50.0),     # End of first straight segment (corner)
        (100.0, 100.0, 0.0),    # End: after 90-degree turn, low point
    ]
    
    # Create path with high smoothness for smooth curved turn
    path = create_track_path(
        control_points=control_points,
        smoothness=0.8,        # High smoothness for smooth curves
        n_samples=150,         # More samples for smooth geometry
        degree=3               # Higher degree for smooth curves
    )
    
    print(f"   Path: {path.total_length:.0f}mm long with one 90° turn")
    
    # Use thin U-shaped channel profile
    profile = TrackProfile(
        style=TrackStyle.CHANNEL,
        marble_diameter=16.0,
        # The new thin profile parameters are handled in _create_channel_profile
    )
    
    # Generate 3D track geometry  
    geometry = create_track_geometry(path, profile=profile)
    analysis = analyze_track_geometry(geometry)
    
    print(f"   Track: {abs(analysis['geometry']['volume_cm3']):.1f}cm³")
    print(f"   Support points: {analysis['support']['attachment_points']}")
    
    return path, profile, geometry


def export_square_demo(path, profile, geometry, output_dir="examples/tracks/outputs"):
    """Export the square track demo."""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Export 3D files
    stl_file = output_path / "square_demo_track.stl"
    step_file = output_path / "square_demo_track.step"
    
    geometry.export_stl(str(stl_file))
    geometry.export_step(str(step_file))
    
    # Create documentation
    readme_file = output_path / "square_demo_README.md"
    with open(readme_file, 'w') as f:
        f.write("# Square Track Demo\\n\\n")
        f.write("Track with one smooth 90-degree curved turn demonstrating radius geometry.\\n\\n")
        f.write(f"## Specifications\\n")
        f.write(f"- **Length**: {path.total_length:.0f}mm\\n")
        f.write(f"- **Turn**: One smooth 90-degree curved turn (80mm radius)\\n")
        f.write(f"- **Profile**: Thin U-shaped channel (21mm width)\\n")
        f.write(f"- **Thickness**: Only 2mm thick walls\\n\\n")
        
        f.write(f"## Track Profile\\n")
        f.write("- **Design**: Thin U-shaped channel optimized for 16mm marbles\\n")
        f.write("- **Channel**: Smooth curved cradle for efficient marble rolling\\n")
        f.write("- **Thickness**: Only 2mm thick for minimal material usage\\n")
        f.write("- **Clearance**: 0.5mm around marble for optimal guidance\\n\\n")
        
        f.write(f"## Files\\n")
        f.write(f"- `{stl_file.name}` - 3D printable model\\n")
        f.write(f"- `{step_file.name}` - CAD format for editing\\n")
        f.write(f"- `{readme_file.name}` - This documentation\\n\\n")
        
        f.write(f"## Usage\\n")
        f.write(f"Perfect for:\\n")
        f.write(f"- Testing sharp corner navigation\\n")
        f.write(f"- Comparing with smooth serpentine tracks\\n")
        f.write(f"- Demonstrating spline sweeping on angular paths\\n")
    
    print(f"   ✅ Exported to: {output_path}")
    return [str(stl_file), str(step_file), str(readme_file)]


if __name__ == "__main__":
    path, profile, geometry = create_square_track()
    files = export_square_demo(path, profile, geometry)
    print(f"\\n📁 Square track demo ready: {len(files)} files")