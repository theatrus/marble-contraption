"""Core physics equations and calculations for marble contraptions."""

import numpy as np
from typing import Tuple


def banking_angle(velocity: float, radius: float, gravity: float = 9.81) -> float:
    """
    Calculate required banking angle for a curve.
    
    Args:
        velocity: Marble velocity in m/s
        radius: Curve radius in m
        gravity: Gravitational acceleration in m/s²
    
    Returns:
        Banking angle in radians
    
    Formula: tan(θ) = v² / (r × g)
    """
    if radius <= 0:
        return 0.0
    return np.arctan(velocity**2 / (radius * gravity))


def velocity_from_height(
    start_height: float, 
    current_height: float, 
    efficiency: float = 0.85,
    gravity: float = 9.81
) -> float:
    """
    Calculate velocity using energy conservation.
    
    Args:
        start_height: Starting height in m
        current_height: Current height in m  
        efficiency: Energy retention factor (0.7-0.9)
        gravity: Gravitational acceleration in m/s²
        
    Returns:
        Velocity in m/s
        
    Formula: v = √(2 × g × Δh × η)
    For rolling sphere: v = √(10/7 × g × Δh × η)
    """
    delta_h = start_height - current_height
    if delta_h <= 0:
        return 0.0
    
    # Account for rotational kinetic energy of rolling sphere
    # Total KE = translational + rotational = (1/2)mv² + (1/5)mv² = (7/10)mv²
    # So: (7/10)mv² = mgh → v² = (10/7)gh
    return np.sqrt((10.0 / 7.0) * gravity * delta_h * efficiency)


def minimum_curve_radius(
    velocity: float,
    max_bank_angle: float = 45.0,
    friction_coeff: float = 0.3,
    gravity: float = 9.81
) -> float:
    """
    Calculate minimum curve radius to prevent derailment.
    
    Args:
        velocity: Marble velocity in m/s
        max_bank_angle: Maximum banking angle in degrees
        friction_coeff: Friction coefficient
        gravity: Gravitational acceleration in m/s²
        
    Returns:
        Minimum radius in m
        
    Formula: r_min = v² / (g × (tan(θ_max) + μ))
    """
    if velocity <= 0:
        return 0.0
    
    theta_rad = np.radians(max_bank_angle)
    return velocity**2 / (gravity * (np.tan(theta_rad) + friction_coeff))


def loop_critical_velocity(loop_radius: float, gravity: float = 9.81) -> float:
    """
    Calculate critical velocity at the top of a vertical loop.
    
    Args:
        loop_radius: Loop radius in m
        gravity: Gravitational acceleration in m/s²
        
    Returns:
        Critical velocity in m/s
        
    Formula: v_critical = √(r × g)
    """
    return np.sqrt(loop_radius * gravity)


def loop_entry_velocity(
    loop_radius: float,
    loop_type: str = "clothoid",
    efficiency: float = 0.85,
    gravity: float = 9.81
) -> float:
    """
    Calculate required entry velocity for a loop.
    
    Args:
        loop_radius: Loop radius in m
        loop_type: "circular" or "clothoid" (teardrop)
        efficiency: Energy retention factor
        gravity: Gravitational acceleration in m/s²
        
    Returns:
        Required entry velocity in m/s
    """
    v_critical = loop_critical_velocity(loop_radius, gravity)
    
    # Height marble must climb to reach top of loop
    if loop_type == "circular":
        climb_height = 2 * loop_radius  # Full diameter
        safety_factor = 5.0  # Traditional rule of thumb
    else:  # clothoid/teardrop
        climb_height = 2 * loop_radius  # Approximate
        safety_factor = 2.5  # More efficient shape
    
    # Energy at entry must account for climb + critical velocity at top
    # KE_entry = KE_top + PE_climb
    # (7/10)mv_entry² = (7/10)mv_critical² + mgh
    energy_needed = (7.0/10.0) * v_critical**2 + gravity * climb_height
    
    # Account for efficiency losses
    return np.sqrt((10.0/7.0) * energy_needed / efficiency)


def projectile_motion(
    launch_velocity: float,
    launch_angle: float,
    launch_height: float = 0.0,
    landing_height: float = 0.0,
    gravity: float = 9.81
) -> Tuple[float, float, float]:
    """
    Calculate projectile motion for marble jumps.
    
    Args:
        launch_velocity: Initial velocity in m/s
        launch_angle: Launch angle in degrees above horizontal
        launch_height: Launch height in m
        landing_height: Landing height in m
        gravity: Gravitational acceleration in m/s²
        
    Returns:
        Tuple of (horizontal_distance, flight_time, landing_velocity)
    """
    angle_rad = np.radians(launch_angle)
    vx = launch_velocity * np.cos(angle_rad)
    vy = launch_velocity * np.sin(angle_rad)
    
    height_diff = launch_height - landing_height
    
    # Quadratic equation for time: -0.5*g*t² + vy*t + height_diff = 0
    # t = (vy ± √(vy² + 2*g*height_diff)) / g
    discriminant = vy**2 + 2 * gravity * height_diff
    if discriminant < 0:
        return 0.0, 0.0, 0.0  # No solution
    
    # Take positive root for forward time
    t_flight = (vy + np.sqrt(discriminant)) / gravity
    
    horizontal_distance = vx * t_flight
    
    # Landing velocity components
    vx_land = vx  # No horizontal acceleration
    vy_land = vy - gravity * t_flight
    landing_velocity = np.sqrt(vx_land**2 + vy_land**2)
    
    return horizontal_distance, t_flight, landing_velocity


def centripetal_acceleration(velocity: float, radius: float) -> float:
    """
    Calculate centripetal acceleration.
    
    Args:
        velocity: Velocity in m/s
        radius: Curve radius in m
        
    Returns:
        Centripetal acceleration in m/s²
    """
    if radius <= 0:
        return 0.0
    return velocity**2 / radius


def lateral_g_force(velocity: float, radius: float, gravity: float = 9.81) -> float:
    """
    Calculate lateral g-force in a curve.
    
    Args:
        velocity: Velocity in m/s
        radius: Curve radius in m
        gravity: Gravitational acceleration in m/s²
        
    Returns:
        Lateral acceleration in g's
    """
    return centripetal_acceleration(velocity, radius) / gravity


def minimum_radius_for_g_limit(velocity: float, max_lateral_g: float, gravity: float = 9.81) -> float:
    """
    Calculate minimum curve radius for a given G-force limit.
    
    Args:
        velocity: Marble velocity in m/s
        max_lateral_g: Maximum lateral acceleration in g's
        gravity: Gravitational acceleration in m/s²
        
    Returns:
        Minimum radius in m
        
    Formula: r_min = v² / (max_g × g)
    """
    if velocity <= 0 or max_lateral_g <= 0:
        return 0.0
    return velocity**2 / (max_lateral_g * gravity)