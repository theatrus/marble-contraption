"""Tests for the Gosper (flowsnake) hex space-filling generator."""

import pytest

from marble_contraption.track import primitives
from marble_contraption.track import Grade
from marble_contraption.track.spacefill import (
    GosperConfig,
    expand_lsystem,
    generate_gosper,
    gosper_edge_headings,
    gosper_runs_and_turns,
    track_stats,
    _GOSPER_RULES,
)

requires_cad = pytest.mark.skipif(
    not primitives.BUILD123D_AVAILABLE, reason="build123d not installed"
)


# --------------------------------------------------------------------------- #
# Pure hex L-system / turtle logic
# --------------------------------------------------------------------------- #
def test_order1_is_the_seven_segment_flowsnake():
    headings = gosper_edge_headings(expand_lsystem("A", _GOSPER_RULES, 1))
    assert headings == [0, 5, 3, 4, 0, 0, 1]
    runs, turns = gosper_runs_and_turns(headings)
    assert runs == [1, 1, 1, 1, 2, 1]
    assert turns == [(60.0, "R"), (120.0, "R"), (60.0, "L"), (120.0, "L"), (60.0, "L")]


def test_edge_count_grows_as_flowsnake():
    # Each forward symbol expands to 7 => an order-n Gosper has 7^n edges.
    for order in (1, 2, 3):
        n = len(gosper_edge_headings(expand_lsystem("A", _GOSPER_RULES, order)))
        assert n == 7 ** order


def test_turns_are_only_hex_60_or_120():
    runs, turns = gosper_runs_and_turns(
        gosper_edge_headings(expand_lsystem("A", _GOSPER_RULES, 2)))
    assert all(td in (60.0, 120.0) and hand in ("L", "R") for td, hand in turns)


# --------------------------------------------------------------------------- #
# Generated track (needs the CAD backend) — order 1 keeps it fast
# --------------------------------------------------------------------------- #
@requires_cad
@pytest.mark.parametrize("grade", [Grade.FLAT, Grade.DOWN_SMALL])
def test_order1_gosper_assembles_collision_free(grade):
    track = generate_gosper(GosperConfig(order=1, grade=grade))
    assert all(a.mates_with(b) for a, b in track.joints())
    assert track.collisions() == []
    if grade != Grade.FLAT:
        assert track_stats(track)["descends_monotonically"]
        assert track_stats(track)["total_drop_mm"] > 0


@requires_cad
def test_gosper_height_drop_is_hit_exactly():
    track = generate_gosper(GosperConfig(order=1, height_drop=80.0))
    assert track_stats(track)["total_drop_mm"] == pytest.approx(80.0, rel=1e-3)


@requires_cad
def test_gosper_rejects_too_small_step():
    p = primitives.ChannelProfile(marble_diameter=16.0)
    with pytest.raises(ValueError):
        generate_gosper(GosperConfig(order=1, step=1.0, profile=p))
