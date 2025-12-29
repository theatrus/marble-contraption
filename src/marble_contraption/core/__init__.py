"""Core utilities and configuration for marble contraption generator."""

from .config import (
    MarbleConfig,
    TrackConfig, 
    PhysicsConfig,
    SupportConfig,
    BlendingConfig,
    PrintConfig,
    ReproducibilityConfig,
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

from .project import (
    ProjectManager,
    create_reproducible_project,
    list_projects,
    create_example_projects,
)

__all__ = [
    "MarbleConfig",
    "TrackConfig",
    "PhysicsConfig", 
    "SupportConfig",
    "BlendingConfig",
    "PrintConfig",
    "ReproducibilityConfig",
    "ProjectConfig",
    "banking_angle",
    "velocity_from_height", 
    "minimum_curve_radius",
    "loop_critical_velocity",
    "loop_entry_velocity",
    "projectile_motion",
    "centripetal_acceleration",
    "lateral_g_force",
    "ProjectManager",
    "create_reproducible_project",
    "list_projects",
    "create_example_projects",
]