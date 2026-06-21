"""Kit-of-parts primitives (Front End A).

Each function returns a :class:`~marble_contraption.track.interface.Segment` in
its local frame: the entry port sits at the origin with travel heading +X
(East), the channel opens toward world +Z.

Geometry strategy
-----------------
The old pipeline lofted ~100 oriented cross-sections through one global spline,
which twists and self-intersects on curves. Here every primitive is built from a
*single, well-behaved* operation:

  * ``straight``  -> extrude the U-channel profile along its normal.
  * ``curve``     -> revolve the U-channel profile about a vertical axis.

A revolve about the vertical (Z) axis is exact and twist-free, and keeps the
channel opening pointed at +Z for the entire arc — precisely the property the
loft failed to maintain. Flat 45° and 90° turns are the same operation with a
different ``revolution_arc``.
"""

from __future__ import annotations

import math
import warnings
from dataclasses import dataclass

from .interface import Grade, Heading, Port, Segment

try:
    from build123d import (
        Align,
        Axis,
        BuildSketch,
        Circle,
        Locations,
        Mode,
        Plane,
        Pos,
        Rectangle,
        Rotation,
        Vector,
        extrude,
        loft,
        revolve,
    )

    BUILD123D_AVAILABLE = True
except ImportError:  # pragma: no cover - exercised only without the CAD backend
    BUILD123D_AVAILABLE = False
    warnings.warn("Build123d not available; primitives cannot build geometry.")


@dataclass
class ChannelProfile:
    """Cross-section parameters for the marble channel.

    The profile is a block with a circular groove carved into its top. Walls
    rise ``retention`` above the groove centre so the marble is partially
    captured (top opening is narrower than the marble diameter).
    """

    marble_diameter: float = 16.0
    clearance: float = 0.5       # radial gap around the marble
    wall_thickness: float = 3.0  # material beside the channel
    floor_thickness: float = 3.0 # material below the channel
    retention: float = 4.0       # wall rise above channel centre (< channel radius)

    @property
    def channel_radius(self) -> float:
        return self.marble_diameter / 2.0 + self.clearance

    @property
    def center_z(self) -> float:
        return self.floor_thickness + self.channel_radius

    @property
    def total_width(self) -> float:
        return 2.0 * self.channel_radius + 2.0 * self.wall_thickness

    @property
    def loaded_height(self) -> float:
        """Height from the floor to the top of a seated marble.

        The marble sits in the groove (centre at ``center_z``) and its top reaches
        ``center_z + marble_radius`` — which is *above* the channel walls
        (``total_height``). Vertical stacking must clear this, not just the walls.
        """
        return self.center_z + self.marble_diameter / 2.0

    @property
    def min_curve_radius(self) -> float:
        """Smallest centreline radius that keeps the inner wall from pinching.

        ``total_width/2`` alone is only the self-intersection limit (inner edge at
        radius 0 — a degenerate point). The marble follows the channel centreline
        however tightly it pivots, so the real constraint is just a substantial
        inner wall: we require the inner edge to sit at least one wall-thickness
        from the turn centre. (Tighter pivots are possible but thin the inner wall;
        truly tiny ones would need an asymmetric profile.)
        """
        return self.total_width / 2.0 + self.wall_thickness

    @property
    def effective_retention(self) -> float:
        # Walls cannot rise past (radius - 0.5) or they would close over the channel.
        return min(self.retention, self.channel_radius - 0.5)

    @property
    def total_height(self) -> float:
        return self.center_z + self.effective_retention

    @property
    def top_opening_width(self) -> float:
        """Width of the channel mouth; must be < marble_diameter to capture it."""
        r = self.channel_radius
        er = self.effective_retention
        return 2.0 * math.sqrt(max(r * r - er * er, 0.0))

    def __post_init__(self):
        if self.marble_diameter <= 0:
            raise ValueError("marble_diameter must be > 0")
        if self.clearance < 0:
            raise ValueError("clearance must be >= 0")
        if self.wall_thickness <= 0 or self.floor_thickness <= 0:
            raise ValueError("wall_thickness and floor_thickness must be > 0")
        if self.retention <= 0:
            raise ValueError("retention must be > 0 to capture the marble")
        # The channel only retains the marble if its mouth is narrower than the
        # marble. Refuse to silently build a profile the marble falls out of.
        if self.top_opening_width >= self.marble_diameter:
            min_ret = math.sqrt(self.clearance * (self.marble_diameter + self.clearance))
            raise ValueError(
                f"top opening {self.top_opening_width:.2f}mm >= marble "
                f"{self.marble_diameter:.1f}mm; the marble would fall out. "
                f"Increase retention to at least {min_ret:.2f}mm."
            )


