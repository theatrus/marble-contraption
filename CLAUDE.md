# Marble Contraption Generator

A Python system for generating 3D-printable marble contraptions with parametric tracks and organic support structures.

## Project Overview

This project implements a 9-stage pipeline to create complex marble tracks that are:
- Physics-validated (proper banking, minimum radii, velocity profiles)
- Organically supported (space colonization algorithm for tree-like structures)
- 3D printable (segmented into cubes with registration features)
- Smoothly blended (SDF-based organic transitions)

## Architecture Stages

1. **Path Definition** - Create smooth spline paths from control points
2. **Physics Simulation** - Validate velocity, banking angles, minimum radii  
3. **Collision Detection** - Check for self-intersections and switchbacks
4. **Track Generation** - Sweep banked profiles along splines (Build123d)
5. **Support Volume Definition** - Define attractor points in cones below tracks
6. **Space Colonization** - Grow organic branch structures toward attractors
7. **Skeleton to Mesh** - Convert tree skeleton to tapered cylinders
8. **SDF Blending** - Create smooth organic connections (libfive)
9. **Cube Segmentation** - Split into printable segments with registration features

## Technology Stack

- **uv** - Python environment and dependency management
- **Build123d** - Parametric CAD operations and BREP modeling
- **trimesh** - Mesh processing and boolean operations
- **numpy/scipy** - Mathematical operations and physics simulation
- **space_col** - Space colonization algorithm for organic supports
- **libfive** - SDF operations for smooth blending (mature, stable)

## Current Progress

### ✅ Completed
- [x] Project initialization with uv
- [x] Basic project structure and dependencies
- [x] CLAUDE.md documentation
- [x] **Stage 1: Path Definition** - Smooth B-spline paths with curvature analysis
- [x] **Stage 2: Physics Simulation** - Velocity profiles, banking angles, validation  
- [x] **Stage 3: Collision Detection** - Self-intersection detection and classification
- [x] **Stage 4: Track Generation** - Continuous loft-based 3D geometry with thin U-shaped profiles
- [x] **Reproducibility System** - Seed management, project serialization
- [x] **Demo Examples** - Square demo (L-shaped) and Serpentine demo (S-curves)

### 🔄 In Progress
- [ ] Stage 5: Support Volume Definition

### 📋 Planned
- [ ] Stage 5: Support Volume Definition module
- [ ] Stage 6: Space Colonization module
- [ ] Stage 7: Skeleton to Mesh module
- [ ] Stage 8: SDF Blending module (libfive)
- [ ] Stage 9: Cube Segmentation module
- [ ] Main pipeline integration
- [ ] CLI interface with project management
- [ ] Example track configurations
- [ ] Comprehensive testing suite

## Reproducibility Features

The system now includes comprehensive reproducibility management:

### Seed Management
- **Master Seed**: Single seed that deterministically generates all sub-seeds
- **Stage-Specific Seeds**: Separate seeds for path, physics, and support generation
- **Automatic Generation**: Sub-seeds auto-generated from master seed if not specified

### Project Management
```bash
# Create reproducible project
uv run python -c "
from marble_contraption.core import create_reproducible_project
project = create_reproducible_project('my_track', master_seed=12345)
"

# Projects automatically saved with unique hash identifiers
# Example: my_track_a1b2c3d4e5f6.json
```

### Key Features
- **Identical Results**: Same seed always produces identical output
- **Project Hashing**: Unique hash based on all configuration parameters  
- **Data Provenance**: All outputs include metadata linking back to source project
- **Serialization**: Complete project state saved as JSON for sharing/version control

## Development Commands

```bash
# Install dependencies
uv sync

# Run the application
uv run marble-contraption

# Run tests
uv run pytest

# Development mode
uv run --dev marble-contraption
```

## Module Structure

```
src/marble_contraption/
├── __init__.py              # Main entry point
├── core/
│   ├── __init__.py
│   ├── physics.py           # Marble physics equations
│   └── config.py            # Configuration management
├── path/
│   ├── __init__.py
│   ├── definition.py        # Stage 1: Path Definition
│   ├── physics_sim.py       # Stage 2: Physics Simulation
│   └── collision.py         # Stage 3: Collision Detection
├── geometry/
│   ├── __init__.py
│   ├── track.py            # Stage 4: Track Generation
│   ├── supports.py         # Stage 5-7: Support generation
│   └── blending.py         # Stage 8: SDF Blending
├── printing/
│   ├── __init__.py
│   └── segmentation.py     # Stage 9: Cube Segmentation
└── utils/
    ├── __init__.py
    ├── mesh.py             # Mesh utilities
    └── export.py           # Export utilities
```

## Notes for Claude

- ALWAYS use `uv run` for all Python executions
- Always run tests and linting before committing changes
- Follow the modular architecture outlined in the design document
- Prioritize physics validation early in the pipeline
- Focus on making each stage independently testable

## Stage 4: Track Generation - Implementation Details

### Key Achievements
- **Continuous Track Generation**: Replaced segmented boolean operations with smooth loft between oriented profile sections
- **Thin U-shaped Profiles**: Implemented elegant 2mm thick U-channels (21mm wide) optimized for 16mm marbles
- **Robust Path Following**: Profiles maintain proper perpendicular orientation along complex curved paths
- **Export Capabilities**: STL and STEP export for 3D printing and CAD editing

### Technical Approach
- **Loft Method**: Creates mathematically continuous surfaces between regularly spaced profile sections
- **Profile Positioning**: Proper coordinate system management ensures U-channel always opens upward
- **Path Sampling**: Every 10th path point used for profile positioning to balance quality vs complexity
- **Error Handling**: Fixed numpy array comparison issues with individual coordinate checks

### Validated Demos
- **Square Demo**: L-shaped track (233mm, one 90° turn) → 13.9cm³ volume
- **Serpentine Demo**: S-curves track (603mm, 3 curves) → 35.8cm³ volume

## Next Steps: Stage 5 - Support Volume Definition

The track generation is complete and working well. Next priority is implementing support structure generation:

1. **Support Volume Definition**: Define attachment points and support regions below tracks
2. **Space Colonization Algorithm**: Implement organic tree-like support growth
3. **Integration**: Connect support generation with existing track geometry

## Development Memories

- ALWAYS run python with uv
- ALWAYS use `uv run` for all Python code execution
- Track generation uses loft approach for continuous geometry (avoid boolean unions)
- Profile orientation: ensure U-channel opening always faces upward (Z+)

## Visual inspection of geometry

To eyeball any track geometry, use the shared inspection helper instead of
re-writing trimesh/matplotlib boilerplate each time:

```python
from marble_contraption.utils.inspect import render, stats

render(track_or_segment_or_solid, "/tmp/look.png", views=("top", "iso"))
print(stats(segment))   # watertight / euler / volume / size, per piece
```

`render`/`stats`/`as_meshes` accept a build123d solid, a Segment, a Track, an STL
path, a trimesh mesh, or a list of any of those (lists colour each item
distinctly so joints/overlaps are visible). Views: top, bottom, iso, front, side,
back, or explicit `(elev, azim)` tuples. See `src/marble_contraption/utils/inspect.py`.

## Current modular architecture (redux)

The track system has moved to a modular kit-of-parts model; see
`docs/ARCHITECTURE_REDUX.md`. Key modules under `src/marble_contraption/track/`:
`interface.py` (Port/Heading/Grade/Segment/Track + collision pass), `primitives.py`
(straight/curve + graded ramp/helix), `spacefill.py` (Hilbert generator). The
legacy continuous-loft path lives in `generation.py`.