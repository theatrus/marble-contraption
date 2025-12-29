"""Configuration management for marble contraption generator."""

from dataclasses import dataclass
from typing import Optional, Union
import numpy as np
import hashlib
import time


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
class ReproducibilityConfig:
    """Configuration for reproducible random generation."""
    master_seed: Optional[int] = None  # Master seed for all random operations
    path_seed: Optional[int] = None    # Specific seed for path generation
    support_seed: Optional[int] = None # Specific seed for support generation  
    physics_seed: Optional[int] = None # Specific seed for physics simulations
    
    def __post_init__(self):
        """Auto-generate seeds from master seed if not specified."""
        if self.master_seed is not None and any([
            self.path_seed is None,
            self.support_seed is None, 
            self.physics_seed is None
        ]):
            # Generate deterministic seeds from master seed
            np.random.seed(self.master_seed)
            
            if self.path_seed is None:
                self.path_seed = np.random.randint(0, 2**31)
            if self.support_seed is None:
                self.support_seed = np.random.randint(0, 2**31)
            if self.physics_seed is None:
                self.physics_seed = np.random.randint(0, 2**31)
    
    def get_path_seed(self) -> int:
        """Get seed for path generation, creating one if needed."""
        if self.path_seed is None:
            self.path_seed = int(time.time() * 1000) % (2**31)
        return self.path_seed
    
    def get_support_seed(self) -> int:
        """Get seed for support generation, creating one if needed."""
        if self.support_seed is None:
            self.support_seed = int(time.time() * 1000 + 1) % (2**31)
        return self.support_seed
    
    def get_physics_seed(self) -> int:
        """Get seed for physics simulations, creating one if needed.""" 
        if self.physics_seed is None:
            self.physics_seed = int(time.time() * 1000 + 2) % (2**31)
        return self.physics_seed


@dataclass
class ProjectConfig:
    """Complete configuration for marble contraption project."""
    marble: MarbleConfig
    track: TrackConfig
    physics: PhysicsConfig
    supports: SupportConfig
    blending: BlendingConfig
    printing: PrintConfig
    reproducibility: ReproducibilityConfig
    output_dir: str = "./output"
    project_name: str = "marble_contraption"
    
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
            reproducibility=ReproducibilityConfig(),
        )
    
    @classmethod
    def with_seed(cls, master_seed: int, project_name: str = "marble_contraption") -> "ProjectConfig":
        """Create configuration with specific master seed for reproducibility."""
        return cls(
            marble=MarbleConfig(),
            track=TrackConfig(),
            physics=PhysicsConfig(),
            supports=SupportConfig(),
            blending=BlendingConfig(),
            printing=PrintConfig(),
            reproducibility=ReproducibilityConfig(master_seed=master_seed),
            project_name=project_name
        )
    
    def get_project_hash(self) -> str:
        """Generate a hash of the project configuration for identification."""
        # Create a string representation of all config values
        config_str = (
            f"marble:{self.marble.diameter},{self.marble.mass}|"
            f"track:{self.track.channel_clearance},{self.track.wall_thickness},{self.track.max_bank_angle}|"
            f"physics:{self.physics.efficiency},{self.physics.gravity},{self.physics.max_lateral_g}|"
            f"supports:{self.supports.attractor_density},{self.supports.kill_distance},{self.supports.influence_radius}|"
            f"seeds:{self.reproducibility.master_seed},{self.reproducibility.path_seed},{self.reproducibility.support_seed}"
        )
        
        return hashlib.md5(config_str.encode()).hexdigest()[:12]
    
    def to_dict(self) -> dict:
        """Convert configuration to dictionary for serialization."""
        return {
            'marble': {
                'diameter': self.marble.diameter,
                'mass': self.marble.mass
            },
            'track': {
                'channel_clearance': self.track.channel_clearance,
                'wall_thickness': self.track.wall_thickness,
                'max_bank_angle': self.track.max_bank_angle,
                'friction_coefficient': self.track.friction_coefficient
            },
            'physics': {
                'efficiency': self.physics.efficiency,
                'gravity': self.physics.gravity,
                'max_lateral_g': self.physics.max_lateral_g
            },
            'supports': {
                'floor_z': self.supports.floor_z,
                'attractor_density': self.supports.attractor_density,
                'cone_angle': self.supports.cone_angle,
                'kill_distance': self.supports.kill_distance,
                'influence_radius': self.supports.influence_radius,
                'step_size': self.supports.step_size,
                'min_radius': self.supports.min_radius,
                'max_radius': self.supports.max_radius
            },
            'blending': {
                'blend_radius': self.blending.blend_radius,
                'resolution': self.blending.resolution
            },
            'printing': {
                'cube_size': self.printing.cube_size,
                'overlap': self.printing.overlap,
                'registration_type': self.printing.registration_type
            },
            'reproducibility': {
                'master_seed': self.reproducibility.master_seed,
                'path_seed': self.reproducibility.path_seed,
                'support_seed': self.reproducibility.support_seed,
                'physics_seed': self.reproducibility.physics_seed
            },
            'project_name': self.project_name,
            'output_dir': self.output_dir
        }
    
    @classmethod
    def from_dict(cls, config_dict: dict) -> "ProjectConfig":
        """Create configuration from dictionary."""
        return cls(
            marble=MarbleConfig(**config_dict['marble']),
            track=TrackConfig(**config_dict['track']),
            physics=PhysicsConfig(**config_dict['physics']),
            supports=SupportConfig(**config_dict['supports']),
            blending=BlendingConfig(**config_dict['blending']),
            printing=PrintConfig(**config_dict['printing']),
            reproducibility=ReproducibilityConfig(**config_dict['reproducibility']),
            project_name=config_dict.get('project_name', 'marble_contraption'),
            output_dir=config_dict.get('output_dir', './output')
        )