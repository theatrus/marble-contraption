"""Measure nominal rolling and lift paths against both halves of the mechanism."""

from math import hypot, pi

import numpy as np
import trimesh

from ..track.auger import Auger
from .auger import COLORS
from .central import CHORD
from .central_checks import read_parts


def polar(r, angle, z):
    return np.column_stack((r * np.cos(angle), r * np.sin(angle), z))


def paths(m: Auger):
    """Return stage, stationary XYZ and rotating XYZ. Choose OUT1 as phase zero.

    Each lane traces the same path in the rotor frame, a third turn apart.
    Hold the screw still at the handoffs. Model gravity release after the
    marble centre has crossed the edge of the flight.
    """
    a = m.marble / 2
    # At the bore the centre pivots over the last point on the inlet ramp,
    # then rests against the shaft until the next flight reaches it.
    z0 = m.inlet_z + m.grade * m.bore + (a * a - (m.bore - m.run_radius) ** 2) ** 0.5
    z1 = m.outlet_z + 8
    taper = 6 / 9
    # Centre of a sphere tangent to the conical ejector and the shaft.
    start = z1 - a * (hypot(1, taper) - 1) / taper
    # Keep lifting until gravity can roll the marble off the outer edge.
    release = m.rim + 1.5
    end = start + (release - m.run_radius) / taper
    z = np.r_[np.linspace(z0, start, 101), np.linspace(start, end, 16)[1:]]
    r = m.run_radius + taper * np.maximum(z - start, 0)
    angle = np.clip((m.upper - z) / (m.upper - m.lower), 0, 1) * pi / 3
    offset = np.full_like(z, m.contact_height)
    offset[z > start] = [m.flight_offset(x) for x in r[z > start]]
    phase = 2 * pi * (z - offset - m.start) / m.pitch

    # At the first sample the point of contact lies on the port face.
    x = np.linspace(m.radius - a * m.grade / hypot(1, m.grade), m.run_radius, 65)
    h = m.inlet_z + m.grade * x + a * hypot(1, m.grade)
    edge = x < m.bore - a * m.grade / hypot(1, m.grade)
    h[edge] = m.inlet_z + m.grade * m.bore + np.sqrt(a * a - (m.bore - x[edge]) ** 2)
    wait = np.linspace(1, 0, 11)[1:]
    theta = phase[0] - 2 * pi * np.r_[np.ones(len(x)), wait] / m.pitch
    x = np.r_[x, np.full(len(wait), m.run_radius)]
    h = np.r_[h, np.full(len(wait), z0)]
    yield "load", polar(x, pi / 3, h), polar(x, theta, h)
    yield "lift", polar(r, angle, z), polar(r, phase, z)
    edge = m.rim + a
    x = np.r_[
        m.rim + a * np.sin(np.linspace(np.arcsin((release - m.rim) / a), pi / 2, 41)),
        np.full(16, edge),
        np.linspace(edge, m.radius, 64),
    ]
    h = m.outlet_z - m.grade * x + a * hypot(1, m.grade)
    h[:41] = np.maximum(
        h[:41],
        end - offset[-1] + np.array([m.flight_offset(radius) for radius in x[:41]]),
    )
    h[41:57] = np.linspace(h[40], h[57], 18)[1:-1]
    yield "exit", polar(x, 0, h), polar(x, phase[-1], h)


def nearest(mesh, points):
    # Limit the number of candidate triangle pairs kept in memory.
    return np.concatenate(
        [
            trimesh.proximity.closest_point(mesh, block)[1]
            for block in np.array_split(points, 1 + len(points) // 32)
        ]
    )


def check_exports(m, out):
    parts = read_parts(out / "Assembly.3mf", COLORS, plate=False)
    plate = read_parts(out / "H3C.3mf", COLORS, plate=True)
    for name, part in parts.items():
        if not np.isclose(part.volume, plate[name].volume, rtol=0.001):
            raise ValueError(f"Volume mismatch for {name}")
    fixed = trimesh.util.concatenate(
        [parts[n] for n in ("Inlet", "Guide", "Outlet", "Cap")]
    )
    screw = parts["Screw"]
    # Exclude the shaft. Proximity to it alone cannot prove lift contact.
    flight = screw.submesh(
        [
            np.flatnonzero(
                np.linalg.norm(screw.triangles_center[:, :2], axis=1) > m.core + 0.5
            )
        ],
        append=True,
    )
    results = []
    for label, world, local in paths(m):
        radius = m.marble / 2
        distance = nearest(screw, local)
        if distance.min() < radius - CHORD - 0.001:
            raise ValueError(f"{label} hits rotor at {local[distance.argmin()]}")
        if label == "lift" and nearest(flight, local).max() > radius + CHORD:
            raise ValueError("Lost contact with the screw")
        for lane in range(3):
            points = trimesh.transform_points(
                world,
                trimesh.transformations.rotation_matrix(lane * 2 * pi / 3, [0, 0, 1]),
            )
            wall = nearest(fixed, points)
            if wall.min() < radius - CHORD - 0.001:
                raise ValueError(f"{label} hits guide at {points[wall.argmin()]}")
            if label != "lift" and np.minimum(distance, wall).max() > radius + CHORD:
                raise ValueError(f"Missing support in {label}")
            results.append(
                {
                    "lane": lane + 1,
                    "stage": label,
                    "samples": len(world),
                    "rotor_mm": round(float(distance.min()), 3),
                    "fixed_mm": round(float(wall.min()), 3),
                }
            )
    return results
