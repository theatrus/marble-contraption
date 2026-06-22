"""Stage 4: Track Generation - Create 3D track geometry using Build123d."""

import numpy as np
import math
from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Dict, Any
from enum import Enum
import warnings

try:
    from build123d import *
    BUILD123D_AVAILABLE = True
except ImportError:
    BUILD123D_AVAILABLE = False
    warnings.warn("Build123d not available. Track generation will be limited to mockups.")

from ..path.definition import TrackPath, PathPoint
from ..path.physics_sim import PhysicsSimulation


class TrackStyle(Enum):
    """Different track channel styles."""
    CHANNEL = "channel"          # Open channel (most common)
    TUBE = "tube"               # Enclosed tube 
    RAILS = "rails"             # Rail-based track
    GROOVE = "groove"           # Groove in surface


class FeatureType(Enum):
    """Types of track features."""
    ENTRY_FUNNEL = "entry_funnel"
    EXIT_FUNNEL = "exit_funnel"
    CATCHER = "catcher"
    CONNECTOR = "connector"
    SUPPORT_MOUNT = "support_mount"


@dataclass
class TrackProfile:
    """Cross-sectional profile of the track."""
    style: TrackStyle = TrackStyle.CHANNEL
    marble_diameter: float = 16.0        # mm
    channel_width: float = 20.0          # mm (should be > marble_diameter)
    channel_depth: float = 8.0           # mm (depth of spherical channel)
    wall_thickness: float = 3.0          # mm (thicker for structural integrity)
    wall_height: float = 12.0            # mm (above channel floor)
    floor_thickness: float = 4.0         # mm (thicker floor for strength)
    fillet_radius: float = 1.0           # mm (rounding edges)
    use_banking: bool = True             # Apply banking angles from physics simulation
    max_banking_degrees: float = 15.0    # Maximum banking angle in degrees
    
    def __post_init__(self):
        """Validate profile parameters and set optimal defaults for spherical channels."""
        if self.channel_width <= self.marble_diameter:
            raise ValueError(f"Channel width {self.channel_width}mm must be > marble diameter {self.marble_diameter}mm")
        
        # For spherical channels, depth should accommodate at least half the marble
        min_depth = self.marble_diameter / 2
        if self.channel_depth < min_depth:
            warnings.warn(f"Channel depth {self.channel_depth}mm increased to {min_depth}mm for proper marble cradle")
            self.channel_depth = min_depth
        
        # Ensure channel width provides clearance for marble
        min_width = self.marble_diameter + 4.0  # 2mm clearance on each side
        if self.channel_width < min_width:
            warnings.warn(f"Channel width {self.channel_width}mm increased to {min_width}mm for marble clearance")
            self.channel_width = min_width
    
    @classmethod
    def for_marble_size(cls, marble_diameter: float, style: TrackStyle = TrackStyle.CHANNEL) -> 'TrackProfile':
        """Create optimized track profile for specific marble size."""
        return cls(
            style=style,
            marble_diameter=marble_diameter,
            channel_width=marble_diameter + 6.0,    # 3mm clearance each side
            channel_depth=marble_diameter * 0.6,    # 60% marble diameter for good cradle
            wall_thickness=max(3.0, marble_diameter * 0.2),  # 20% of marble diameter
            wall_height=marble_diameter * 0.8,      # 80% of marble diameter
            floor_thickness=max(4.0, marble_diameter * 0.25)  # 25% of marble diameter
        )


@dataclass 
class TrackFeature:
    """A feature added to the track."""
    feature_type: FeatureType
    position: Tuple[float, float, float]  # 3D position
    orientation: Tuple[float, float, float]  # Rotation angles (degrees)
    parameters: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TrackGeometry:
    """Complete 3D track geometry."""
    main_geometry: Any = None            # Build123d Part/Compound
    features: List[TrackFeature] = field(default_factory=list)
    attachment_points: List[Tuple[float, float, float]] = field(default_factory=list)
    bounding_box: Tuple[Tuple[float, float, float], Tuple[float, float, float]] = None
    volume: float = 0.0                  # mm³
    surface_area: float = 0.0            # mm²
    center_of_mass: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    
    def export_step(self, filename: str):
        """Export geometry to STEP file."""
        if not BUILD123D_AVAILABLE or self.main_geometry is None:
            raise RuntimeError("Build123d not available or no geometry to export")
        
        export_step(self.main_geometry, filename)
    
    def export_stl(self, filename: str, resolution: float = 0.1):
        """Export geometry to STL file."""
        if not BUILD123D_AVAILABLE or self.main_geometry is None:
            raise RuntimeError("Build123d not available or no geometry to export")
            
        export_stl(self.main_geometry, filename, resolution)


