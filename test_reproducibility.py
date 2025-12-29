"""Test script for reproducibility and project management."""

import numpy as np
import json
from pathlib import Path
from marble_contraption.core import (
    ProjectConfig, 
    ProjectManager,
    create_reproducible_project,
    list_projects
)
from marble_contraption.path import (
    create_track_path,
    PhysicsSimulator,
    analyze_physics_simulation
)

def test_basic_reproducibility():
    """Test that the same seed produces identical results."""
    print("=== Testing Basic Reproducibility ===")
    
    # Create two projects with the same seed
    seed = 42
    
    project1 = create_reproducible_project(
        project_name="reproducibility_test_1",
        master_seed=seed,
        output_dir="./test_output/repro1"
    )
    
    project2 = create_reproducible_project(
        project_name="reproducibility_test_2", 
        master_seed=seed,
        output_dir="./test_output/repro2"
    )
    
    print(f"Project 1 hash: {project1.config.get_project_hash()}")
    print(f"Project 2 hash: {project2.config.get_project_hash()}")
    
    # They should have the same seeds
    assert project1.config.reproducibility.path_seed == project2.config.reproducibility.path_seed
    assert project1.config.reproducibility.support_seed == project2.config.reproducibility.support_seed
    assert project1.config.reproducibility.physics_seed == project2.config.reproducibility.physics_seed
    
    print("✓ Same master seed produces identical sub-seeds")
    
    # Test path generation reproducibility
    control_points = [
        (0, 0, 100),
        (50, 30, 80),
        (100, 0, 60),
        (150, -30, 40),
        (200, 0, 0)
    ]
    
    path1 = create_track_path(
        control_points=control_points,
        n_samples=100,
        random_seed=project1.config.reproducibility.get_path_seed()
    )
    
    path2 = create_track_path(
        control_points=control_points,
        n_samples=100,
        random_seed=project2.config.reproducibility.get_path_seed()
    )
    
    # Paths should be identical
    assert len(path1.points) == len(path2.points)
    assert abs(path1.total_length - path2.total_length) < 1e-10
    
    # Check a few sample points
    for i in [0, 25, 50, 75, 99]:
        pos1 = path1.points[i].position
        pos2 = path2.points[i].position
        assert np.allclose(pos1, pos2, atol=1e-10), f"Position mismatch at point {i}"
        
        assert abs(path1.points[i].curvature - path2.points[i].curvature) < 1e-10
    
    print("✓ Path generation is reproducible")
    
    return project1, project2

def test_physics_reproducibility(project1, project2):
    """Test that physics simulation is reproducible."""
    print("\n=== Testing Physics Reproducibility ===")
    
    # Create identical paths
    control_points = [
        (0, 0, 150),
        (100, 50, 100), 
        (200, 0, 50),
        (300, -50, 0)
    ]
    
    path1 = create_track_path(control_points, n_samples=200)
    path2 = create_track_path(control_points, n_samples=200)
    
    # Run physics simulations
    simulator1 = PhysicsSimulator(
        marble_config=project1.config.marble,
        track_config=project1.config.track,
        physics_config=project1.config.physics
    )
    
    simulator2 = PhysicsSimulator(
        marble_config=project2.config.marble,
        track_config=project2.config.track,
        physics_config=project2.config.physics
    )
    
    simulation1 = simulator1.simulate(path1)
    simulation2 = simulator2.simulate(path2)
    
    # Physics results should be identical
    assert len(simulation1.physics_points) == len(simulation2.physics_points)
    assert simulation1.is_valid == simulation2.is_valid
    assert len(simulation1.validation_issues) == len(simulation2.validation_issues)
    
    # Check velocities and forces match
    for i in range(len(simulation1.physics_points)):
        p1 = simulation1.physics_points[i]
        p2 = simulation2.physics_points[i]
        
        assert abs(p1.velocity - p2.velocity) < 1e-10
        assert abs(p1.bank_angle - p2.bank_angle) < 1e-10
        assert abs(p1.lateral_g_force - p2.lateral_g_force) < 1e-10
    
    print("✓ Physics simulation is reproducible")

def test_different_seeds():
    """Test that different seeds produce different results."""
    print("\n=== Testing Different Seeds ===")
    
    # Create projects with different seeds
    project_a = create_reproducible_project(
        project_name="different_seed_a",
        master_seed=111,
        output_dir="./test_output/diff_a"
    )
    
    project_b = create_reproducible_project(
        project_name="different_seed_b", 
        master_seed=222,
        output_dir="./test_output/diff_b"
    )
    
    # Seeds should be different
    assert project_a.config.reproducibility.path_seed != project_b.config.reproducibility.path_seed
    assert project_a.config.reproducibility.support_seed != project_b.config.reproducibility.support_seed
    
    print("✓ Different master seeds produce different sub-seeds")
    
    # Project hashes should be different
    hash_a = project_a.config.get_project_hash()
    hash_b = project_b.config.get_project_hash()
    
    assert hash_a != hash_b
    print(f"✓ Project hashes differ: {hash_a} vs {hash_b}")

