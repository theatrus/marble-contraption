"""Check the exported meshes, including the moving lift and the keyed seam."""

from itertools import combinations
from math import hypot

import numpy as np
import trimesh

from .central import CHORD, JOINT_PARTS, LIFT_PARTS


def read_parts(file, expected, *, plate):
    scene = trimesh.load_scene(file)
    if scene.units != "millimeter" or set(scene.graph.nodes_geometry) != set(expected):
        raise ValueError(f"{file}: wrong units or part list")
    parts = {}
    for name in expected:
        transform, geometry = scene.graph[name]
        part = scene.geometry[geometry].copy().apply_transform(transform)
        if not part.is_volume or part.body_count != 1:
            raise ValueError(f"{file}: {name} must be one closed solid")
        if plate:
            lo, hi = part.bounds
            if abs(lo[2]) > 0.001 or min(lo[:2]) < 0 or np.any(hi > [330, 320, 325]):
                raise ValueError(f"{name} off the H3C plate")
        parts[name] = part
    if plate:
        for a, b in combinations(parts.values(), 2):
            gap = np.maximum(a.bounds[0] - b.bounds[1], b.bounds[0] - a.bounds[1])
            if max(gap[:2]) < 2:
                raise ValueError("Less than 2 mm between parts")
    return parts


def paths(machine):
    """Sample the nominal ball centre on each return, lift and outlet."""
    m = machine
    r = m.marble / 2
    offset = r * hypot(1, m.grade)
    for port in m.ports(returns=True):
        axis = np.asarray(port.heading.vector)
        x = np.linspace(m.radius, 0, 151)
        points = x[:, None] * axis
        points[:, 2] = m.inlet_z + m.grade * x + offset
        yield "load", points
    for i, port in enumerate(m.ports(returns=False)):
        axis = np.asarray(port.heading.vector)
        edge = m.bore - r
        rise = np.linspace(0, m.stroke, int(np.ceil(m.stroke)) + 1)
        points = edge * axis + np.zeros((len(rise), 3))
        points[:, 2] = m.piston_z - edge * m.grade + offset + rise
        yield "lift", points
        end = m.radius if i else m.radius + m.coupon_length - 4 - r
        x = np.linspace(edge, end, 201)
        points = x[:, None] * axis
        points[:, 2] = m.outlet_z - m.grade * x + offset
        # Follow the piston to its rim before stepping down to the outlet.
        points[x < m.bore + 1, 2] += m.piston_z + m.stroke - m.outlet_z
        yield "send", points


def check_exports(machine, out):
    names = JOINT_PARTS + LIFT_PARTS
    parts = read_parts(out / "Assembly.3mf", names, plate=False)
    plate = read_parts(out / "H3C.3mf", names, plate=True)
    joint = read_parts(out / "Joint.3mf", JOINT_PARTS, plate=True)
    lift = read_parts(out / "Lift.3mf", LIFT_PARTS, plate=True)
    for name, part in parts.items():
        for build in (plate, joint, lift):
            if name in build and not np.isclose(
                part.volume, build[name].volume, rtol=0.001
            ):
                raise ValueError(f"Volume changed on the plate for {name}")
    fixed = trimesh.util.concatenate(
        [p for k, p in parts.items() if k not in ("Piston", "Handle")]
    )
    radius = machine.marble / 2
    results = []
    for stage, points in paths(machine):
        _, distances, _ = trimesh.proximity.closest_point(fixed, points)
        if distances.min() < radius - CHORD - 0.001:
            raise ValueError(f"Blocked {stage} near {points[distances.argmin()]}")
        # Check floor contact too. A missing floor also passes a clearance test.
        if stage != "lift":
            radial = np.linalg.norm(points[:, :2], axis=1)
            lane = (radial > machine.bore + 3) & (
                (radial < machine.radius - 2) | (radial.max() > machine.radius + 2)
            )
            if distances[lane].max() > radius + CHORD:
                raise ValueError(f"Missing floor in {stage}")
        results.append(
            {
                "stage": stage,
                "samples": len(points),
                "nearest_mm": round(float(distances.min()), 3),
            }
        )
    return results
