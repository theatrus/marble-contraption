"""
Marble Contraption Generator

A Python system for generating 3D-printable marble contraptions with parametric tracks
and organic support structures.
"""

__version__ = "0.1.0"

# Import main components
from .core import (
    ProjectConfig,
    ProjectManager,
)

from .path import (
    # Stage 1: Path Definition
    PathPoint,
    TrackPath,
    create_track_path,
    analyze_path_properties,
    
    # Stage 2: Physics Simulation  
    PhysicsSimulation,
    PhysicsSimulator,
    analyze_physics_simulation,
    
    # Stage 3: Collision Detection
    CollisionReport,
    CollisionDetector,
    analyze_collision_report,
    
    # Curve Generation
    CurveType,
    CurveGeneratorConfig,
    create_configurable_track,
    create_preset_configurations,
)

from .track import (
    # Stage 4: Track Generation
    TrackProfile,
    TrackGeometry,
    TrackGenerator,
    create_track_geometry,
    analyze_track_geometry,
)

def main() -> None:
    """Main entry point for the marble contraption generator."""
    print("Marble Contraption Generator v0.1.0")
    print("Usage: marble-contraption --help")
