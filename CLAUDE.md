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
- [x] Basic project structure
- [x] CLAUDE.md documentation

### 🔄 In Progress
- [ ] Core dependencies setup
- [ ] Module structure design

### 📋 Planned
- [ ] Stage 1: Path Definition module
- [ ] Stage 2: Physics Simulation module
- [ ] Stage 3: Collision Detection module
- [ ] Stage 4: Track Generation module
- [ ] Stage 5: Support Volume Definition module
- [ ] Stage 6: Space Colonization module
- [ ] Stage 7: Skeleton to Mesh module
- [ ] Stage 8: SDF Blending module
- [ ] Stage 9: Cube Segmentation module
- [ ] Main pipeline integration
- [ ] CLI interface
- [ ] Example configurations
- [ ] Testing suite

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

- Always run tests and linting before committing changes
- Use `uv run` for all Python executions
- Follow the modular architecture outlined in the design document
- Prioritize physics validation early in the pipeline
- Focus on making each stage independently testable