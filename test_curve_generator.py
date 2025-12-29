"""Test script for configurable curve generation."""

import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

from marble_contraption.core import ProjectManager, ProjectConfig
from marble_contraption.path import (
    create_configurable_track,
    create_preset_configurations,
    CurveGeneratorConfig,
    CurveType,
    analyze_path_properties,
    PhysicsSimulator,
    analyze_physics_simulation,
    CollisionDetector
)

def test_basic_configurable_generation():
    """Test basic configurable curve generation."""
    print("=== Testing Basic Configurable Generation ===")
    
    # Create a custom configuration
    config = CurveGeneratorConfig(
        total_length=1800.0,
        height_drop=300.0,
        num_major_curves=6,
        num_minor_curves=10,
        curve_density=0.4,
        min_radius=100.0,
        max_radius=200.0,
        randomness=0.3,
        curve_types=[CurveType.SERPENTINE, CurveType.SPIRAL, CurveType.WAVE]
    )
    
    # Generate track
    path, final_config = create_configurable_track(config, random_seed=12345)
    
    print(f"Configuration:")
    print(f"  Target length: {config.total_length:.0f}mm")
    print(f"  Actual length: {path.total_length:.0f}mm")
    print(f"  Curves: {config.num_major_curves} major + {config.num_minor_curves} minor")
    print(f"  Curve density: {config.curve_density:.1%}")
    print(f"  Radius range: {config.min_radius:.0f}-{config.max_radius:.0f}mm")
    
    # Analyze the generated path
    analysis = analyze_path_properties(path)
    print(f"\nGenerated Path Analysis:")
    print(f"  Control points: {len(path.control_points)}")
    print(f"  Sample points: {len(path.points)}")
    print(f"  Min radius: {analysis['minimum_radius']:.1f}mm")
    print(f"  Max radius: {analysis['maximum_radius']:.1f}mm")
    print(f"  Mean curvature: {analysis['curvature']['mean']:.6f}")
    
    # Count significant curves
    significant_curves = sum(1 for p in path.points if p.curvature > 0.003)
    print(f"  Significant curves: {significant_curves}/{len(path.points)} ({significant_curves/len(path.points)*100:.1f}%)")
    
    return path, config

def test_preset_configurations():
    """Test all preset configurations."""
    print("\n=== Testing Preset Configurations ===")
    
    presets = create_preset_configurations()
    results = {}
    
    for name, config in presets.items():
        print(f"\n--- {name.upper()} Preset ---")
        
        try:
            path, _ = create_configurable_track(config, random_seed=42)
            analysis = analyze_path_properties(path)
            
            # Count curves
            significant_curves = sum(1 for p in path.points if p.curvature > 0.003)
            curve_percentage = significant_curves / len(path.points) * 100
            
            results[name] = {
                'path': path,
                'config': config,
                'analysis': analysis,
                'curve_percentage': curve_percentage
            }
            
            print(f"  ✓ Generated: {path.total_length:.0f}mm track")
            print(f"  Control points: {len(path.control_points)}")
            print(f"  Min radius: {analysis['minimum_radius']:.1f}mm")
            print(f"  Curves: {curve_percentage:.1f}% of track")
            
        except Exception as e:
            print(f"  ❌ Failed: {e}")
            results[name] = None
    
    return results

