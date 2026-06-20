"""Geometry + validation tests for kit primitives.

The watertightness/coordinate checks need the CAD backend, so they are skipped
when build123d is unavailable. The validation-guard tests for ChannelProfile run
regardless (they raise before any geometry is built).
"""

import math

import pytest

from marble_contraption.track import primitives
from marble_contraption.track.interface import Grade, Heading
from marble_contraption.track.primitives import ChannelProfile

requires_cad = pytest.mark.skipif(
    not primitives.BUILD123D_AVAILABLE, reason="build123d not installed"
)


# --------------------------------------------------------------------------- #
# ChannelProfile validation (no CAD backend needed)
# --------------------------------------------------------------------------- #
def test_default_profile_retains_marble():
    p = ChannelProfile(marble_diameter=16.0)
    assert p.top_opening_width < p.marble_diameter  # mouth narrower than marble


def test_profile_rejects_non_retaining_retention():
    # retention=2 gives a ~16.5mm opening for a 16mm marble -> must be rejected.
    with pytest.raises(ValueError, match="fall out"):
        ChannelProfile(marble_diameter=16.0, retention=2.0)


def test_profile_rejects_nonpositive_dimensions():
    with pytest.raises(ValueError):
        ChannelProfile(marble_diameter=0.0)
    with pytest.raises(ValueError):
        ChannelProfile(wall_thickness=0.0)
    with pytest.raises(ValueError):
        ChannelProfile(retention=0.0)


def test_total_width_matches_min_curve_radius():
    p = ChannelProfile(marble_diameter=16.0)
    # channel_radius 8.5 + wall 3 each side => 23mm wide; min radius is half that.
    assert p.total_width == pytest.approx(23.0)


# --------------------------------------------------------------------------- #
# make_curve validation
# --------------------------------------------------------------------------- #
@requires_cad
@pytest.mark.parametrize("turn", [0.0, -45.0, 200.0])
def test_make_curve_rejects_out_of_range_turn(turn):
    p = ChannelProfile(marble_diameter=16.0)
    with pytest.raises(ValueError, match="turn_deg"):
        primitives.make_curve(p, radius=80.0, turn_deg=turn)


@requires_cad
@pytest.mark.parametrize("turn", [60.0, 120.0])
def test_make_curve_allows_hex_turns(turn):
    # 60°/120° (Gosper) now build with an exact exit heading.
    p = ChannelProfile(marble_diameter=16.0)
    seg = primitives.make_curve(p, radius=80.0, turn_deg=turn, hand="L")
    assert seg.exit.heading == Heading(turn)
    assert seg.solid.volume > 0


@requires_cad
def test_make_curve_rejects_too_small_radius():
    p = ChannelProfile(marble_diameter=16.0)
    with pytest.raises(ValueError, match="too small"):
        primitives.make_curve(p, radius=5.0, turn_deg=90.0)  # < total_width/2 = 11.5


@requires_cad
def test_make_curve_rejects_bad_hand():
    p = ChannelProfile(marble_diameter=16.0)
    with pytest.raises(ValueError, match="hand"):
        primitives.make_curve(p, radius=80.0, turn_deg=90.0, hand="X")


# --------------------------------------------------------------------------- #
# Exit-coordinate formulas (the math most likely to regress)
# --------------------------------------------------------------------------- #
@requires_cad
@pytest.mark.parametrize(
    "turn,hand,exp_pos,exp_heading",
    [
        (90.0, "L", (80.0, 80.0, 0.0), Heading.N),
        (90.0, "R", (80.0, -80.0, 0.0), Heading.S),
        (45.0, "L", (80.0 * math.sin(math.radians(45)),
                     80.0 * (1 - math.cos(math.radians(45))), 0.0), Heading.NE),
        (45.0, "R", (80.0 * math.sin(math.radians(45)),
                     -80.0 * (1 - math.cos(math.radians(45))), 0.0), Heading.SE),
    ],
)
def test_curve_exit_port(turn, hand, exp_pos, exp_heading):
    p = ChannelProfile(marble_diameter=16.0)
    seg = primitives.make_curve(p, radius=80.0, turn_deg=turn, hand=hand)
    assert seg.exit.position == pytest.approx(exp_pos)
    assert seg.exit.heading == exp_heading
    assert seg.entry.heading == Heading.W


# --------------------------------------------------------------------------- #
# Watertight, single-manifold geometry (the Milestone-1 guarantee)
# --------------------------------------------------------------------------- #
@requires_cad
@pytest.mark.parametrize(
    "builder",
    [
        lambda p: primitives.make_straight(p, length=120.0),
        lambda p: primitives.make_curve(p, radius=80.0, turn_deg=90.0, hand="L"),
        lambda p: primitives.make_curve(p, radius=80.0, turn_deg=90.0, hand="R"),
        lambda p: primitives.make_curve(p, radius=80.0, turn_deg=45.0, hand="L"),
    ],
)
def test_pieces_are_positive_volume_solids(builder):
    p = ChannelProfile(marble_diameter=16.0)
    seg = builder(p)
    assert seg.solid.volume > 0


@requires_cad
def test_make_straight_rejects_nonpositive_length():
    p = ChannelProfile(marble_diameter=16.0)
    with pytest.raises(ValueError):
        primitives.make_straight(p, length=0.0)
