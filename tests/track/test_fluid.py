"""Tests for the fluid (8-connected, 45°) walk generator."""

import random

import pytest

from marble_contraption.track import primitives
from marble_contraption.track import ChannelProfile, Track
from marble_contraption.track.spacefill import (
    RandomWalkConfig,
    _runs_and_turns_8,
    _backtrack_walk8_headings,
    generate_fluid,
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


@requires_cad
def test_fluid_track_descends_and_clears():
    p = ChannelProfile(marble_diameter=16.0)
    track = generate_fluid(RandomWalkConfig(grid=(7, 7), profile=p), n_steps=45, clearance=6.0, seed=2)
    assert all(a.mates_with(b) for a, b in track.joints())
    assert track_stats(track)["descends_monotonically"]
    # the descent is solved so re-crossings clear (no headroom deficit)
    hr = track.crossing_clearance(p.total_width, 6.0 * p.min_curve_radius) - p.loaded_height
    assert hr == float("inf") or hr >= -1e-6
