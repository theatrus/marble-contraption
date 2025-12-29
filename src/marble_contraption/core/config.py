"""Configuration management for marble contraption generator."""

from dataclasses import dataclass
from typing import Optional
import numpy as np


@dataclass
class MarbleConfig:
    """Configuration for marble properties."""
    diameter: float = 16.0  # mm
    mass: float = 5.0  # grams
    

@dataclass 
class TrackConfig:
    """Configuration for track generation."""
    channel_clearance: float = 1.0  # mm clearance around marble
    wall_thickness: float = 2.0  # mm
    max_bank_angle: float = 50.0  # degrees
    friction_coefficient: float = 0.4


@dataclass
class PhysicsConfig:
    """Configuration for physics simulation."""
    efficiency: float = 0.85  # Energy retention factor (friction + rolling)
    gravity: float = 9.81  # m/s² (will be converted to mm/s² internally)
    max_lateral_g: float = 2.0  # Maximum lateral g-force


@dataclass
class SupportConfig:
    """Configuration for support structure generation."""
    floor_z: float = 0.0  # Base height
    attractor_density: int = 50  # Attractors per attachment point
    cone_angle: float = 30.0  # degrees for attractor distribution
    kill_distance: float = 3.0  # mm
    influence_radius: float = 30.0  # mm
    step_size: float = 3.0  # mm
    min_radius: float = 1.0  # mm
    max_radius: float = 5.0  # mm


@dataclass
class BlendingConfig:
    """Configuration for SDF blending."""
    blend_radius: float = 5.0  # mm
    resolution: float = 0.5  # mm per voxel


@dataclass
class PrintConfig:
    """Configuration for 3D printing segmentation."""
    cube_size: float = 200.0  # mm - typical print bed size
    overlap: float = 0.0  # mm overlap between segments
    registration_type: str = "pins"  # 'pins', 'dovetail', or 'none'


@dataclass
class ProjectConfig:
    """Complete configuration for marble contraption project."""
    marble: MarbleConfig
    track: TrackConfig
    physics: PhysicsConfig
    supports: SupportConfig
    blending: BlendingConfig
    printing: PrintConfig
    output_dir: str = "./output"
    
    @classmethod
    def default(cls) -> "ProjectConfig":
        """Create default configuration."""
        return cls(
            marble=MarbleConfig(),
            track=TrackConfig(),
            physics=PhysicsConfig(),
            supports=SupportConfig(),
            blending=BlendingConfig(),
            printing=PrintConfig(),
        )