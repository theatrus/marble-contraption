"""Track interface contract: the spine of the modular track architecture.

A track is a graph of ``Segment`` objects connected at typed ``Port`` faces.
Every segment carries an ``entry`` port and an ``exit`` port. Two ports mate when
their positions coincide, their headings are opposed, and their grades are
consistent. Headings are constrained to 8 compass directions at 45° increments
(giving right angles *and* 45s); grades are constrained to a small enum.

This module is intentionally CAD-agnostic: it knows about ports, headings,
grades, mating, and placement transforms. The actual solid geometry is produced
by ``primitives.py`` (the kit composer) or ``slicer.py`` (the hybrid front end),
both of which emit ``Segment`` objects conforming to this contract.

Port heading convention
------------------------
A port's ``heading`` is the **outward face normal** of its mating face, i.e. the
direction of travel *leaving the segment through that face*.

  * For an ``exit`` port the outward normal equals the travel-out direction.
  * For an ``entry`` port the outward normal points *backward* (opposite the
    travel-in direction).

So a straight running east has ``entry.heading == W`` and ``exit.heading == E``.
Two segments mate when one's exit heading is opposed to the other's entry
heading (E ↔ W), which is exactly the geometric "faces touching" condition.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import List, Tuple


# --------------------------------------------------------------------------- #
# Heading: travel/face direction in the XY plane as an angle (CCW from +X)
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class Heading:
    """Direction in the XY plane, in degrees (CCW from +X), normalised to [0, 360).

    A value object: any angle is representable, so square (45°) and hex (60°)
    generators share one type and mate by exact angle. ``E/NE/N/.../SE`` are named
    conveniences at the 45° compass points.
    """

    angle_deg: float = 0.0

    def __post_init__(self):
        object.__setattr__(self, "angle_deg", self.angle_deg % 360.0)

    @property
    def vector(self) -> Tuple[float, float, float]:
        a = math.radians(self.angle_deg)
        return (math.cos(a), math.sin(a), 0.0)

    @property
    def reverse(self) -> "Heading":
        return Heading(self.angle_deg + 180.0)

    def opposed(self, other: "Heading", tol: float = 1e-6) -> bool:
        return abs(((self.angle_deg - other.angle_deg) % 360.0) - 180.0) < tol

    @property
    def name(self) -> str:
        compass = {0: "E", 45: "NE", 90: "N", 135: "NW",
                   180: "W", 225: "SW", 270: "S", 315: "SE"}
        return compass.get(round(self.angle_deg) % 360, f"{self.angle_deg:g}deg")

    @classmethod
    def from_angle(cls, angle_deg: float) -> "Heading":
        return cls(angle_deg)


# Named conveniences (the 45° compass points).
Heading.E = Heading(0)
Heading.NE = Heading(45)
Heading.N = Heading(90)
Heading.NW = Heading(135)
Heading.W = Heading(180)
Heading.SW = Heading(225)
Heading.S = Heading(270)
Heading.SE = Heading(315)


# --------------------------------------------------------------------------- #
# Grade: channel pitch at a port face (degrees, along the port heading)
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class Grade:
    """Channel pitch at a port, in degrees measured along the port heading
    (positive = up, negative = down).

    A value object: *any* pitch is representable, so a generator can pick an
    exact grade to hit a target height drop. ``FLAT`` / ``DOWN_SMALL`` /
    ``UP_SMALL`` are named conveniences.
    """

    pitch_deg: float = 0.0

    @property
    def reverse(self) -> "Grade":
        """The grade as measured along the opposite heading (mating face)."""
        return Grade(-self.pitch_deg)

    @property
    def name(self) -> str:
        if abs(self.pitch_deg) < 1e-9:
            return "FLAT"
        return f"{'UP' if self.pitch_deg > 0 else 'DOWN'}{abs(self.pitch_deg):g}"


# Named conveniences (set as class attributes, after the dataclass is defined).
Grade.FLAT = Grade(0.0)
Grade.DOWN_SMALL = Grade(-8.0)  # descending along the direction of travel
Grade.UP_SMALL = Grade(8.0)     # ascending along the direction of travel


# --------------------------------------------------------------------------- #
# Port: a typed connection face
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class Port:
    position: Tuple[float, float, float]
    heading: Heading
    grade: Grade = Grade.FLAT

    def mates_with(self, other: "Port", tol: float = 1e-3) -> bool:
        """True when this port can physically connect to ``other``.

        Mating requires coincident positions, opposed headings, and consistent
        grades. "Consistent" means the pitch one port measures along its heading
        is the negation of the pitch the other measures along its (opposed)
        heading — so ``pitch(self) + pitch(other) == 0``.
        """
        pos_ok = all(abs(a - b) <= tol for a, b in zip(self.position, other.position))
        head_ok = self.heading.opposed(other.heading)
        grade_ok = abs(self.grade.pitch_deg + other.grade.pitch_deg) < 1e-6
        return pos_ok and head_ok and grade_ok

    def transformed(self, angle_deg: float, translation: Tuple[float, float, float]) -> "Port":
        """Rotate this port about world Z by ``angle_deg`` then translate.

        Mirrors the rigid transform applied to a segment's solid during
        placement, so the moved port tracks the moved geometry exactly.
        """
        a = math.radians(angle_deg)
        x, y, z = self.position
        nx = x * math.cos(a) - y * math.sin(a) + translation[0]
        ny = x * math.sin(a) + y * math.cos(a) + translation[1]
        nz = z + translation[2]
        new_heading = Heading.from_angle(self.heading.angle_deg + angle_deg)
        return Port((nx, ny, nz), new_heading, self.grade)


# --------------------------------------------------------------------------- #
# Segment: a printable solid plus its two ports (local frame)
# --------------------------------------------------------------------------- #
@dataclass
class Segment:
    """A single track piece in its *local* frame.

    By convention a freshly-built segment has its ``entry`` port at the origin
    with heading ``W`` (travel enters heading +X / East). The ``solid`` is any
    build123d Part/Solid/Compound.
    """

    name: str
    solid: object
    entry: Port
    exit: Port
    kind: str = "segment"
    meta: dict = field(default_factory=dict)
    centerline: List[Tuple[float, float, float]] = field(default_factory=list)
    # Floor-centreline samples in the segment's local frame (entry→exit). Used for
    # clearance analysis; transformed alongside the solid during placement.


# --------------------------------------------------------------------------- #
# Placement & assembly
# --------------------------------------------------------------------------- #
def placement_transform(segment: Segment, target: Port) -> Tuple[float, Tuple[float, float, float]]:
    """Return ``(angle_deg, translation)`` that mates ``segment.entry`` to ``target``.

    The rotation aligns the segment's entry heading to the reverse of the
    target's heading (so the faces touch with opposed normals); the translation
    places the entry at the target position. Because the entry is at the local
    origin, the translation is simply the target position.
    """
    angle = (target.heading.reverse.angle_deg - segment.entry.heading.angle_deg) % 360
    return angle, tuple(target.position)


def place(segment: Segment, target: Port):
    """Relocate ``segment`` so its entry mates ``target``.

    Returns ``(placed_solid, placed_entry_port, placed_exit_port)``. The port
    transforms are pure (no CAD backend); build123d is imported lazily and only
    when there is an actual solid to move, keeping this usable for pure
    graph/validation work (e.g. ``solid=None`` segments) without build123d.
    """
    angle, translation = placement_transform(segment, target)
    placed_entry = segment.entry.transformed(angle, translation)
    placed_exit = segment.exit.transformed(angle, translation)
    placed_centerline = [_transform_point(pt, angle, translation) for pt in segment.centerline]

    if segment.solid is None:
        placed_solid = None
    else:
        from build123d import Pos, Rotation

        loc = Pos(*translation) * Rotation(0, 0, angle)
        placed_solid = loc * segment.solid
    return placed_solid, placed_entry, placed_exit, placed_centerline


def _transform_point(pt, angle_deg, translation):
    """Rotate a point about world Z by ``angle_deg`` then translate (matches the
    yaw+translate that ``place`` applies to a segment)."""
    a = math.radians(angle_deg)
    x, y, z = pt
    return (
        x * math.cos(a) - y * math.sin(a) + translation[0],
        x * math.sin(a) + y * math.cos(a) + translation[1],
        z + translation[2],
    )


def solids_overlap(a, b) -> float:
    """Overlapping volume (mm³) of two placed solids; ~0 if disjoint or merely
    touching.

    This is the primitive behind the chosen "float-mating + 3D collision pass"
    model: ports guarantee exact mating, and real interference (a track folding
    back onto itself) is caught here. Mated neighbours share only a planar face,
    whose boolean intersection has ~0 volume, so they are not flagged. A cheap
    axis-aligned bounding-box test rejects far-apart pairs before the expensive
    boolean.
    """
    if a is None or b is None:
        return 0.0
    try:
        ba, bb = a.bounding_box(), b.bounding_box()
        if (ba.max.X < bb.min.X or bb.max.X < ba.min.X
                or ba.max.Y < bb.min.Y or bb.max.Y < ba.min.Y
                or ba.max.Z < bb.min.Z or bb.max.Z < ba.min.Z):
            return 0.0
    except Exception:
        pass  # no bounding box available — fall through to the boolean
    try:
        inter = a & b  # build123d intersection
        return float(getattr(inter, "volume", 0.0) or 0.0)
    except Exception:
        return 0.0


@dataclass
class PlacedSegment:
    """A segment positioned in world coordinates within an assembled track."""

    segment: Segment
    solid: object
    entry: Port
    exit: Port
    centerline: List[Tuple[float, float, float]] = field(default_factory=list)


class Track:
    """An ordered chain of segments assembled into world coordinates.

    Start with a seed segment (placed at its local frame) and append further
    segments; each new segment is mated to the running exit port. The class
    records every placement so we can export pieces individually *and* verify
    that consecutive ports actually mate.
    """

    def __init__(self, seed: Segment):
        self.placed: List[PlacedSegment] = [
            PlacedSegment(seed, seed.solid, seed.entry, seed.exit, list(seed.centerline))
        ]

    @property
    def cursor(self) -> Port:
        """The open exit port that the next segment will mate to."""
        return self.placed[-1].exit

    def append(self, segment: Segment) -> "Track":
        target = self.cursor
        # Validate the joint before doing any (expensive) geometry placement.
        angle, translation = placement_transform(segment, target)
        candidate_entry = segment.entry.transformed(angle, translation)
        if not candidate_entry.mates_with(target):
            raise ValueError(
                f"Segment {segment.name!r} entry {candidate_entry} does not mate "
                f"cursor {target}"
            )
        solid, entry, exit_, centerline = place(segment, target)
        self.placed.append(PlacedSegment(segment, solid, entry, exit_, centerline))
        return self

    def extend(self, segments: List[Segment]) -> "Track":
        for seg in segments:
            self.append(seg)
        return self

    def solids(self) -> List[object]:
        return [p.solid for p in self.placed]

    def compound(self):
        from build123d import Compound

        return Compound(self.solids())

    def joints(self) -> List[Tuple[Port, Port]]:
        """The mated (exit, entry) port pairs at each interior joint."""
        pairs = []
        for a, b in zip(self.placed[:-1], self.placed[1:]):
            pairs.append((a.exit, b.entry))
        return pairs

    def crossing_clearance(self, width: float, min_path_gap: float) -> float:
        """Minimum vertical centre-line gap between track passes that overlap in XY
        but are far apart along the path (``min_path_gap`` mm) — i.e. *different*
        passes, not the continuous local track.

        Returns ``inf`` if no two such passes come within ``width`` in XY. Subtract
        the profile's ``loaded_height`` to get the real marble headroom. Sampled at
        one point per piece (pieces are ~cell-long), which is adequate to drive a
        descent solve; the 3D collision pass remains the exact non-overlap check.
        """
        pts = []  # (x, y, z, cumulative-arc-length s)
        s = 0.0
        prev = None
        for placed in self.placed:
            samples = placed.centerline or [placed.entry.position]
            for cp in samples:
                if prev is not None:
                    s += math.dist(prev, cp)
                pts.append((cp[0], cp[1], cp[2], s))
                prev = cp

        best = math.inf
        for i in range(len(pts)):
            xi, yi, zi, si = pts[i]
            for j in range(i + 1, len(pts)):
                xj, yj, zj, sj = pts[j]
                if sj - si < min_path_gap:
                    continue  # same local pass — not a crossing
                if math.hypot(xi - xj, yi - yj) < width:
                    best = min(best, abs(zi - zj))
        return best

    def crossing_separation(self, width: float, min_path_gap: float) -> float:
        """Smallest along-path distance between two passes that overlap in XY (come
        within ``width``) yet are more than ``min_path_gap`` apart on the path.

        This is the tightest "different-pass" crossing; with a uniform descent its
        vertical gap is ``separation × sin(pitch)``, so it sets the pitch needed to
        clear every crossing. Returns ``inf`` if the track never crosses itself.
        Run on a flat layout (XY is grade-independent) to solve the descent.
        """
        pts = []
        s = 0.0
        prev = None
        for placed in self.placed:
            for cp in (placed.centerline or [placed.entry.position]):
                if prev is not None:
                    s += math.dist(prev, cp)
                pts.append((cp[0], cp[1], s))
                prev = cp

        best = math.inf
        for i in range(len(pts)):
            xi, yi, si = pts[i]
            for j in range(i + 1, len(pts)):
                xj, yj, sj = pts[j]
                if sj - si < min_path_gap:
                    continue
                if math.hypot(xi - xj, yi - yj) < width:
                    best = min(best, sj - si)
        return best

    def collisions(self, min_overlap_volume: float = 1.0) -> List[Tuple[int, int, float]]:
        """3D collision pass: pairs of placed segments whose solids interfere.

        Returns ``(i, j, overlap_mm3)`` for every pair whose overlapping volume
        exceeds ``min_overlap_volume`` (the threshold absorbs boolean fuzz at
        coincident faces, so consecutive mated pieces are not reported). Requires
        solids; segments with ``solid=None`` are skipped.
        """
        indexed = [(i, p.solid) for i, p in enumerate(self.placed) if p.solid is not None]
        hits: List[Tuple[int, int, float]] = []
        for ai in range(len(indexed)):
            i, a = indexed[ai]
            for bi in range(ai + 1, len(indexed)):
                j, b = indexed[bi]
                vol = solids_overlap(a, b)
                if vol > min_overlap_volume:
                    hits.append((i, j, vol))
        return hits
