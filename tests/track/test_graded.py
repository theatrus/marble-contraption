"""Tests for graded (sloped) primitives — the M2 slope foundation."""

import math

import pytest

from marble_contraption.track import primitives
from marble_contraption.track import (
    ChannelProfile,
    Grade,
    Heading,
    Track,
    make_helix_curve,
    make_ramp,
    make_straight,
)

requires_cad = pytest.mark.skipif(
    not primitives.BUILD123D_AVAILABLE, reason="build123d not installed"
)

PITCH = math.radians(abs(Grade.DOWN_SMALL.pitch_deg))


@requires_cad
def test_ramp_descends_with_correct_run_and_drop():
    p = ChannelProfile(marble_diameter=16.0)
    L = 120.0
    ramp = make_ramp(p, length=L)
    assert ramp.entry.position == pytest.approx((0.0, 0.0, 0.0))
    assert ramp.entry.heading == Heading.W and ramp.entry.grade == Grade.UP_SMALL
    assert ramp.exit.heading == Heading.E and ramp.exit.grade == Grade.DOWN_SMALL
    assert ramp.exit.position == pytest.approx(
        (L * math.cos(PITCH), 0.0, -L * math.sin(PITCH)), abs=1e-6
    )
    assert ramp.solid.volume > 0


@requires_cad
def test_ramp_rejects_flat_grade_and_bad_length():
    p = ChannelProfile(marble_diameter=16.0)
    with pytest.raises(ValueError):
        make_ramp(p, length=120.0, grade=Grade.FLAT)
    with pytest.raises(ValueError):
        make_ramp(p, length=0.0)


@requires_cad
@pytest.mark.parametrize("hand,exp_heading", [("L", Heading.N), ("R", Heading.S)])
def test_helix_curve_descends_and_turns(hand, exp_heading):
    p = ChannelProfile(marble_diameter=16.0)
    seg = make_helix_curve(p, radius=80.0, turn_deg=90.0, hand=hand)
    assert seg.entry.heading == Heading.W and seg.entry.grade == Grade.UP_SMALL
    assert seg.exit.heading == exp_heading and seg.exit.grade == Grade.DOWN_SMALL
    assert seg.exit.position[2] < -1.0           # descended
    assert seg.solid.volume > 0


@requires_cad
def test_graded_chain_mates_descends_and_is_collision_free():
    p = ChannelProfile(marble_diameter=16.0)
    track = Track(make_ramp(p, 120.0, name="r0")).extend([
        make_helix_curve(p, 80.0, 90.0, "L", name="h"),
        make_ramp(p, 120.0, name="r1"),
    ])
    assert all(a.mates_with(b) for a, b in track.joints())
    zs = [ps.entry.position[2] for ps in track.placed] + [track.cursor.position[2]]
    assert all(a >= b for a, b in zip(zs, zs[1:]))   # monotone descent
    assert track.collisions() == []


@requires_cad
def test_flat_piece_will_not_mate_a_sloped_exit():
    # The grade-sum gate refuses a flat straight against a descending ramp exit
    # (you need a grade-transition piece, M2.2).
    p = ChannelProfile(marble_diameter=16.0)
    with pytest.raises(ValueError):
        Track(make_ramp(p, 120.0)).append(make_straight(p, 100.0))
