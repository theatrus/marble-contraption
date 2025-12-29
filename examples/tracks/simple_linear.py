"""Simple Linear Track Example

A basic linear track for testing and demonstration.
This is the simplest possible marble track - a straight channel with gentle decline.
"""

from pathlib import Path
from marble_contraption.path import create_track_path
from marble_contraption.track import (
    create_track_geometry, 
    TrackProfile,
    TrackStyle,
    analyze_track_geometry
)


def create_simple_linear_track():
    """Create a basic linear track."""
    print("🛤️ Creating Simple Linear Track")
    
    # Simple straight path: 30cm long, 10cm height drop
    control_points = [
        (0.0, 0.0, 100.0),    # Start: 100mm high
        (150.0, 0.0, 50.0),   # Middle: 50mm high  
        (300.0, 0.0, 0.0),    # End: ground level
    ]
    
    # Create path with minimal smoothing for straight line
    path = create_track_path(
        control_points=control_points,
        smoothness=0.0,
        n_samples=50,
        degree=2
    )
    
    print(f"   Path: {path.total_length:.0f}mm long")
    
    # Use thin U-shaped channel profile for standard 16mm marble
    profile = TrackProfile(
        style=TrackStyle.CHANNEL,
        marble_diameter=16.0,
        # The new thin profile parameters are handled in _create_channel_profile
    )
    
    # Generate 3D track geometry
    geometry = create_track_geometry(path, profile=profile)
    analysis = analyze_track_geometry(geometry)
    
    print(f"   Track: {analysis['geometry']['volume_cm3']:.1f}cm³")
    print(f"   Support points: {analysis['support']['attachment_points']}")
    
    return path, profile, geometry


def export_example(path, profile, geometry, output_dir="examples/tracks/outputs"):
    """Export the simple linear track."""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Export 3D files
    stl_file = output_path / "simple_linear_track.stl"
    step_file = output_path / "simple_linear_track.step"
    
    geometry.export_stl(str(stl_file))
    geometry.export_step(str(step_file))
    
    # Create README
    readme_file = output_path / "simple_linear_README.md"
    with open(readme_file, 'w') as f:
        f.write("# Simple Linear Track\\n\\n")
        f.write("Basic straight track for testing and demonstration.\\n\\n")
        f.write(f"## Specifications\\n")
        f.write(f"- **Length**: {path.total_length:.0f}mm\\n")
        f.write(f"- **Profile**: Spherical channel for 16mm marbles\\n")
        f.write(f"- **Files**: `{stl_file.name}`, `{step_file.name}`\\n\\n")
        f.write(f"## Usage\\n")
        f.write(f"Perfect for:\\n")
        f.write(f"- Testing 3D printing settings\\n")
        f.write(f"- Verifying marble physics\\n")
        f.write(f"- Learning the track generation system\\n")
    
    print(f"   ✅ Exported to: {output_path}")
    return [str(stl_file), str(step_file), str(readme_file)]


if __name__ == "__main__":
    path, profile, geometry = create_simple_linear_track()
    files = export_example(path, profile, geometry)
    print(f"\\n📁 Simple linear track ready: {len(files)} files")