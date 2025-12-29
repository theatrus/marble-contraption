"""Create a simple working track using the most basic Build123d operations."""

import numpy as np
from pathlib import Path

try:
    from build123d import *
    BUILD123D_AVAILABLE = True
except ImportError:
    BUILD123D_AVAILABLE = False

def create_simple_box_track():
    """Create the simplest possible track - a rectangular box."""
    print("📦 Creating simple box track...")
    
    try:
        if not BUILD123D_AVAILABLE:
            print("   ❌ Build123d not available")
            return None
        
        # Create a simple box track - 300mm long, 25mm wide, 15mm high
        # This mimics a track channel without complex geometry
        
        print("   Creating main track box...")
        main_box = Box(300, 25, 15)  # length, width, height in mm
        
        # Create the channel cavity by subtracting a smaller box
        print("   Creating channel cavity...")
        cavity = Box(280, 20, 8)  # Slightly smaller and shallow
        cavity = Pos(0, 0, 4) * cavity  # Position cavity above the floor
        
        # Subtract to create the track
        print("   Subtracting cavity...")
        track = main_box - cavity
        
        # Check properties
        volume = track.volume
        area = track.area
        bbox = track.bounding_box()
        
        print(f"   ✅ Track created successfully!")
        print(f"      Volume: {volume:.2f}mm³ = {volume/1000:.2f}cm³")
        print(f"      Surface area: {area:.2f}mm²")
        print(f"      Bounding box: {bbox}")
        
        return track
        
    except Exception as e:
        print(f"   ❌ Failed to create box track: {e}")
        import traceback
        traceback.print_exc()
        return None


def export_simple_track(track):
    """Export the simple track to files."""
    if track is None:
        print("❌ No track to export")
        return []
    
    print("\\n💾 Exporting simple track...")
    
    try:
        from build123d import export_stl, export_step
        
        # Create output directory
        output_dir = Path("simple_track_output")
        output_dir.mkdir(exist_ok=True)
        
        exported_files = []
        
        # Export STL
        stl_path = output_dir / "simple_box_track.stl"
        export_stl(track, str(stl_path))
        
        if stl_path.exists():
            file_size = stl_path.stat().st_size
            print(f"   ✅ STL exported: {stl_path.name} ({file_size/1024:.1f} KB)")
            exported_files.append(str(stl_path))
        
        # Export STEP
        step_path = output_dir / "simple_box_track.step"
        export_step(track, str(step_path))
        
        if step_path.exists():
            file_size = step_path.stat().st_size
            print(f"   ✅ STEP exported: {step_path.name} ({file_size/1024:.1f} KB)")
            exported_files.append(str(step_path))
        
        return exported_files
        
    except Exception as e:
        print(f"   ❌ Export failed: {e}")
        import traceback
        traceback.print_exc()
        return []


def create_linear_track_with_path():
    """Create a track that follows a simple linear path."""
    print("\\n🛤️ Creating linear track with path following...")
    
    try:
        if not BUILD123D_AVAILABLE:
            print("   ❌ Build123d not available")
            return None
        
        # Define a simple straight path
        start_point = Vector(0, 0, 50)      # 50mm high
        end_point = Vector(300, 0, 0)       # Ground level, 300mm away
        
        print(f"   Path: {start_point} to {end_point}")
        
        # Create the path as a line
        path_line = Edge.make_line(start_point, end_point)
        print(f"   Path length: {path_line.length:.1f}mm")
        
        # Create a simple rectangular cross-section for the track
        # Use a sketch to define the profile
        with BuildSketch() as profile_sketch:
            # Simple rectangle - 20mm wide, 10mm high
            Rectangle(20, 10)
        
        print(f"   Profile area: {profile_sketch.area:.1f}mm²")
        
        # Try to extrude the profile along the path
        print("   Attempting extrusion along path...")
        
        # Use the simplest possible approach - sweep a face along an edge
        try:
            # Convert profile to a face
            profile_face = Face.make_from_wires(profile_sketch)
            
            # Create the track by sweeping
            track_solid = Solid.sweep(profile_face, path_line)
            
            print(f"   ✅ Track created by sweeping!")
            print(f"      Volume: {track_solid.volume:.2f}mm³ = {track_solid.volume/1000:.2f}cm³")
            
            return track_solid
            
        except Exception as sweep_error:
            print(f"   ⚠️  Sweep failed: {sweep_error}")
            
            # Fall back to creating a series of boxes along the path
            print("   Falling back to segmented boxes...")
            
            # Create multiple small boxes along the path
            segments = 10
            boxes = []
            
            for i in range(segments):
                t = i / (segments - 1)
                
                # Interpolate position along path
                pos = start_point + t * (end_point - start_point)
                
                # Create a small box at this position
                segment_box = Box(35, 20, 10)  # 35mm long segments
                segment_box = Pos(pos.X, pos.Y, pos.Z) * segment_box
                
                boxes.append(segment_box)
            
            # Union all boxes
            if len(boxes) > 1:
                track_solid = boxes[0]
                for box in boxes[1:]:
                    track_solid = track_solid + box
            else:
                track_solid = boxes[0]
            
            print(f"   ✅ Track created from {len(boxes)} segments!")
            print(f"      Volume: {track_solid.volume:.2f}mm³ = {track_solid.volume/1000:.2f}cm³")
            
            return track_solid
    
    except Exception as e:
        print(f"   ❌ Linear track creation failed: {e}")
        import traceback
        traceback.print_exc()
        return None


