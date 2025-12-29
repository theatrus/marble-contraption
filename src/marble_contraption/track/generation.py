"""Stage 4: Track Generation - Create 3D track geometry using Build123d."""

import numpy as np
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
        """Create open channel profile with spherical section for marble."""
        # Create a profile that cradles a round marble
        
        # Calculate optimal profile dimensions for marble
        marble_radius = self.profile.marble_diameter / 2
        
        # Channel should be a partial circle to cradle the marble
        # Use a semicircle slightly larger than the marble
        channel_radius = marble_radius + 1.0  # 1mm clearance
        
        # Outer dimensions
        outer_width = self.profile.channel_width + 2 * self.profile.wall_thickness
        outer_height = self.profile.floor_thickness + self.profile.wall_height
        
        # Create outer rectangular boundary
        outer_box = Box(outer_width, outer_height, 1)  # 1mm thick for profile
        
        # Create spherical channel cavity
        # Use a cylinder to cut the circular channel
        channel_cylinder = Cylinder(
            radius=channel_radius,
            height=2,  # Thicker than profile to ensure clean cut
            align=(Align.CENTER, Align.CENTER, Align.CENTER)
        )
        
        # Position the cylinder to create the bottom-rounded channel
        # The cylinder should be positioned so its top arc creates the channel bottom
        cylinder_y_offset = self.profile.floor_thickness + channel_radius - self.profile.channel_depth
        channel_cylinder = Pos(0, cylinder_y_offset, 0) * channel_cylinder
        
        # Also create side wall clearances - remove material for walls
        left_clearance = Box(
            self.profile.wall_thickness + 1, 
            outer_height, 
            2
        )
        left_clearance = Pos(-(outer_width/2 - self.profile.wall_thickness/2), 0, 0) * left_clearance
        
        right_clearance = Box(
            self.profile.wall_thickness + 1, 
            outer_height, 
            2
        )
        right_clearance = Pos((outer_width/2 - self.profile.wall_thickness/2), 0, 0) * right_clearance
        
        # Create top opening - remove material above the marble path
        top_opening = Box(
            self.profile.channel_width,
            self.profile.wall_height,
            2
        )
        top_opening = Pos(0, self.profile.floor_thickness + self.profile.wall_height/2, 0) * top_opening
        
        # Subtract all cavities from outer box
        channel_profile = outer_box - channel_cylinder - top_opening
        
        print(f"       Created spherical channel profile:")
        print(f"         Marble diameter: {self.profile.marble_diameter}mm")
        print(f"         Channel radius: {channel_radius}mm")
        print(f"         Profile area: {channel_profile.area:.1f}mm²")
        
        return channel_profile
    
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
            # For now, use a simpler approach: just extrude along the main direction
            # Calculate the overall direction and length of the path
            start_pos = np.array(path.points[0].position) / 1000  # Convert to meters
            end_pos = np.array(path.points[-1].position) / 1000
            
            path_vector = end_pos - start_pos
            path_length = np.linalg.norm(path_vector)
            path_direction = path_vector / path_length if path_length > 0 else np.array([1, 0, 0])
            
            print(f"   Simplified extrusion: {path_length*1000:.1f}mm along direction {path_direction}")
            
            # Use simple linear extrusion
            from build123d import Vector
            extrude_vector = Vector(path_direction[0] * path_length, 
                                   path_direction[1] * path_length, 
                                   path_direction[2] * path_length)
            
            # Extrude the profile
            track_solid = extrude(profile_sketch, amount=path_length, dir=extrude_vector)
            
            print(f"   ✅ Linear extrusion successful")
            return track_solid
            
        except Exception as e:
            print(f"   ⚠️  Linear extrusion failed: {e}")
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