class TrackGenerator:
    """Generates 3D track geometry from path and simulation data."""
    
    def __init__(self, profile: TrackProfile):
        self.profile = profile
        
        if not BUILD123D_AVAILABLE:
            warnings.warn("Build123d not available. Track generation will create mockup data only.")
    
    def generate_track(
        self, 
        path: TrackPath, 
        physics_sim: Optional[PhysicsSimulation] = None
    ) -> TrackGeometry:
        """
        Generate complete 3D track geometry.
        
        Args:
            path: Track path definition
            physics_sim: Physics simulation for banking angles
            
        Returns:
            TrackGeometry with 3D representation
        """
        print(f"🏗️  Generating 3D track geometry...")
        print(f"   Style: {self.profile.style.value}")
        print(f"   Profile: {self.profile.channel_width:.1f}×{self.profile.channel_depth:.1f}mm channel")
        print(f"   Path: {len(path.points)} points, {path.total_length:.0f}mm long")
        
        if not BUILD123D_AVAILABLE:
            return self._create_mockup_geometry(path, physics_sim)
        
        # Step 4.1: Create channel cross-section profile
        profile_sketch = self._create_profile_sketch()
        
        # Step 4.2 & 4.3: Apply banking and sweep along path
        main_solid = self._sweep_profile_along_path(profile_sketch, path, physics_sim)
        
        # Step 4.4: Add features
        features = self._add_track_features(path, physics_sim)
        
        # Step 4.5: Extract attachment points
        attachment_points = self._extract_attachment_points(path)
        
        # Create geometry object
        geometry = TrackGeometry(
            main_geometry=main_solid,
            features=features,
            attachment_points=attachment_points
        )
        
        # Calculate properties
        geometry = self._calculate_geometry_properties(geometry)
        
        print(f"   ✅ Generated: {geometry.volume/1000:.1f}cm³ volume")
        print(f"   📍 {len(geometry.attachment_points)} attachment points")
        
        return geometry
    
    def _create_mockup_geometry(self, path: TrackPath, physics_sim: Optional[PhysicsSimulation]) -> TrackGeometry:
        """Create mockup geometry when Build123d is not available."""
        print(f"   📋 Creating mockup geometry (Build123d not available)")
        
        # Extract attachment points from path
        attachment_points = []
        for i in range(0, len(path.points), 50):  # Every 50 points
            point = path.points[i]
            attachment_points.append((point.position[0], point.position[1], point.position[2] - 10.0))
        
        # Estimate geometry properties
        estimated_volume = path.total_length * self.profile.channel_width * self.profile.channel_depth
        
        return TrackGeometry(
            main_geometry=None,  # No actual geometry
            attachment_points=attachment_points,
            volume=estimated_volume,
            surface_area=estimated_volume * 2,  # Rough estimate
            center_of_mass=(0.0, 0.0, 0.0)
        )
    
    def _create_profile_sketch(self) -> Any:
        """Create the cross-sectional profile sketch."""
        if self.profile.style == TrackStyle.CHANNEL:
            return self._create_channel_profile()
        elif self.profile.style == TrackStyle.TUBE:
            return self._create_tube_profile()
        elif self.profile.style == TrackStyle.RAILS:
            return self._create_rail_profile()
        elif self.profile.style == TrackStyle.GROOVE:
            return self._create_groove_profile()
        else:
            raise ValueError(f"Unsupported track style: {self.profile.style}")
    
    def _create_channel_profile(self) -> Any:
        """Create thin U-shaped marble track profile - just curved channel with thin walls."""
        from build123d import BuildSketch, Circle
        
        # Calculate dimensions for a thin, elegant marble track
        marble_radius = self.profile.marble_diameter / 2
        
        # Very thin profile design - only ~2mm thick total
        track_thickness = 2.0  # Total track thickness
        clearance = 0.5  # Clearance around marble
        
        # Create inner and outer radii for the U-shaped channel
        inner_radius = marble_radius + clearance  # Channel radius (marble + clearance)
        outer_radius = inner_radius + track_thickness  # Outer edge of track
        
        with BuildSketch() as sk:
            # 1. Create outer semicircle for the track outline (only lower half)
            outer_circle = Circle(outer_radius)
            
            # 2. Create rectangle to cut away top half, leaving only U-shape
            cut_height = outer_radius + 1  # Height to cut away the top
            cut_rect = Rectangle(outer_radius * 3, cut_height)  # Wide rectangle
            cut_rect = Pos(0, cut_height/2) * cut_rect  # Position above centerline
            
            # 3. Create inner semicircle (marble channel) to subtract
            inner_circle = Circle(inner_radius)
            inner_cut_rect = Rectangle(inner_radius * 3, inner_radius + 1)
            inner_cut_rect = Pos(0, (inner_radius + 1)/2) * inner_cut_rect
        
        # Boolean operations: 
        # 1. Cut outer circle to make U-shape
        outer_u = outer_circle - cut_rect
        # 2. Cut inner circle to make channel
        inner_channel = inner_circle - inner_cut_rect  
        # 3. Subtract inner channel from outer U
        track_profile = outer_u - inner_channel
        
        print(f"       Created thin U-shaped marble track profile:")
        print(f"         Marble diameter: {self.profile.marble_diameter}mm")
        print(f"         Track thickness: {track_thickness:.1f}mm")
        print(f"         Inner radius: {inner_radius:.1f}mm (marble channel)")
        print(f"         Outer radius: {outer_radius:.1f}mm") 
        print(f"         Total width: {outer_radius * 2:.1f}mm")
        
        return track_profile
    
    def _create_tube_profile(self) -> Any:
        """Create enclosed tube profile."""
        outer_radius = self.profile.marble_diameter / 2 + self.profile.wall_thickness
        inner_radius = self.profile.marble_diameter / 2 + 1.0  # 1mm clearance
        
        with BuildSketch() as sk:
            outer_circle = Circle(outer_radius)
            inner_circle = Circle(inner_radius)
        
        return outer_circle - inner_circle
    
    def _create_rail_profile(self) -> Any:
        """Create rail-based profile.""" 
        with BuildSketch() as sk:
            # Left rail
            left_rail = Rectangle(self.profile.wall_thickness, self.profile.wall_height)
            left_rail = Pos(-self.profile.channel_width/2, 0) * left_rail
            
            # Right rail
            right_rail = Rectangle(self.profile.wall_thickness, self.profile.wall_height)
            right_rail = Pos(self.profile.channel_width/2, 0) * right_rail
        
        return left_rail + right_rail
    
    def _create_groove_profile(self) -> Any:
        """Create groove-in-surface profile."""
        with BuildSketch() as sk:
            # Base plate
            base_width = self.profile.channel_width + 4 * self.profile.wall_thickness
            base_rect = Rectangle(base_width, self.profile.floor_thickness)
            
            # Groove cavity
            groove_rect = Rectangle(self.profile.channel_width, self.profile.channel_depth)
            groove_rect = Pos(0, self.profile.floor_thickness - self.profile.channel_depth/2) * groove_rect
        
        return base_rect - groove_rect
    
    def _sweep_profile_along_path(
        self, 
        profile_sketch: Any, 
        path: TrackPath, 
        physics_sim: Optional[PhysicsSimulation]
    ) -> Any:
        """Sweep the profile along the path with banking."""
        print(f"   🛤️  Sweeping profile along {len(path.points)} path points...")
        
        try:
            # Use loft between properly oriented profiles for continuous track
            from build123d import loft, Vector, Plane
            
            print(f"   Creating continuous track via loft between oriented profiles...")
            
            # Create oriented profiles at regular intervals along the path
            profile_sections = []
            path_positions = []
            
            # Sample points along the path (every 5th point for better banking capture)
            for i in range(0, len(path.points), 5):
                point = path.points[i]
                path_positions.append(point.position)
            
            # Ensure we include the last point (avoid array comparison)
            if len(path_positions) == 0:
                path_positions.append(path.points[-1].position)
            else:
                last_pos = path_positions[-1]
                final_pos = path.points[-1].position
                # Compare coordinates individually to avoid numpy array comparison error
                if (last_pos[0] != final_pos[0] or 
                    last_pos[1] != final_pos[1] or 
                    last_pos[2] != final_pos[2]):
                    path_positions.append(final_pos)
            
            print(f"   Positioning profiles at {len(path_positions)} locations...")
            
            for i, pos in enumerate(path_positions):
                # Calculate path direction at this point
                if i == 0:
                    # First point: use direction to next point
                    if len(path_positions) > 1:
                        next_pos = path_positions[1]
                        path_dir = Vector(
                            next_pos[0] - pos[0],
                            next_pos[1] - pos[1],
                            next_pos[2] - pos[2]
                        ).normalized()
                    else:
                        path_dir = Vector(1, 0, 0)  # Default
                elif i == len(path_positions) - 1:
                    # Last point: use direction from previous point
                    prev_pos = path_positions[i-1]
                    path_dir = Vector(
                        pos[0] - prev_pos[0],
                        pos[1] - prev_pos[1],
                        pos[2] - prev_pos[2]
                    ).normalized()
                else:
                    # Middle points: use average direction for smoothness
                    prev_pos = path_positions[i-1]
                    next_pos = path_positions[i+1]
                    
                    dir_from = Vector(
                        pos[0] - prev_pos[0],
                        pos[1] - prev_pos[1],
                        pos[2] - prev_pos[2]
                    ).normalized()
                    
                    dir_to = Vector(
                        next_pos[0] - pos[0],
                        next_pos[1] - pos[1],
                        next_pos[2] - pos[2]
                    ).normalized()
                    
                    path_dir = (dir_from + dir_to).normalized()
                
                # Create plane perpendicular to path direction with U opening upward
                plane_origin = Vector(pos[0], pos[1], pos[2])
                world_z = Vector(0, 0, 1)
                
                # Calculate perpendicular vector for profile orientation
                dot_product = path_dir.dot(world_z)
                if abs(dot_product) < 0.9:  # Use abs() to avoid array comparison
                    perp_vector = world_z.cross(path_dir).normalized()
                else:
                    perp_vector = Vector(1, 0, 0)
                
                # Get banking angle first if enabled
                bank_angle = 0.0
                if self.profile.use_banking and physics_sim is not None:
                    # Find closest physics point to current position  
                    path_index = i * 5  # Convert profile index back to path index
                    if path_index < len(physics_sim.physics_points):
                        raw_bank_angle = physics_sim.physics_points[path_index].bank_angle
                        
                        # Clamp banking to reasonable limits
                        import math
                        max_bank_radians = math.radians(self.profile.max_banking_degrees)
                        bank_angle = max(-max_bank_radians, min(max_bank_radians, raw_bank_angle))
                        
                        if abs(bank_angle) > 1e-6 and i < 5:  # Print first few banking applications
                            print(f"   🏦 Banking applied at section {i}: {math.degrees(bank_angle):.1f}° (from {math.degrees(raw_bank_angle):.1f}°)")
                        elif i == 0:
                            print(f"   🏦 First section: no banking needed (angle: {math.degrees(raw_bank_angle):.1f}°)")

                # Apply banking by rotating the perpendicular vector around path direction
                if abs(bank_angle) > 1e-6:
                    # Manual rotation of perp_vector around path_dir by bank_angle
                    import math
                    cos_angle = math.cos(bank_angle)
                    sin_angle = math.sin(bank_angle)
                    
                    # Use Rodrigues' rotation formula: v_rot = v*cos(θ) + (k×v)*sin(θ) + k*(k·v)*(1-cos(θ))
                    # where k is the unit axis (path_dir), v is the vector to rotate (perp_vector)
                    k = path_dir.normalized()  # rotation axis
                    v = perp_vector.normalized()  # vector to rotate
                    
                    k_dot_v = k.dot(v)
                    k_cross_v = k.cross(v)
                    
                    banked_perp_vector = v * cos_angle + k_cross_v * sin_angle + k * k_dot_v * (1 - cos_angle)
                else:
                    banked_perp_vector = perp_vector
                
                # Create plane with (potentially banked) orientation
                plane = Plane(origin=plane_origin, z_dir=path_dir, x_dir=banked_perp_vector)
                
                # Position profile on this plane
                positioned_profile = plane * profile_sketch
                
                # Show summary of banking distribution and verify correlation
                if i == 0:
                    banking_count = 0
                    max_banking = 0.0
                    high_banking_sections = []
                    for check_i in range(len(path_positions)):
                        check_index = check_i * 5
                        if check_index < len(physics_sim.physics_points):
                            check_angle = physics_sim.physics_points[check_index].bank_angle
                            clamped_angle = max(-max_bank_radians, min(max_bank_radians, check_angle))
                            if abs(clamped_angle) > 1e-6:
                                banking_count += 1
                                max_banking = max(max_banking, abs(clamped_angle))
                            # Track sections with significant banking (>10°)
                            if math.degrees(abs(clamped_angle)) > 10.0:
                                high_banking_sections.append((check_i, check_index, math.degrees(clamped_angle)))
                    
                    print(f"   🏦 Banking summary: {banking_count}/{len(path_positions)} sections banked, max {math.degrees(max_banking):.1f}°")
                    if high_banking_sections:
                        print(f"   🏦 High banking sections (>10°):")
                        for section_i, path_i, angle in high_banking_sections:
                            print(f"       Section {section_i} (path point {path_i}): {angle:.1f}°")
                
                profile_sections.append(positioned_profile)
            
            print(f"   Lofting between {len(profile_sections)} profile sections...")
            
            # Loft between all profile sections to create continuous track
            track_solid = loft(profile_sections)
            
            print(f"   ✅ Continuous loft successful - smooth track geometry")
            return track_solid
            
        except Exception as e:
            print(f"   ⚠️  Spline sweep failed: {e}")
            print(f"   🔄 Falling back to linear extrusion...")
            
            # Fall back to linear extrusion
            try:
                # Calculate the overall direction and length of the path
                start_pos = np.array(path.points[0].position)
                end_pos = np.array(path.points[-1].position)
                
                path_vector = end_pos - start_pos
                path_length = np.linalg.norm(path_vector)
                
                print(f"   Linear extrusion: {path_length:.1f}mm")
                
                # Simple linear extrusion along Z-axis
                track_solid = extrude(profile_sketch, amount=path_length)
                
                print(f"   ✅ Linear extrusion successful")
                return track_solid
                
            except Exception as e2:
                print(f"   ⚠️  Linear extrusion also failed: {e2}")
                # Fall back to creating a simplified box
                return self._create_fallback_geometry(path)
    
    def _add_track_features(
        self, 
        path: TrackPath, 
        physics_sim: Optional[PhysicsSimulation]
    ) -> List[TrackFeature]:
        """Add track features like funnels and catchers."""
        features = []
        
        # Entry funnel at start
        start_point = path.points[0]
        features.append(TrackFeature(
            feature_type=FeatureType.ENTRY_FUNNEL,
            position=start_point.position,
            orientation=(0.0, 0.0, 0.0),
            parameters={"diameter": self.profile.marble_diameter * 3}
        ))
        
        # Exit funnel at end
        end_point = path.points[-1]
        features.append(TrackFeature(
            feature_type=FeatureType.EXIT_FUNNEL,
            position=end_point.position,
            orientation=(0.0, 0.0, 0.0),
            parameters={"diameter": self.profile.marble_diameter * 2}
        ))
        
        return features
    
    def _extract_attachment_points(self, path: TrackPath) -> List[Tuple[float, float, float]]:
        """Extract points where supports should attach."""
        attachment_points = []
        
        # Add attachment points at regular intervals along the track
        attachment_interval = 100.0  # mm
        current_distance = 0.0
        
        for i, point in enumerate(path.points[1:], 1):
            prev_point = path.points[i-1]
            segment_length = np.linalg.norm(np.array(point.position) - np.array(prev_point.position))
            current_distance += segment_length
            
            if current_distance >= attachment_interval:
                # Place attachment point below the track
                attachment_point = (
                    point.position[0],
                    point.position[1], 
                    point.position[2] - 20.0  # 20mm below track center
                )
                attachment_points.append(attachment_point)
                current_distance = 0.0
        
        return attachment_points
    
    def _calculate_geometry_properties(self, geometry: TrackGeometry) -> TrackGeometry:
        """Calculate volume, surface area, etc."""
        if geometry.main_geometry is None:
            return geometry  # Already populated for mockup
        
        try:
            # Use Build123d properties
            geometry.volume = geometry.main_geometry.volume
            geometry.surface_area = geometry.main_geometry.area
            geometry.center_of_mass = tuple(geometry.main_geometry.center())
            geometry.bounding_box = (
                tuple(geometry.main_geometry.bounding_box().min),
                tuple(geometry.main_geometry.bounding_box().max)
            )
        except Exception as e:
            print(f"   ⚠️  Could not calculate geometry properties: {e}")
            # Use estimates
            geometry.volume = 1000.0  # Default estimate
            geometry.surface_area = 2000.0
            geometry.center_of_mass = (0.0, 0.0, 0.0)
        
        return geometry
    
    def _create_fallback_geometry(self, path: TrackPath) -> Any:
        """Create a simple fallback geometry when sweeping fails.""" 
        print(f"   🔄 Creating fallback geometry...")
        
        # Create a simple box representing the track
        # Use path bounding box
        positions = np.array([p.position for p in path.points])
        min_pos = np.min(positions, axis=0) / 1000  # Convert to meters
        max_pos = np.max(positions, axis=0) / 1000
        
        dimensions = max_pos - min_pos
        center = (max_pos + min_pos) / 2
        
        # Create a box with track-like proportions
        box_width = max(dimensions[0], self.profile.channel_width/1000)
        box_depth = max(dimensions[1], self.profile.channel_width/1000)  
        box_height = self.profile.wall_height / 1000
        
        fallback_box = Box(box_width, box_depth, box_height)
        fallback_box = Pos(center[0], center[1], center[2]) * fallback_box
        
        return fallback_box


