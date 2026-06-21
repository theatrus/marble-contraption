"""Track generation modules for creating 3D track geometry."""

from .generation import (
    TrackStyle,
    TrackProfile,
    TrackGeometry,
    TrackGenerator,
    FeatureType,
    create_track_geometry,
    analyze_track_geometry,
)

# Modular kit-of-parts architecture (the interface-contract redux).
from .interface import (
    Grade,
    Heading,
    Port,
    Segment,
    Track,
    place,
    placement_transform,
    solids_overlap,
)
from .primitives import (
    ChannelProfile,
    make_curve,
    make_helix_curve,
    make_ramp,
    make_straight,
)
from .supports import generate_supports, generate_tree_supports
from .spacefill import (
    GosperConfig,
    RandomWalkConfig,
    SpaceFillingConfig,
    generate_gosper,
    generate_hilbert,
    generate_moore,
    generate_random,
    generate_fluid,
    generate_stacked,
    generate_stacked_dense,
    generate_stacked_random,
    generate_stacked_varied,
    track_stats,
)

__all__ = [
    # Legacy continuous-sweep API (Stage 4).
    "TrackStyle",
    "TrackProfile",
    "TrackGeometry",
    "TrackGenerator",
    "FeatureType",
    "create_track_geometry",
    "analyze_track_geometry",
    # Modular interface contract.
    "Grade",
    "Heading",
    "Port",
    "Segment",
    "Track",
    "place",
    "placement_transform",
    "solids_overlap",
    # Kit-of-parts primitives.
    "ChannelProfile",
    "make_curve",
    "make_helix_curve",
    "make_ramp",
    "make_straight",
    # Space-filling generators.
    "SpaceFillingConfig",
    "generate_hilbert",
    "generate_moore",
    "generate_stacked",
    "generate_stacked_varied",
    "generate_stacked_dense",
    "generate_fluid",
    "generate_stacked_random",
    "GosperConfig",
    "generate_gosper",
    "RandomWalkConfig",
    "generate_random",
    "track_stats",
    "generate_supports",
    "generate_tree_supports",
]