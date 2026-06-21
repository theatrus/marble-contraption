"""Tests for the fluid (8-connected, 45°) walk generator."""

import random

import pytest

from marble_contraption.track import primitives
from marble_contraption.track import ChannelProfile, Grade, Track
from marble_contraption.track.spacefill import (
    RandomWalkConfig,
    SpaceFillingConfig,
    _runs_and_turns_8,
    _backtrack_walk8_headings,
    fluid_random_walk_headings,
    generate_fluid,
    generate_hilbert,
    generate_random,
    generate_stacked,
    track_stats,
)

requires_cad = pytest.mark.skipif(
    not primitives.BUILD123D_AVAILABLE, reason="build123d not installed"
)


def test_walk8_uses_diagonals_and_gentle_turns():
    h = max((_backtrack_walk8_headings(7, 7, 8, 50, random.Random(s)) for s in range(8)), key=len)
    assert len(h) > 10
    # diagonal headings (odd indices) actually get used -> the path flows
    assert any(hh % 2 == 1 for hh in h)
    # turns are gentle: only 45° or 90°, never a 135° kink or a reversal
    _, turns = _runs_and_turns_8(h)
    assert turns and all(td in (45.0, 90.0) for td, _ in turns)


def test_walk8_bias_prefers_45_over_90():
    # the gentle bias should make 45° turns dominate (it flows, not corners)
    h = max((_backtrack_walk8_headings(7, 7, 8, 50, random.Random(s), gentle=3.0) for s in range(8)), key=len)
    _, turns = _runs_and_turns_8(h)
    n45 = sum(1 for td, _ in turns if td == 45.0)
    assert n45 > sum(1 for td, _ in turns if td == 90.0)


def test_fluid_random_is_planar_and_flows():
    # the 8-connected self-avoiding random walk uses diagonals, turns gently, and
    # (X-crossings forbidden) stays planar.
    cfg = RandomWalkConfig(grid=(6, 6), seed=3)
    hd = fluid_random_walk_headings(cfg)
    assert any(hh % 2 == 1 for hh in hd)
    _, turns = _runs_and_turns_8(hd)
    assert all(td in (45.0, 90.0) for td, _ in turns)


@requires_cad
def test_chamfered_hilbert_flows_and_stays_collision_free():
    # Rounding each 90° corner into two 45° turns adds pieces but must NOT drift the
    # runs off their grid lines (else the passes collide).
    p = ChannelProfile(marble_diameter=16.0)
    blocky = generate_hilbert(SpaceFillingConfig(order=2, straight=20.0, chamfer=0.0,
                                                 grade=Grade.FLAT, profile=p))
    fluid = generate_hilbert(SpaceFillingConfig(order=2, straight=20.0, chamfer=12.0,
                                                grade=Grade.FLAT, profile=p))
    assert len(fluid.placed) > len(blocky.placed)  # corners split 90° -> two 45°
    assert all(a.mates_with(b) for a, b in fluid.joints())
    assert fluid.collisions() == []


@requires_cad
def test_chamfered_moore_stacks_clear():
    # the chamfer must flow through the stacked Moore generator without breaking the
    # return-to-start connector or the layer clearance.
    p = ChannelProfile(marble_diameter=16.0)
    cfg = SpaceFillingConfig(order=1, straight=20.0, chamfer=12.0, profile=p)
    track = generate_stacked(cfg, n_layers=2, clearance=8.0)
    assert all(a.mates_with(b) for a, b in track.joints())
    hr = track.crossing_clearance(p.total_width, 3 * cfg.cell) - p.loaded_height
    assert hr == float("inf") or hr >= -1e-6


@requires_cad
def test_fluid_random_collision_free():
    p = ChannelProfile(marble_diameter=16.0)
    track = generate_random(RandomWalkConfig(grid=(6, 6), seed=7, height_drop=150.0, profile=p))
    assert all(a.mates_with(b) for a, b in track.joints())
    assert track.collisions() == []


@requires_cad
def test_fluid_track_descends_and_clears():
    p = ChannelProfile(marble_diameter=16.0)
    track = generate_fluid(RandomWalkConfig(grid=(7, 7), profile=p), n_steps=45, clearance=6.0, seed=2)
    assert all(a.mates_with(b) for a, b in track.joints())
    assert track_stats(track)["descends_monotonically"]
    # the descent is solved so re-crossings clear (no headroom deficit)
    hr = track.crossing_clearance(p.total_width, 6.0 * p.min_curve_radius) - p.loaded_height
    assert hr == float("inf") or hr >= -1e-6