def create_track_geometry(
    path: TrackPath,
    physics_sim: Optional[PhysicsSimulation] = None,
    profile: Optional[TrackProfile] = None
) -> TrackGeometry:
    """
    Convenient function to create track geometry.
    
    Args:
        path: Track path from Stage 1
        physics_sim: Physics simulation from Stage 2 
        profile: Track cross-section profile
        
    Returns:
        Complete 3D track geometry
    """
    if profile is None:
        profile = TrackProfile()
    
    generator = TrackGenerator(profile)
    return generator.generate_track(path, physics_sim)


def analyze_track_geometry(geometry: TrackGeometry) -> Dict[str, Any]:
    """
    Analyze track geometry properties.
    
    Args:
        geometry: Track geometry to analyze
        
    Returns:
        Analysis report with properties and metrics
    """
    analysis = {
        "geometry": {
            "volume_cm3": geometry.volume / 1000 if geometry.volume else 0,
            "surface_area_cm2": geometry.surface_area / 100 if geometry.surface_area else 0,
            "center_of_mass": geometry.center_of_mass,
            "has_geometry": geometry.main_geometry is not None
        },
        "features": {
            "count": len(geometry.features),
            "types": list(set(f.feature_type.value for f in geometry.features))
        },
        "support": {
            "attachment_points": len(geometry.attachment_points),
            "coverage": "uniform"  # Could be more sophisticated
        },
        "bounding_box": {
            "min": geometry.bounding_box[0] if geometry.bounding_box else None,
            "max": geometry.bounding_box[1] if geometry.bounding_box else None,
            "dimensions": None
        }
    }
    
    if geometry.bounding_box:
        min_pt, max_pt = geometry.bounding_box
        dimensions = tuple(max_pt[i] - min_pt[i] for i in range(3))
        analysis["bounding_box"]["dimensions"] = dimensions
    
    return analysis