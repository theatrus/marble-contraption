"""Core utilities and configuration for marble contraption generator."""

from .config import (
    MarbleConfig,
    TrackConfig, 
    PhysicsConfig,
    SupportConfig,
    BlendingConfig,
    PrintConfig,
    ProjectConfig,
)

from .physics import (
    banking_angle,
    velocity_from_height,
    minimum_curve_radius,
    loop_critical_velocity,
    loop_entry_velocity,
    projectile_motion,
    centripetal_acceleration,
    lateral_g_force,
)

__all__ = [
    "MarbleConfig",
    "TrackConfig",
    "PhysicsConfig", 
    "SupportConfig",
    "BlendingConfig",
    "PrintConfig",
    "ProjectConfig",
    "banking_angle",
    "velocity_from_height", 
    "minimum_curve_radius",
    "loop_critical_velocity",
    "loop_entry_velocity",
    "projectile_motion",
    "centripetal_acceleration",
    "lateral_g_force",
]