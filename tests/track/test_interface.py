"""Pure-algebra tests for the track interface contract.

These run without the CAD backend: they exercise the heading/grade/port/place
math that every multi-segment assembly depends on, where a sign error passes the
demo (which only prints) but corrupts every real track.
"""

import math

import pytest

from marble_contraption.track.interface import (
    Grade,
    Heading,
    Port,
    Segment,
    Track,
    placement_transform,
)


# --------------------------------------------------------------------------- #
# Heading
# --------------------------------------------------------------------------- #
_COMPASS = [Heading.E, Heading.NE, Heading.N, Heading.NW,
            Heading.W, Heading.SW, Heading.S, Heading.SE]


def test_heading_reverse_is_opposed():
    for h in _COMPASS:
        assert h.reverse.opposed(h)
        assert (h.reverse.angle_deg - h.angle_deg) % 360 == 180


@pytest.mark.parametrize(
    "angle,expected",
    [(0, Heading.E), (90, Heading.N), (-90, Heading.S), (-45, Heading.SE),
     (360, Heading.E), (405, Heading.NE), (60, Heading(60)), (120, Heading(120))],
)
def test_from_angle_normalises_without_snapping(angle, expected):
    # Headings are exact now (hex 60°/120° survive, no snap to 45°).
    assert Heading.from_angle(angle) == expected


def test_heading_vector_unit_and_direction():
    assert Heading.E.vector == pytest.approx((1.0, 0.0, 0.0))
    assert Heading.N.vector == pytest.approx((0.0, 1.0, 0.0), abs=1e-12)


# --------------------------------------------------------------------------- #
# Mating
# --------------------------------------------------------------------------- #
def test_mate_requires_opposed_headings_and_coincident_position():
    a = Port((10.0, 0.0, 0.0), Heading.E)
    b = Port((10.0, 0.0, 0.0), Heading.W)
    assert a.mates_with(b)
    # Same heading (not opposed) -> no mate.
    assert not a.mates_with(Port((10.0, 0.0, 0.0), Heading.E))
    # Opposed but displaced beyond tolerance -> no mate.
    assert not a.mates_with(Port((10.1, 0.0, 0.0), Heading.W))


def test_mate_position_tolerance_boundary():
    a = Port((0.0, 0.0, 0.0), Heading.E)
    assert a.mates_with(Port((0.0009, 0.0, 0.0), Heading.W))      # within 1e-3
    assert not a.mates_with(Port((0.0011, 0.0, 0.0), Heading.W))  # outside 1e-3


def test_grade_mate_sign_rule():
    # A continuing descent: exit pitch (along travel) + entry pitch (backward) == 0.
    down = Port((0.0, 0.0, 0.0), Heading.E, Grade.DOWN_SMALL)
    up = Port((0.0, 0.0, 0.0), Heading.W, Grade.UP_SMALL)
    assert down.mates_with(up)
    # Flat only mates flat.
    flat = Port((0.0, 0.0, 0.0), Heading.W, Grade.FLAT)
    assert not down.mates_with(flat)
    assert Port((0.0, 0.0, 0.0), Heading.E, Grade.FLAT).mates_with(flat)


def test_grade_reverse():
    assert Grade.DOWN_SMALL.reverse == Grade.UP_SMALL
    assert Grade.FLAT.reverse == Grade.FLAT
    # Grade is a value object: any pitch is representable and reverses cleanly.
    assert Grade(-12.5).reverse == Grade(12.5)


# --------------------------------------------------------------------------- #
# Port.transformed
# --------------------------------------------------------------------------- #
def test_port_transformed_rotation_then_translation():
    p = Port((10.0, 0.0, 0.0), Heading.E)
    # Rotate +90° about Z, then translate by (1,2,0).
    q = p.transformed(90.0, (1.0, 2.0, 0.0))
    assert q.position == pytest.approx((1.0, 12.0, 0.0))  # (10,0) -> (0,10) -> (1,12)
    assert q.heading == Heading.N
    assert q.grade == p.grade


# --------------------------------------------------------------------------- #
# placement_transform
# --------------------------------------------------------------------------- #
def test_placement_transform_aligns_entry_to_target():
    # A canonical entry (heading W at origin) placed against an exit heading N
    # must rotate so the entry becomes S (opposed to N).
    entry = Port((0.0, 0.0, 0.0), Heading.W)
    seg = Segment("s", solid=None, entry=entry, exit=Port((5.0, 0.0, 0.0), Heading.E))
    target = Port((3.0, 4.0, 0.0), Heading.N)
    angle, translation = placement_transform(seg, target)
    moved_entry = entry.transformed(angle, translation)
    assert moved_entry.mates_with(target)
    assert translation == (3.0, 4.0, 0.0)


# --------------------------------------------------------------------------- #
# Track assembly (no geometry — uses None solids)
# --------------------------------------------------------------------------- #
def _stub(name, entry, exit_):
    return Segment(name, solid=None, entry=entry, exit=exit_)


def test_track_chains_and_cursor_tracks_analytic_position():
    # straight east 120, then a 90° left curve of radius 80 (entry W, exit N at (80,80)).
    straight = _stub("straight",
                     Port((0.0, 0.0, 0.0), Heading.W),
                     Port((120.0, 0.0, 0.0), Heading.E))
    curve = _stub("curve90L",
                  Port((0.0, 0.0, 0.0), Heading.W),
                  Port((80.0, 80.0, 0.0), Heading.N))

    track = Track(straight).append(curve)
    (exit_port, entry_port), = track.joints()
    assert exit_port.mates_with(entry_port)  # assert, unlike the demo which prints
    assert track.cursor.position == pytest.approx((200.0, 80.0, 0.0))
    assert track.cursor.heading == Heading.N


def test_track_rejects_non_mating_append():
    straight = _stub("straight",
                     Port((0.0, 0.0, 0.0), Heading.W),
                     Port((120.0, 0.0, 0.0), Heading.E, Grade.DOWN_SMALL))
    # Next piece is flat — grade mismatch must be refused.
    flat = _stub("flat",
                 Port((0.0, 0.0, 0.0), Heading.W, Grade.FLAT),
                 Port((50.0, 0.0, 0.0), Heading.E))
    with pytest.raises(ValueError):
        Track(straight).append(flat)
