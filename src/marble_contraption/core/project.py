"""Project management utilities for reproducible marble contraption generation."""

import json
import os
from pathlib import Path
from typing import Dict, Any, Optional
import numpy as np

from .config import ProjectConfig


class ProjectManager:
    """Manages marble contraption projects with reproducibility and serialization."""
    
    def __init__(self, project_config: ProjectConfig):
        self.config = project_config
        self.project_dir = Path(project_config.output_dir)
        
    def save_project(self, overwrite: bool = False) -> Path:
        """
        Save the complete project configuration to disk.
        
        Args:
            overwrite: Whether to overwrite existing project files
            
        Returns:
            Path to the saved project file
            
        Raises:
            FileExistsError: If project exists and overwrite=False
        """
        # Create output directory
        self.project_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate project filename with hash for uniqueness
        project_hash = self.config.get_project_hash()
        project_file = self.project_dir / f"{self.config.project_name}_{project_hash}.json"
        
        if project_file.exists() and not overwrite:
            raise FileExistsError(f"Project file {project_file} already exists. Use overwrite=True to replace.")
        
        # Save configuration
        with open(project_file, 'w') as f:
            json.dump(self.config.to_dict(), f, indent=2)
        
        print(f"Project saved: {project_file}")
        return project_file
    
    @classmethod
    def load_project(cls, project_file: Path) -> "ProjectManager":
        """
        Load a project from a saved configuration file.
        
        Args:
            project_file: Path to the project JSON file
            
        Returns:
            ProjectManager instance with loaded configuration
        """
        with open(project_file, 'r') as f:
            config_dict = json.load(f)
        
        config = ProjectConfig.from_dict(config_dict)
        return cls(config)
    
    def get_output_path(self, filename: str) -> Path:
        """Get the full path for an output file."""
        return self.project_dir / filename
    
    def save_path_data(self, path_data: Dict[str, Any], filename: str = "path_data.json") -> Path:
        """Save path generation data for reproducibility."""
        output_file = self.get_output_path(filename)
        
        # Add metadata
        path_data_with_meta = {
            'metadata': {
                'project_hash': self.config.get_project_hash(),
                'path_seed': self.config.reproducibility.get_path_seed(),
                'project_name': self.config.project_name
            },
            'path_data': path_data
        }
        
        with open(output_file, 'w') as f:
            json.dump(path_data_with_meta, f, indent=2, default=self._json_serializer)
        
        return output_file
    
    def save_physics_data(self, physics_data: Dict[str, Any], filename: str = "physics_data.json") -> Path:
        """Save physics simulation data for reproducibility."""
        output_file = self.get_output_path(filename)
        
        # Add metadata  
        physics_data_with_meta = {
            'metadata': {
                'project_hash': self.config.get_project_hash(),
                'physics_seed': self.config.reproducibility.get_physics_seed(),
                'project_name': self.config.project_name
            },
            'physics_data': physics_data
        }
        
        with open(output_file, 'w') as f:
            json.dump(physics_data_with_meta, f, indent=2, default=self._json_serializer)
        
        return output_file
    
    @staticmethod
    def _json_serializer(obj):
        """Custom JSON serializer for numpy arrays and other types."""
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        elif isinstance(obj, np.floating):
            return float(obj)
        elif isinstance(obj, np.integer):
            return int(obj)
        raise TypeError(f"Object of type {type(obj)} is not JSON serializable")
    
    def create_project_summary(self) -> Dict[str, Any]:
        """Create a summary of the project configuration."""
        return {
            'project_name': self.config.project_name,
            'project_hash': self.config.get_project_hash(),
            'marble': {
                'diameter_mm': self.config.marble.diameter,
                'mass_g': self.config.marble.mass
            },
            'physics': {
                'max_velocity_estimate': self._estimate_max_velocity(),
                'efficiency': self.config.physics.efficiency,
                'max_lateral_g': self.config.physics.max_lateral_g
            },
            'reproducibility': {
                'master_seed': self.config.reproducibility.master_seed,
                'is_reproducible': self.config.reproducibility.master_seed is not None
            },
            'output_dir': str(self.project_dir)
        }
    
    def _estimate_max_velocity(self) -> float:
        """Estimate maximum velocity based on typical height drops."""
        # Assume typical 200mm height drop for estimation
        typical_height_drop = 0.2  # meters
        from .physics import velocity_from_height
        
        return velocity_from_height(
            start_height=typical_height_drop,
            current_height=0.0,
            efficiency=self.config.physics.efficiency,
            gravity=self.config.physics.gravity
        )


def create_reproducible_project(
    project_name: str,
    master_seed: int,
    output_dir: str = "./output"
) -> ProjectManager:
    """
    Create a new reproducible marble contraption project.
    
    Args:
        project_name: Name for the project
        master_seed: Master seed for all random operations
        output_dir: Directory for project outputs
        
    Returns:
        ProjectManager instance
    """
    config = ProjectConfig.with_seed(master_seed, project_name)
    config.output_dir = output_dir
    
    manager = ProjectManager(config)
    
    # Save the project immediately for reproducibility
    manager.save_project()
    
    print(f"Created reproducible project '{project_name}' with seed {master_seed}")
    print(f"Project hash: {config.get_project_hash()}")
    
    return manager


def list_projects(output_dir: str = "./output") -> list:
    """List all saved projects in the output directory."""
    output_path = Path(output_dir)
    if not output_path.exists():
        return []
    
    project_files = list(output_path.glob("*.json"))
    projects = []
    
    for project_file in project_files:
        try:
            with open(project_file, 'r') as f:
                config_dict = json.load(f)
            
            projects.append({
                'file': project_file,
                'name': config_dict.get('project_name', 'unknown'),
                'hash': ProjectConfig.from_dict(config_dict).get_project_hash(),
                'master_seed': config_dict.get('reproducibility', {}).get('master_seed')
            })
        except Exception:
            # Skip files that can't be parsed as project configs
            continue
    
    return projects


# Example usage functions for demonstration
def create_example_projects():
    """Create some example projects with different configurations."""
    
    # Project 1: Basic marble run
    basic_project = create_reproducible_project(
        project_name="basic_marble_run",
        master_seed=12345,
        output_dir="./examples/basic"
    )
    
    # Project 2: High-speed track  
    config = ProjectConfig.with_seed(67890, "high_speed_track")
    config.marble.diameter = 20.0  # Larger marble
    config.physics.max_lateral_g = 3.0  # Higher g-force tolerance
    config.output_dir = "./examples/high_speed"
    
    high_speed_project = ProjectManager(config)
    high_speed_project.save_project()
    
    # Project 3: Precision miniature
    config = ProjectConfig.with_seed(11111, "miniature_precision")
    config.marble.diameter = 8.0  # Small marble
    config.track.channel_clearance = 0.5  # Tight tolerances
    config.supports.kill_distance = 1.5  # Fine support structure
    config.output_dir = "./examples/miniature"
    
    miniature_project = ProjectManager(config)
    miniature_project.save_project()
    
    print("\nExample projects created:")
    for project in [basic_project, high_speed_project, miniature_project]:
        summary = project.create_project_summary()
        print(f"  - {summary['project_name']}: {summary['project_hash']} (seed: {summary['reproducibility']['master_seed']})")
        
    return [basic_project, high_speed_project, miniature_project]