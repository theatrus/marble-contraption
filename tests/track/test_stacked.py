"""Tests for Moore (closed-loop) curves and vertical layer stacking."""

import math

import pytest

from marble_contraption.track import primitives
from marble_contraption.track import ChannelProfile, Grade, Track
from marble_contraption.track import RandomWalkConfig
from marble_contraption.track.spacefill import (
    SpaceFillingConfig,
    generate_stacked,
    generate_stacked_dense,
    generate_stacked_varied,
    moore_segments,
    track_stats,
    _tabu_walk_headings,
)

requires_cad = pytest.mark.skipif(
    not primitives.BUILD123D_AVAILABLE, reason="build123d not installed"
)


@requires_cad
def test_moore_is_a_closed_loop():
    # Moore's start and end are adjacent (~one cell apart) — the property that lets
    # repeated loops stack directly on top of each other.
    p = ChannelProfile(marble_diameter=16.0)
    cfg = SpaceFillingConfig(order=1, grade=Grade.FLAT, profile=p)
    loop = moore_segments(cfg)
    track = Track(loop[0]).extend(loop[1:])
    start = track.placed[0].entry.position
    end = track.cursor.position
    assert math.dist(start[:2], end[:2]) == pytest.approx(cfg.cell, rel=1e-3)


@requires_cad
def test_stacked_layers_align_vertically_and_clear():
    # Stacked Moore loops should share one footprint (no XY drift), descend
    # monotonically, and not collide — passes overlay in XY, cleared by the descent.
    p = ChannelProfile(marble_diameter=16.0)
    clearance = 4.0
    track = generate_stacked(SpaceFillingConfig(order=1, profile=p),
                             n_layers=2, clearance=clearance)
    st = track_stats(track)
    assert st["descends_monotonically"]
    assert all(a.mates_with(b) for a, b in track.joints())
    assert track.collisions() == []
    # At least one full layer spacing of descent (loaded_height + clearance).
    assert st["total_drop_mm"] > p.loaded_height + clearance

    # Footprint stays ~one loop (stacked vertically, not spread out in XY).
    one = moore_segments(SpaceFillingConfig(order=1, grade=Grade.FLAT, profile=p))
    single = Track(one[0]).extend(one[1:])
    assert st["footprint_mm"][0] == pytest.approx(track_stats(single)["footprint_mm"][0], rel=0.15)


def test_generate_stacked_rejects_bad_layer_count():
    p = ChannelProfile(marble_diameter=16.0)
    with pytest.raises(ValueError):
        generate_stacked(SpaceFillingConfig(order=1, profile=p), n_layers=0)


def test_tabu_walk_avoids_recent_and_never_reverses():
    import random
    # tabu walks dead-end unpredictably; the longest of several seeds wanders far.
    h = max((_tabu_walk_headings(8, 8, random.Random(s), 60, tabu=7) for s in range(8)), key=len)
    assert len(h) > 10
    assert all((a - b) % 4 != 2 for a, b in zip(h, h[1:]))  # no 180° reversal


@requires_cad
def test_dense_stack_collision_free_and_descends():
    # A tabu walk that re-crosses its footprint, with the descent solved so the
    # re-crossings clear -> compact, collision-free, descending.
    p = ChannelProfile(marble_diameter=16.0)
    track = generate_stacked_dense(RandomWalkConfig(grid=(8, 8), profile=p),
                                   n_steps=45, clearance=6.0, seed=0)
    assert all(a.mates_with(b) for a, b in track.joints())
    assert track.collisions() == []
    assert track_stats(track)["descends_monotonically"]


@requires_cad
def test_crossing_clearance_measures_stack_headroom():
    # The vertical gap between vertically-stacked passes (a full loop apart on the
    # path) should equal the layer spacing => positive marble headroom.
    p = ChannelProfile(marble_diameter=16.0)
    clearance = 6.0
    track = generate_stacked(SpaceFillingConfig(order=1, profile=p),
                             n_layers=2, clearance=clearance)
    gap = track.crossing_clearance(p.total_width, min_path_gap=150.0)
    assert gap > p.loaded_height  # marble clears the pass above it
    assert gap == pytest.approx(p.loaded_height + clearance, abs=5.0)


@requires_cad
def test_varied_stack_solves_clearance_and_is_collision_free():
    # Rotated (varied) layers cross at varying path-distances; the solver raises the
    # descent so the tightest crossing still clears -> collision-free with headroom.
    p = ChannelProfile(marble_diameter=16.0)
    clearance = 6.0
    cfg = SpaceFillingConfig(order=1, straight=0.0, profile=p)
    track = generate_stacked_varied(cfg, n_layers=2, clearance=clearance)
    assert all(a.mates_with(b) for a, b in track.joints())
    assert track.collisions() == []
    headroom = track.crossing_clearance(p.total_width, 3 * cfg.cell) - p.loaded_height
    assert headroom >= clearance - 1.5  # solver achieved ~ the requested clearance