def test_project_serialization():
    """Test saving and loading projects."""
    print("\n=== Testing Project Serialization ===")
    
    # Create a project
    original_project = create_reproducible_project(
        project_name="serialization_test",
        master_seed=9999,
        output_dir="./test_output/serialization"
    )
    
    # Modify some settings
    original_project.config.marble.diameter = 18.0
    original_project.config.track.max_bank_angle = 45.0
    original_project.config.physics.max_lateral_g = 2.5
    
    # Save the project
    project_file = original_project.save_project(overwrite=True)
    print(f"Project saved to: {project_file}")
    
    # Load it back
    loaded_project = ProjectManager.load_project(project_file)
    
    # Verify everything matches
    assert loaded_project.config.project_name == original_project.config.project_name
    assert loaded_project.config.marble.diameter == 18.0
    assert loaded_project.config.track.max_bank_angle == 45.0
    assert loaded_project.config.physics.max_lateral_g == 2.5
    assert loaded_project.config.reproducibility.master_seed == 9999
    
    # Hashes should match
    assert loaded_project.config.get_project_hash() == original_project.config.get_project_hash()
    
    print("✓ Project serialization/deserialization works correctly")
    
    return loaded_project

def test_project_listing():
    """Test project discovery and listing."""
    print("\n=== Testing Project Listing ===")
    
    # List all projects
    projects = list_projects("./test_output")
    print(f"Found {len(projects)} projects:")
    
    for project in projects:
        print(f"  - {project['name']} ({project['hash']}): seed={project['master_seed']}")
    
    # Should find at least the projects we created
    project_names = {p['name'] for p in projects}
    expected_names = {
        'reproducibility_test_1', 'reproducibility_test_2',
        'different_seed_a', 'different_seed_b', 'serialization_test'
    }
    
    found_expected = project_names.intersection(expected_names)
    print(f"✓ Found {len(found_expected)}/{len(expected_names)} expected projects")

def test_project_data_saving():
    """Test saving path and physics data with metadata."""
    print("\n=== Testing Data Saving ===")
    
    project = create_reproducible_project(
        project_name="data_saving_test",
        master_seed=7777,
        output_dir="./test_output/data_saving"
    )
    
    # Create some test data
    control_points = [(0, 0, 100), (100, 0, 50), (200, 0, 0)]
    path = create_track_path(control_points, n_samples=50)
    
    # Save path data
    path_data = {
        'control_points': control_points,
        'total_length': path.total_length,
        'num_points': len(path.points),
        'sample_positions': [p.position.tolist() for p in path.points[:5]]  # First 5 points
    }
    
    path_file = project.save_path_data(path_data)
    print(f"Path data saved to: {path_file}")
    
    # Verify the saved data includes metadata
    with open(path_file, 'r') as f:
        saved_data = json.load(f)
    
    assert 'metadata' in saved_data
    assert 'path_data' in saved_data
    assert saved_data['metadata']['project_hash'] == project.config.get_project_hash()
    assert saved_data['metadata']['path_seed'] == project.config.reproducibility.get_path_seed()
    
    print("✓ Path data saved with correct metadata")
    
    # Test physics data saving
    simulator = PhysicsSimulator(
        marble_config=project.config.marble,
        track_config=project.config.track,
        physics_config=project.config.physics
    )
    
    simulation = simulator.simulate(path)
    analysis = analyze_physics_simulation(simulation)
    
    physics_file = project.save_physics_data(analysis)
    print(f"Physics data saved to: {physics_file}")
    
    print("✓ Data saving with metadata works correctly")

if __name__ == "__main__":
    print("🔄 Testing Marble Contraption Reproducibility\n")
    
    # Run all reproducibility tests
    project1, project2 = test_basic_reproducibility()
    test_physics_reproducibility(project1, project2)
    test_different_seeds()
    loaded_project = test_project_serialization()
    test_project_listing()
    test_project_data_saving()
    
    print("\n🎉 All reproducibility tests passed!")
    print("\n=== Summary ===")
    print("✓ Random seed management implemented")
    print("✓ Projects are completely reproducible with same seeds")
    print("✓ Different seeds produce different results")
    print("✓ Project serialization/loading works")
    print("✓ Data saving includes proper metadata")
    print("\nMarble contraption projects are now fully reproducible! 🎯")