def test_physics_validation():
    """Test physics validation of generated tracks."""
    print("\n=== Testing Physics Validation ===")
    
    # Create a challenging configuration
    config = CurveGeneratorConfig(
        total_length=2000.0,
        height_drop=400.0,
        num_major_curves=10,
        curve_density=0.6,
        min_radius=80.0,
        max_radius=180.0,
        randomness=0.5,
        curve_types=[CurveType.SERPENTINE, CurveType.CHICANE, CurveType.SPIRAL]
    )
    
    path, _ = create_configurable_track(config, random_seed=2024)
    
    # Create project for physics validation
    project_config = ProjectConfig.with_seed(2024, "curve_test")
    
    # Run physics simulation
    simulator = PhysicsSimulator(
        marble_config=project_config.marble,
        track_config=project_config.track,
        physics_config=project_config.physics
    )
    
    simulation = simulator.simulate(path)
    analysis = analyze_physics_simulation(simulation)
    
    print(f"Physics Validation:")
    print(f"  Track valid: {'✅' if analysis['is_valid'] else '❌'}")
    print(f"  Max velocity: {analysis['summary']['max_velocity']:.2f} m/s")
    print(f"  Max lateral G: {analysis['summary']['max_lateral_g']:.2f}g")
    print(f"  Min radius: {analysis['summary']['min_curve_radius']:.1f}mm")
    print(f"  Errors: {analysis['validation']['num_errors']}")
    print(f"  Warnings: {analysis['validation']['num_warnings']}")
    
    return simulation, analysis

def test_collision_detection():
    """Test collision detection on generated tracks."""
    print("\n=== Testing Collision Detection ===")
    
    # Create a potentially problematic configuration
    config = CurveGeneratorConfig(
        total_length=1500.0,
        height_drop=200.0,
        width_envelope=300.0,  # Narrow envelope
        depth_envelope=300.0,
        num_major_curves=8,
        curve_density=0.8,     # High curve density
        min_radius=60.0,       # Tight curves
        randomness=0.7         # High randomness
    )
    
    path, _ = create_configurable_track(config, random_seed=999)
    
    # Run collision detection
    detector = CollisionDetector(
        marble_diameter=16.0,
        track_radius=8.0,
        min_clearance=2.0
    )
    
    report = detector.detect_collisions(path)
    
    print(f"Collision Detection:")
    print(f"  Track valid: {'✅' if report.is_valid else '❌'}")
    print(f"  Total intersections: {len(report.intersections)}")
    print(f"  Collisions: {report.collision_count}")
    print(f"  Switchbacks: {report.switchback_count}")
    print(f"  Bridges: {report.bridge_count}")
    print(f"  Near misses: {report.near_miss_count}")
    print(f"  Min clearance: {report.min_clearance:.1f}mm")
    
    return report

def test_customization_examples():
    """Test specific customization examples."""
    print("\n=== Testing Customization Examples ===")
    
    examples = {
        "Gentle Family Track": {
            "num_major_curves": 4,
            "curve_density": 0.2,
            "min_radius": 150.0,
            "randomness": 0.1,
            "curve_types": [CurveType.SERPENTINE, CurveType.WAVE]
        },
        
        "Racing Challenge": {
            "num_major_curves": 12,
            "curve_density": 0.7,
            "min_radius": 70.0,
            "randomness": 0.4,
            "curve_types": [CurveType.CHICANE, CurveType.ZIGZAG, CurveType.SPIRAL]
        },
        
        "Artistic Sculpture": {
            "num_major_curves": 6,
            "curve_density": 0.9,
            "min_radius": 100.0,
            "randomness": 0.6,
            "curve_types": [CurveType.HELIX, CurveType.FIGURE_EIGHT, CurveType.SPIRAL]
        }
    }
    
    results = {}
    
    for name, params in examples.items():
        print(f"\n--- {name} ---")
        
        path, config = create_configurable_track(random_seed=123, **params)
        analysis = analyze_path_properties(path)
        
        # Count different curve characteristics
        high_curvature = sum(1 for p in path.points if p.curvature > 0.01)
        medium_curvature = sum(1 for p in path.points if 0.003 < p.curvature <= 0.01)
        
        results[name] = {
            'length': path.total_length,
            'control_points': len(path.control_points),
            'min_radius': analysis['minimum_radius'],
            'high_curvature_percent': high_curvature / len(path.points) * 100,
            'medium_curvature_percent': medium_curvature / len(path.points) * 100
        }
        
        print(f"  Length: {path.total_length:.0f}mm")
        print(f"  Control points: {len(path.control_points)}")
        print(f"  Min radius: {analysis['minimum_radius']:.1f}mm")
        print(f"  High curvature: {high_curvature/len(path.points)*100:.1f}%")
        print(f"  Medium curvature: {medium_curvature/len(path.points)*100:.1f}%")
    
    return results

