# Marble Contraption Examples

This directory contains organized examples demonstrating the marble contraption generation system.

## Directory Structure

```
examples/
├── README.md                 # This file
├── tracks/                   # Complete track examples
│   ├── simple_linear.py      # Basic straight track
│   ├── serpentine_demo.py    # Curved track with physics
│   └── outputs/              # Generated 3D files
├── profiles/                 # Track profile examples
│   ├── marble_profiles.py    # Profiles for different marble sizes
│   └── outputs/              # Profile documentation
├── serpentine_showcase/      # Legacy example project
└── serpentine_improved/      # Legacy example project
```

## Quick Start

### 1. Simple Linear Track
```bash
cd examples/tracks
uv run python simple_linear.py
```
Creates a basic straight track perfect for testing.

### 2. Serpentine Demo Track  
```bash
cd examples/tracks
uv run python serpentine_demo.py
```
Creates a curved track showing the complete pipeline.

### 3. Track Profiles
```bash
cd examples/profiles
uv run python marble_profiles.py
```
Generates documentation for track profiles optimized for different marble sizes.

## Generated Files

Each example creates:
- **STL files** - For 3D printing
- **STEP files** - For CAD editing
- **Documentation** - Technical specifications and usage notes

## Track Profiles

The system supports spherical channel profiles optimized for round marbles:

| Marble Size | Diameter | Channel | Optimal For |
|-------------|----------|---------|-------------|
| Small       | 12mm     | 18×7mm  | Craft projects |
| Standard    | 16mm     | 22×10mm | General use |
| Large       | 20mm     | 26×12mm | Display pieces |
| Jumbo       | 25mm     | 31×15mm | Showpieces |

## Pipeline Stages Demonstrated

1. **Stage 1**: Path Definition - Configurable curve generation
2. **Stage 2**: Physics Simulation - Energy conservation, G-force validation  
3. **Stage 3**: Collision Detection - Self-intersection checking
4. **Stage 4**: Track Generation - 3D geometry with spherical profiles
5. **Stage 5**: Support Generation - *(Coming next)*

## Legacy Examples

### 1. Serpentine Showcase (`serpentine_showcase/`)
**A complex demonstration track with challenging physics**

- **Features**: Sharp serpentine curves, banking transitions, speed sections
- **Length**: 1,302mm track, 300mm height drop
- **Status**: ❌ Invalid (60 physics errors) - demonstrates validation system
- **Purpose**: Shows physics validation catching real problems
- **Seed**: 2024

**Key Insights:**
- Max velocity: 1.92 m/s (6.9 km/h)
- Max G-force: 2.52g (exceeds 2.5g limit)
- Some curves too tight for safe marble transit
- Comprehensive visualization shows problem areas

### 2. Serpentine Improved (`serpentine_improved/`)
**The same track design with physics-compliant curves**

- **Features**: Wider radius curves, gentler transitions, same general layout
- **Length**: 1,375mm track, 300mm height drop  
- **Status**: ✅ Valid (0 errors, 0 warnings)
- **Purpose**: Production-ready example for development
- **Seed**: 2024

**Key Insights:**
- Max velocity: 1.89 m/s (6.8 km/h)
- Max G-force: 1.41g (well under 2.5g limit)
- Min curve radius: 166mm (safe margin)
- Ready for implementing remaining pipeline stages

## Using the Examples

### Quick Start
```bash
# View available projects
uv run python -c "
from marble_contraption.core import list_projects
projects = list_projects('./examples')
for p in projects:
    print(f'{p[\"name\"]}: {p[\"hash\"]} (seed: {p[\"master_seed\"]})')
"

# Load and examine a project
uv run python -c "
from marble_contraption.core import ProjectManager
project = ProjectManager.load_project('./examples/serpentine_improved/serpentine_improved_137f4aea2b34.json')
summary = project.create_project_summary()
print(f'Project: {summary[\"project_name\"]}')
print(f'Valid: {summary[\"marble\"][\"diameter_mm\"]}mm marble')
print(f'Reproducible: {summary[\"reproducibility\"][\"is_reproducible\"]}')
"
```

### Recreating Examples
```bash
# Recreate the showcase example
uv run python create_example_project.py

# Recreate the improved version
uv run python create_improved_example.py
```

## File Structure

Each example project contains:
- `*.json` - Complete project configuration (reproducible)
- `path_data.json` - Track geometry and analysis
- `physics_data.json` - Physics simulation results
- `*.png` - Comprehensive visualizations
- `PROJECT_SUMMARY.md` - Human-readable summary

## Development Use

### For Testing New Features
Use **serpentine_improved** as it passes all physics validation and provides a solid foundation for:
1. Collision detection (Stage 3)
2. CAD geometry generation (Stage 4)
3. Support structure creation (Stages 5-7)
4. SDF blending and segmentation (Stages 8-9)

### For Validation Testing
Use **serpentine_showcase** to test:
- Physics validation edge cases
- Error reporting systems
- Curve tightness detection
- G-force limit enforcement

## Creating Your Own Examples

```python
from marble_contraption.core import create_reproducible_project
from marble_contraption.path import create_track_path, PhysicsSimulator

# Create a new project
project = create_reproducible_project("my_track", master_seed=12345)

# Design control points
points = [(0,0,100), (100,50,50), (200,0,0)]

# Generate and validate
path = create_track_path(points, random_seed=project.config.reproducibility.get_path_seed())
simulator = PhysicsSimulator(project.config.marble, project.config.track, project.config.physics) 
simulation = simulator.simulate(path)

print(f"Valid: {simulation.is_valid}")
```

---

These examples demonstrate the complete path definition and physics simulation pipeline, providing a solid foundation for implementing the remaining stages of marble contraption generation.