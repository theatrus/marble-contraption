"""Tests for the space-filling (Hilbert) generator.

The L-system / turtle logic is pure and tested without the CAD backend; the
generated-geometry tests are gated on build123d.
"""

import pytest

from marble_contraption.track import primitives
from marble_contraption.track import Grade
from marble_contraption.track.spacefill import (
    SpaceFillingConfig,
    edge_headings,
    expand_lsystem,
    generate_hilbert,
    runs_and_turns,
    track_stats,
    _HILBERT_RULES,
)

requires_cad = pytest.mark.skipif(
    not primitives.BUILD123D_AVAILABLE, reason="build123d not installed"
)


# --------------------------------------------------------------------------- #
# Pure L-system / turtle logic
# --------------------------------------------------------------------------- #
def test_lsystem_expands():
    assert expand_lsystem("A", _HILBERT_RULES, 0) == "A"
    assert expand_lsystem("A", _HILBERT_RULES, 1) == "-BF+AFA+FB-"


def test_order1_is_a_three_edge_u_turn():
    headings = edge_headings(expand_lsystem("A", _HILBERT_RULES, 1))
    assert headings == [3, 0, 1]                  # S, E, N — a ⊐
    runs, turns = runs_and_turns(headings)
    assert runs == [1, 1, 1]
    assert turns == ["L", "L"]


def test_edge_count_grows_as_hilbert():
    # An order-n Hilbert curve visits 4^n cells => 4^n - 1 edges.
    for order in (1, 2, 3):
        n = len(edge_headings(expand_lsystem("A", _HILBERT_RULES, order)))
        assert n == 4 ** order - 1


# --------------------------------------------------------------------------- #
# Generated track (needs the CAD backend)
# --------------------------------------------------------------------------- #
@requires_cad
@pytest.mark.parametrize("grade", [Grade.FLAT, Grade.DOWN_SMALL])
def test_order1_track_assembles_collision_free(grade):
    track = generate_hilbert(SpaceFillingConfig(order=1, grade=grade))
    assert len(track.placed) == 5                 # straight,curve,straight,curve,straight
    assert all(a.mates_with(b) for a, b in track.joints())
    assert track.collisions() == []


@requires_cad
def test_graded_hilbert_descends_into_compact_footprint():
    track = generate_hilbert(SpaceFillingConfig(order=2, grade=Grade.DOWN_SMALL))
    st = track_stats(track)
    assert st["descends_monotonically"]
    assert st["total_drop_mm"] > 0
    fw, fh = st["footprint_mm"]
    # Compact: the descending run packs into a bounded square footprint.
    assert fw < 200 and fh < 200
    assert track.collisions() == []


@requires_cad
def test_flat_layout_has_no_descent():
    track = generate_hilbert(SpaceFillingConfig(order=2, grade=Grade.FLAT))
    assert track_stats(track)["total_drop_mm"] == pytest.approx(0.0, abs=1e-6)


@requires_cad
@pytest.mark.parametrize("target", [60.0, 150.0])
def test_height_drop_is_hit_exactly(target):
    # height_drop overrides the grade to descend exactly `target` mm.
    track = generate_hilbert(SpaceFillingConfig(order=2, height_drop=target))
    st = track_stats(track)
    assert st["descends_monotonically"]
    assert st["total_drop_mm"] == pytest.approx(target, rel=1e-3)
    assert track.collisions() == []


def test_generator_rejects_bad_config():
    # Both are validated up front, before any geometry is built (so no CAD needed).
    with pytest.raises(ValueError):
        generate_hilbert(SpaceFillingConfig(order=0))
    with pytest.raises(ValueError):
        generate_hilbert(SpaceFillingConfig(order=1, straight=-5.0))  # straight=0 is OK now