def _u_channel_sketch(profile: ChannelProfile):
    """Build the U-channel cross-section as a sketch on the world Y-Z plane.

    On ``Plane.YZ`` the local axes map to (world Y, world Z), so the profile
    spans the channel width in Y and its height in Z, with its normal along +X
    (the local travel direction before placement).
    """
    r = profile.channel_radius
    w = profile.total_width
    h = profile.total_height
    cz = profile.center_z

    with BuildSketch(Plane.YZ) as sk:
        # Outer block: bottom edge on world z=0, centred on the channel axis.
        Rectangle(w, h, align=(Align.CENTER, Align.MIN))
        # Carve the circular groove; its centre sits at z = cz.
        with Locations((0, cz)):
            Circle(r, mode=Mode.SUBTRACT)
    return sk.sketch


def make_straight(
    profile: ChannelProfile,
    length: float,
    name: str = "straight",
) -> Segment:
    """A flat straight running East for ``length`` mm."""
    if not BUILD123D_AVAILABLE:
        raise RuntimeError("Build123d required to build geometry")
    if length <= 0:
        raise ValueError("length must be > 0")

    sketch = _u_channel_sketch(profile)
    solid = extrude(sketch, amount=length)  # along +X (YZ-plane normal)

    entry = Port((0.0, 0.0, 0.0), Heading.W, Grade.FLAT)
    exit_ = Port((length, 0.0, 0.0), Heading.E, Grade.FLAT)
    return Segment(
        name=name,
        solid=solid,
        entry=entry,
        exit=exit_,
        kind="straight",
        meta={"length": length},
        centerline=[(0.0, 0.0, 0.0), (length, 0.0, 0.0)],
    )


def make_curve(
    profile: ChannelProfile,
    radius: float,
    turn_deg: float = 90.0,
    hand: str = "L",
    name: str | None = None,
) -> Segment:
    """A flat circular turn of ``turn_deg`` and centreline ``radius``.

    ``hand='L'`` turns toward +Y (left), ``hand='R'`` toward -Y (right). The
    turn must resolve to a legal heading, so ``turn_deg`` should be a multiple
    of 45.
    """
    if not BUILD123D_AVAILABLE:
        raise RuntimeError("Build123d required to build geometry")
    if hand not in ("L", "R"):
        raise ValueError("hand must be 'L' or 'R'")
    # Heading is a value object now, so the exit port carries the exact turn angle
    # (no snapping); any turn in (0, 180] is valid — 45/90 for the square rail,
    # 60/120 for the hex (Gosper) rail.
    if not (0.0 < turn_deg <= 180.0):
        raise ValueError(f"turn_deg must be in (0, 180]; got {turn_deg}")
    min_radius = profile.min_curve_radius
    if radius < min_radius:
        raise ValueError(
            f"radius {radius}mm is too small; must be >= {min_radius:.2f}mm so the "
            f"inner wall doesn't pinch (inner edge >= one marble radius)"
        )

    sketch = _u_channel_sketch(profile)
    name = name or f"curve{int(turn_deg)}{hand}"
    theta = math.radians(turn_deg)

    if hand == "L":
        # Centre to the left of travel at (0, +R); revolve CCW.
        axis = Axis((0.0, radius, 0.0), (0.0, 0.0, 1.0))
        solid = revolve(sketch, axis=axis, revolution_arc=turn_deg)
        exit_pos = (radius * math.sin(theta), radius * (1.0 - math.cos(theta)), 0.0)
        exit_heading = Heading.from_angle(turn_deg)
    else:
        # Centre to the right of travel at (0, -R); revolve CW.
        axis = Axis((0.0, -radius, 0.0), (0.0, 0.0, 1.0))
        solid = revolve(sketch, axis=axis, revolution_arc=-turn_deg)
        exit_pos = (radius * math.sin(theta), -radius * (1.0 - math.cos(theta)), 0.0)
        exit_heading = Heading.from_angle(-turn_deg)

    entry = Port((0.0, 0.0, 0.0), Heading.W, Grade.FLAT)
    exit_ = Port(exit_pos, exit_heading, Grade.FLAT)
    sgn = 1.0 if hand == "L" else -1.0
    cl_n = max(6, int(turn_deg / 15.0) + 1)
    centerline = [
        (radius * math.sin(theta * k / cl_n), sgn * radius * (1 - math.cos(theta * k / cl_n)), 0.0)
        for k in range(cl_n + 1)
    ]
    return Segment(
        name=name,
        solid=solid,
        entry=entry,
        exit=exit_,
        kind="curve",
        meta={"radius": radius, "turn_deg": turn_deg, "hand": hand},
        centerline=centerline,
    )


# --------------------------------------------------------------------------- #
# Graded (sloped) primitives — M2.
#
# Every graded piece bakes a *fixed* pitch (the Grade magnitude) into its
# geometry and carries an UP entry / DOWN exit port. Because the pitch is fixed
# and intrinsic, the existing yaw-about-Z + 3D-translate placement mates two
# graded pieces slope-continuously, and the grade-sum gate still refuses a flat
# piece against a sloped one. A space-filling generator emits all-graded pieces
# to get a continuous, monotone descent.
# --------------------------------------------------------------------------- #
def _grade_pitch_rad(grade: Grade) -> float:
    pitch = abs(grade.pitch_deg)
    if pitch <= 0:
        raise ValueError("graded primitives need a non-flat grade")
    return math.radians(pitch)


