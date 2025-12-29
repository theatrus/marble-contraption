"""Path generation and analysis modules for track definition."""

from .definition import (
    PathPoint,
    TrackPath,
    PathDefinitionError,
    create_track_path,
    analyze_path_properties,
    smooth_path_curvature,
)

from .physics_sim import (
    PhysicsPoint,
    ValidationIssue,
    ValidationStatus,
    PhysicsSimulation,
    PhysicsSimulator,
    analyze_physics_simulation,
)

from .collision import (
    IntersectionType,
    Intersection,
    CollisionReport,
    CollisionDetector,
    SwitchbackFeature,
    analyze_collision_report,
    create_collision_test_track,
)

from .curve_generator import (
    CurveType,
    TransitionType,
    CurveSection,
    CurveGeneratorConfig,
    CurveGenerator,
    create_configurable_track,
    create_preset_configurations,
)

__all__ = [
    "PathPoint",
    "TrackPath", 
    "PathDefinitionError",
    "create_track_path",
    "analyze_path_properties",
    "smooth_path_curvature",
    "PhysicsPoint",
    "ValidationIssue", 
    "ValidationStatus",
    "PhysicsSimulation",
    "PhysicsSimulator",
    "analyze_physics_simulation",
    "IntersectionType",
    "Intersection",
    "CollisionReport",
    "CollisionDetector",
    "SwitchbackFeature",
    "analyze_collision_report",
    "create_collision_test_track",
    "CurveType",
    "TransitionType",
    "CurveSection",
    "CurveGeneratorConfig",
    "CurveGenerator", 
    "create_configurable_track",
    "create_preset_configurations",
]