def create_comparison_visualization(preset_results):
    """Create visualization comparing different track types."""
    print(f"\n=== Creating Comparison Visualization ===")
    
    try:
        fig, axes = plt.subplots(2, 3, figsize=(18, 12))
        axes = axes.flatten()
        
        preset_names = list(preset_results.keys())[:6]  # Take first 6 presets
        
        for i, name in enumerate(preset_names):
            result = preset_results[name]
            if result is None:
                continue
                
            ax = axes[i]
            path = result['path']
            positions = np.array([p.position for p in path.points])
            
            # Plot track path
            ax.plot(positions[:, 0], positions[:, 1], 'b-', linewidth=2, alpha=0.8)
            
            # Mark high curvature points
            high_curvature_indices = [
                j for j, p in enumerate(path.points) 
                if p.curvature > 0.008
            ]
            
            if high_curvature_indices:
                high_curve_positions = positions[high_curvature_indices]
                ax.scatter(high_curve_positions[:, 0], high_curve_positions[:, 1], 
                          color='red', s=20, alpha=0.6, label='High Curvature')
            
            # Mark control points
            control_positions = np.array(path.control_points)
            ax.scatter(control_positions[:, 0], control_positions[:, 1], 
                      color='green', s=50, alpha=0.8, marker='s', label='Control Points')
            
            ax.set_title(f'{name.title()}\n{path.total_length:.0f}mm, {len(path.control_points)} points')
            ax.set_xlabel('X (mm)')
            ax.set_ylabel('Y (mm)')
            ax.grid(True, alpha=0.3)
            ax.axis('equal')
            
            if i == 0:  # Only show legend on first plot
                ax.legend()
        
        plt.tight_layout()
        plt.savefig('curve_generation_comparison.png', dpi=150, bbox_inches='tight')
        print(f"✓ Comparison visualization saved as 'curve_generation_comparison.png'")
        
    except Exception as e:
        print(f"❌ Visualization failed: {e}")

if __name__ == "__main__":
    print("🎢 Testing Configurable Curve Generation System\n")
    
    # Test basic configuration
    basic_path, basic_config = test_basic_configurable_generation()
    
    # Test all presets
    preset_results = test_preset_configurations()
    
    # Test physics validation
    simulation, physics_analysis = test_physics_validation()
    
    # Test collision detection
    collision_report = test_collision_detection()
    
    # Test customization examples
    customization_results = test_customization_examples()
    
    # Create comparison visualization
    create_comparison_visualization(preset_results)
    
    print(f"\n🎉 Configurable Curve Generation Testing Complete!")
    
    # Summary statistics
    valid_presets = [name for name, result in preset_results.items() if result is not None]
    print(f"\n📊 Summary:")
    print(f"✓ Basic generation: {basic_path.total_length:.0f}mm track with {len(basic_path.control_points)} control points")
    print(f"✓ Presets working: {len(valid_presets)}/{len(preset_results)}")
    print(f"✓ Physics validation: {'✅ VALID' if physics_analysis['is_valid'] else '❌ INVALID'}")
    print(f"✓ Collision detection: {'✅ NO COLLISIONS' if collision_report.is_valid else '❌ COLLISIONS DETECTED'}")
    print(f"✓ Customization examples: {len(customization_results)} variations tested")
    
    print(f"\n🎯 Configurable curve generation is ready!")
    print(f"   Use create_configurable_track() for custom tracks")
    print(f"   Use create_preset_configurations() for quick starts")
    print(f"   Configure curve types, densities, and physics constraints")