def make_ramp(
    profile: ChannelProfile,
    length: float,
    grade: Grade = Grade.DOWN_SMALL,
    name: str = "ramp",
) -> Segment:
    """A straight that descends at the grade's pitch (the channel is routed into
    an inclined ramp, so its cut faces stay perpendicular to travel)."""
    if not BUILD123D_AVAILABLE:
        raise RuntimeError("Build123d required to build geometry")
    if length <= 0:
        raise ValueError("length must be > 0")

    phi = _grade_pitch_rad(grade)
    flat = extrude(_u_channel_sketch(profile), amount=length)  # along +X

    # Pitch the whole piece down about Y; pick the sign that lowers the +X end.
    rot = Rotation(0, math.degrees(phi), 0)
    if (rot * Pos(1, 0, 0)).position.Z > 0:
        rot = Rotation(0, -math.degrees(phi), 0)
    solid = rot * flat
    exit_world = (rot * Pos(length, 0, 0)).position  # exit tracks the rotated solid exactly

    # Stamp ports with the *actual* pitch so mating stays truthful at any grade.
    up, down = Grade(abs(grade.pitch_deg)), Grade(-abs(grade.pitch_deg))
    entry = Port((0.0, 0.0, 0.0), Heading.W, up)
    exit_ = Port((exit_world.X, exit_world.Y, exit_world.Z), Heading.E, down)
    ramp_centerline = [(0.0, 0.0, 0.0), (exit_world.X, exit_world.Y, exit_world.Z)]
    return Segment(
        name=name,
        solid=solid,
        entry=entry,
        exit=exit_,
        kind="ramp",
        meta={"length": length, "drop": -exit_world.Z, "grade_deg": math.degrees(phi)},
        centerline=ramp_centerline,
    )


def _section_on_frame(profile: ChannelProfile, origin, tangent):
    """U-channel cross-section centred at ``origin``, perpendicular to ``tangent``,
    with its opening held to world-up (so the marble stays cradled under gravity)."""
    t = Vector(*tangent).normalized()
    width_axis = Vector(0, 0, 1).cross(t).normalized()
    pl = Plane(origin=Vector(*origin), x_dir=width_axis, z_dir=t)
    with BuildSketch(pl) as sk:
        Rectangle(profile.total_width, profile.total_height, align=(Align.CENTER, Align.MIN))
        with Locations((0, profile.center_z)):
            Circle(profile.channel_radius, mode=Mode.SUBTRACT)
    return sk.sketch


def make_helix_curve(
    profile: ChannelProfile,
    radius: float,
    turn_deg: float = 90.0,
    hand: str = "L",
    grade: Grade = Grade.DOWN_SMALL,
    name: str | None = None,
) -> Segment:
    """A curve that turns ``turn_deg`` in plan while descending at the grade's
    pitch — a helical sweep. Built by lofting world-up-locked cross-sections along
    the helix centreline (twist-free; the section count scales with the turn)."""
    if not BUILD123D_AVAILABLE:
        raise RuntimeError("Build123d required to build geometry")
    if hand not in ("L", "R"):
        raise ValueError("hand must be 'L' or 'R'")
    if not (0.0 < turn_deg <= 180.0):
        raise ValueError(f"turn_deg must be in (0, 180]; got {turn_deg}")
    min_radius = profile.min_curve_radius
    if radius < min_radius:
        raise ValueError(
            f"radius {radius}mm is too small; must be >= {min_radius:.2f}mm so the "
            f"inner wall doesn't pinch (inner edge >= one marble radius)"
        )

    phi = _grade_pitch_rad(grade)
    sign = 1.0 if hand == "L" else -1.0
    turn_rad = math.radians(turn_deg)
    # dz/dtheta = -R*tan(phi) makes the helix tangent pitch exactly phi everywhere,
    # so a ramp and a helix at the same grade join with no kink.
    dz = radius * math.tan(phi)
    n = max(8, int(turn_deg / 7.5))

    def point(k):
        th = turn_rad * k / n
        return (radius * math.sin(th), sign * radius * (1 - math.cos(th)), -dz * th)

    def tangent(k):
        th = turn_rad * k / n
        return (radius * math.cos(th), sign * radius * math.sin(th), -dz)

    sections = [_section_on_frame(profile, point(k), tangent(k)) for k in range(n + 1)]
    solid = loft(sections)
    helix_centerline = [point(k) for k in range(n + 1)]

    name = name or f"helix{int(turn_deg)}{hand}"
    up, down = Grade(abs(grade.pitch_deg)), Grade(-abs(grade.pitch_deg))
    entry = Port((0.0, 0.0, 0.0), Heading.W, up)
    exit_ = Port(point(n), Heading.from_angle(sign * turn_deg), down)
    return Segment(
        name=name,
        solid=solid,
        entry=entry,
        exit=exit_,
        kind="helix_curve",
        meta={"radius": radius, "turn_deg": turn_deg, "hand": hand,
              "drop": dz * turn_rad, "grade_deg": math.degrees(phi)},
        centerline=helix_centerline,
    )