def test_track_with_channel():
    """Create a proper U-shaped channel track."""
    print("\\n🏗️ Creating U-shaped channel track...")
    
    try:
        if not BUILD123D_AVAILABLE:
            print("   ❌ Build123d not available")
            return None
        
        # Create the track profile as a proper U-shape
        with BuildSketch() as profile_sketch:
            # Outer rectangle
            outer_rect = Rectangle(25, 15)
            
            # Inner rectangle for the channel
            inner_rect = Rectangle(20, 8)
            inner_rect = Pos(0, 3.5) * inner_rect  # Position above the floor
            
            # Subtract to create U-shape
            u_profile = outer_rect - inner_rect
        
        print(f"   U-profile area: {u_profile.area:.1f}mm²")
        
        # Create a simple straight path
        path_length = 250
        path_line = Edge.make_line(Vector(0, 0, 0), Vector(path_length, 0, 0))
        
        print(f"   Extruding U-profile along {path_length}mm path...")
        
        # Extrude the profile along the path
        channel_track = extrude(u_profile, amount=path_length, dir=Vector(1, 0, 0))
        
        print(f"   ✅ U-channel track created!")
        print(f"      Volume: {channel_track.volume:.2f}mm³ = {channel_track.volume/1000:.2f}cm³")
        
        return channel_track
        
    except Exception as e:
        print(f"   ❌ U-channel creation failed: {e}")
        import traceback
        traceback.print_exc()
        return None


def main():
    """Test different track creation approaches."""
    print("🚀 Testing Simple Track Creation")
    print("=" * 40)
    
    tracks_created = []
    
    # Test 1: Simple box track
    box_track = create_simple_box_track()
    if box_track:
        files = export_simple_track(box_track)
        tracks_created.extend(files)
    
    # Test 2: Linear track with path
    linear_track = create_linear_track_with_path()
    if linear_track:
        try:
            if not BUILD123D_AVAILABLE:
                print("   ❌ Build123d not available")
                return []
            
            output_dir = Path("simple_track_output")
            output_dir.mkdir(exist_ok=True)
            
            # Export linear track
            stl_path = output_dir / "linear_path_track.stl"
            export_stl(linear_track, str(stl_path))
            tracks_created.append(str(stl_path))
            
            step_path = output_dir / "linear_path_track.step"
            export_step(linear_track, str(step_path))
            tracks_created.append(str(step_path))
            
            print(f"   📁 Linear track exported to: {stl_path.name}")
            
        except Exception as e:
            print(f"   ⚠️  Linear track export failed: {e}")
    
    # Test 3: U-shaped channel track
    channel_track = test_track_with_channel()
    if channel_track:
        try:
            if not BUILD123D_AVAILABLE:
                print("   ❌ Build123d not available")
                return []
            
            output_dir = Path("simple_track_output")
            output_dir.mkdir(exist_ok=True)
            
            # Export channel track
            stl_path = output_dir / "u_channel_track.stl"
            export_stl(channel_track, str(stl_path))
            tracks_created.append(str(stl_path))
            
            step_path = output_dir / "u_channel_track.step"
            export_step(channel_track, str(step_path))
            tracks_created.append(str(step_path))
            
            print(f"   📁 U-channel track exported to: {stl_path.name}")
            
        except Exception as e:
            print(f"   ⚠️  U-channel export failed: {e}")
    
    # Summary
    print(f"\\n🎉 Track Creation Test Complete!")
    print(f"   Generated {len(tracks_created)} files:")
    for track_file in tracks_created:
        file_path = Path(track_file)
        if file_path.exists():
            file_size = file_path.stat().st_size
            print(f"     ✅ {file_path.name} ({file_size/1024:.1f} KB)")
        else:
            print(f"     ❌ {file_path.name} (not found)")
    
    if tracks_created:
        print(f"\\n✅ Success! Valid 3D track models created.")
        print(f"   Files in: simple_track_output/")
    else:
        print(f"\\n❌ No valid tracks created.")


if __name__ == "__main__":
    main()