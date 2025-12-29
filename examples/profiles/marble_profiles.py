"""Track Profile Examples

Demonstrates different track profiles optimized for various marble sizes.
Shows how spherical channels provide better marble physics than rectangular ones.
"""

from pathlib import Path
from marble_contraption.track import TrackProfile, TrackStyle


def create_profile_examples():
    """Create examples of track profiles for different marble sizes."""
    print("📐 Creating Track Profile Examples")
    
    # Standard marble sizes and their optimized profiles
    marble_profiles = {}
    
    marble_sizes = [
        ("Small Craft", 12.0),
        ("Standard Game", 16.0), 
        ("Large Decorative", 20.0),
        ("Jumbo Display", 25.0)
    ]
    
    for marble_name, diameter in marble_sizes:
        print(f"   Creating profile for {marble_name} ({diameter}mm) marbles...")
        
        # Create optimized profile
        profile = TrackProfile.for_marble_size(diameter)
        
        marble_profiles[marble_name] = {
            'diameter': diameter,
            'profile': profile,
            'specs': {
                'channel_width': profile.channel_width,
                'channel_depth': profile.channel_depth,
                'wall_thickness': profile.wall_thickness,
                'wall_height': profile.wall_height,
                'floor_thickness': profile.floor_thickness,
                'clearance': (profile.channel_width - diameter) / 2,
                'containment_ratio': profile.channel_depth / diameter
            }
        }
    
    return marble_profiles


def create_style_comparison():
    """Compare different track styles for the same marble.""" 
    print("\\n🎨 Creating Style Comparison")
    
    marble_diameter = 16.0  # Standard marble
    
    styles = {
        "Channel (Optimized)": TrackProfile.for_marble_size(marble_diameter),
        
        "Tube (Enclosed)": TrackProfile(
            style=TrackStyle.TUBE,
            marble_diameter=marble_diameter,
            channel_width=marble_diameter + 4.0,  # Used as diameter
            wall_thickness=3.0
        ),
        
        "Rails (Contact)": TrackProfile(
            style=TrackStyle.RAILS,
            marble_diameter=marble_diameter,
            channel_width=marble_diameter + 2.0,
            wall_thickness=4.0,
            wall_height=marble_diameter * 0.6
        ),
        
        "Groove (Surface)": TrackProfile(
            style=TrackStyle.GROOVE,
            marble_diameter=marble_diameter,
            channel_width=marble_diameter + 4.0,
            channel_depth=marble_diameter * 0.4,
            wall_thickness=5.0
        )
    }
    
    print(f"   Comparing {len(styles)} styles for {marble_diameter}mm marbles")
    
    return styles


def export_profile_documentation(marble_profiles, styles, output_dir="examples/profiles/outputs"):
    """Create comprehensive documentation for all profiles."""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Main profile guide
    guide_file = output_path / "profile_guide.md"
    with open(guide_file, 'w') as f:
        f.write("# Track Profile Guide\\n\\n")
        f.write("Complete guide to track profiles optimized for different marble sizes and use cases.\\n\\n")
        
        f.write("## Marble Size Profiles\\n\\n")
        f.write("Optimized spherical channel profiles for different marble sizes:\\n\\n")
        
        f.write("| Marble Type | Diameter | Channel | Depth | Walls | Clearance | Containment |\\n")
        f.write("|-------------|----------|---------|--------|-------|-----------|-------------|\\n")
        
        for marble_name, data in marble_profiles.items():
            specs = data['specs']
            f.write(f"| {marble_name} | {data['diameter']:.1f}mm | ")
            f.write(f"{specs['channel_width']:.1f}mm | {specs['channel_depth']:.1f}mm | ")
            f.write(f"{specs['wall_thickness']:.1f}mm | {specs['clearance']:.1f}mm | ")
            f.write(f"{specs['containment_ratio']:.0%} |\\n")
        
        f.write("\\n### Design Principles\\n\\n")
        f.write("- **Spherical cradle**: Channel bottom follows circular arc\\n")
        f.write("- **Optimal clearance**: 3mm minimum on each side\\n") 
        f.write("- **60% containment**: Channel depth = 60% of marble diameter\\n")
        f.write("- **20% wall ratio**: Wall thickness = 20% of marble diameter\\n")
        f.write("- **Structural scaling**: All dimensions scale with marble size\\n\\n")
        
        f.write("## Track Style Comparison\\n\\n")
        f.write("Different track styles for 16mm standard marbles:\\n\\n")
        
        for style_name, profile in styles.items():
            f.write(f"### {style_name}\\n")
            f.write(f"- **Style**: {profile.style.value}\\n")
            f.write(f"- **Channel**: {profile.channel_width:.1f}×{profile.channel_depth:.1f}mm\\n")
            f.write(f"- **Walls**: {profile.wall_thickness:.1f}mm thick, {profile.wall_height:.1f}mm high\\n")
            
            if profile.style == TrackStyle.CHANNEL:
                f.write(f"- **Design**: Open U-channel with spherical bottom\\n")
                f.write(f"- **Best for**: General purpose, easy printing, good visibility\\n")
            elif profile.style == TrackStyle.TUBE:
                f.write(f"- **Design**: Enclosed circular tube\\n")
                f.write(f"- **Best for**: Continuous contact, quiet operation, dust protection\\n")
            elif profile.style == TrackStyle.RAILS:
                f.write(f"- **Design**: Dual rail contact points\\n")
                f.write(f"- **Best for**: Minimal material, precise marble control\\n")
            elif profile.style == TrackStyle.GROOVE:
                f.write(f"- **Design**: Channel cut into solid surface\\n")
                f.write(f"- **Best for**: Integration into furniture, robust construction\\n")
            
            f.write(f"\\n")
        
        f.write("## Usage Examples\\n\\n")
        f.write("```python\\n")
        f.write("from marble_contraption.track import TrackProfile\\n\\n")
        f.write("# Create optimized profile for 16mm marble\\n")
        f.write("profile = TrackProfile.for_marble_size(16.0)\\n\\n")
        f.write("# Create custom profile\\n")
        f.write("profile = TrackProfile(\\n")
        f.write("    marble_diameter=16.0,\\n")
        f.write("    channel_width=22.0,\\n")
        f.write("    channel_depth=9.6,\\n")
        f.write("    wall_thickness=3.2\\n")
        f.write(")\\n")
        f.write("```\\n\\n")
        
        f.write("## 3D Printing Guidelines\\n\\n")
        f.write("### Layer Height\\n")
        f.write("- Use 1/5 of wall thickness or smaller\\n")
        f.write("- Example: 3mm walls → 0.6mm max layer height\\n\\n")
        
        f.write("### Nozzle Size\\n")
        f.write("- Use 1/2 of wall thickness or smaller\\n")
        f.write("- Example: 3mm walls → 1.5mm max nozzle\\n\\n")
        
        f.write("### Support Material\\n")
        f.write("- **Channel tracks**: Supports needed for overhangs in spherical channel\\n")
        f.write("- **Tube tracks**: Supports needed for enclosed sections\\n")
        f.write("- **Rails/Groove**: Minimal supports required\\n\\n")
        
        f.write("### Post-Processing\\n")
        f.write("- Light sanding of channel interior for smoothness\\n")
        f.write("- Test with actual marble before final assembly\\n")
        f.write("- Consider acetone smoothing for ABS prints\\n")
    
    # Individual profile files for programmatic use
    for marble_name, data in marble_profiles.items():
        safe_name = marble_name.lower().replace(" ", "_")
        profile_file = output_path / f"{safe_name}_profile.py"
        
        with open(profile_file, 'w') as f:
            f.write(f'"""Optimized profile for {marble_name} ({data["diameter"]}mm) marbles."""\\n\\n')
            f.write(f'from marble_contraption.track import TrackProfile\\n\\n')
            f.write(f'def get_profile():\\n')
            f.write(f'    """Get optimized profile for {data["diameter"]}mm marbles."""\\n')
            f.write(f'    return TrackProfile.for_marble_size({data["diameter"]})\\n')
    
    print(f"   ✅ Documentation exported to: {output_path}")
    return str(guide_file)


if __name__ == "__main__":
    marble_profiles = create_profile_examples()
    styles = create_style_comparison()
    guide_file = export_profile_documentation(marble_profiles, styles)
    
    print(f"\\n📁 Profile examples ready:")
    print(f"   📖 Guide: {Path(guide_file).name}")
    print(f"   📐 {len(marble_profiles)} marble size profiles")
    print(f"   🎨 {len(styles)} style comparisons")