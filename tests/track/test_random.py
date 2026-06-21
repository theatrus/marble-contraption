"""Tests for the random descending track generator (seeded self-avoiding walk)."""

import pytest

from marble_contraption.track import primitives
from marble_contraption.track import ChannelProfile, Grade
from marble_contraption.track.spacefill import (
    RandomWalkConfig,
    generate_random,
    random_walk_headings,
    track_stats,
    _MOVES,
)

requires_cad = pytest.mark.skipif(
    not primitives.BUILD123D_AVAILABLE, reason="build123d not installed"
)


# --------------------------------------------------------------------------- #
# Pure walk logic (no CAD)
# --------------------------------------------------------------------------- #
def test_walk_is_reproducible_per_seed():
    a = random_walk_headings(RandomWalkConfig(grid=(6, 6), seed=42))
    b = random_walk_headings(RandomWalkConfig(grid=(6, 6), seed=42))
    assert a == b


def test_different_seeds_give_different_paths():
    paths = {tuple(random_walk_headings(RandomWalkConfig(grid=(6, 6), seed=s))) for s in range(5)}
    assert len(paths) > 1


def test_walk_never_reverses_180():
    # Consecutive edge headings differ by 0 or ±90° (a self-avoiding walk can't
    # reverse into the cell it came from) — required by runs_and_turns.
    h = random_walk_headings(RandomWalkConfig(grid=(6, 6), seed=3))
    assert all((a - b) % 4 != 2 for a, b in zip(h, h[1:]))


def test_walk_connects_fixed_start_and_end():
    cfg = RandomWalkConfig(grid=(6, 6), seed=5, start=(0, 0), end=(5, 5))
    h = random_walk_headings(cfg)
    x, y = cfg.start
    for heading in h:
        dx, dy = _MOVES[heading]
        x, y = x + dx, y + dy
    assert (x, y) == cfg.end


# --------------------------------------------------------------------------- #
# Generated track (needs the CAD backend)
# --------------------------------------------------------------------------- #
@requires_cad
@pytest.mark.parametrize("seed", [1, 7])
def test_random_track_is_collision_free_and_descends(seed):
    p = ChannelProfile(marble_diameter=16.0)
    track = generate_random(RandomWalkConfig(grid=(5, 5), seed=seed,
                                             height_drop=100.0, profile=p))
    st = track_stats(track)
    assert all(a.mates_with(b) for a, b in track.joints())
    assert track.collisions() == []
    assert st["descends_monotonically"]
    assert st["total_drop_mm"] == pytest.approx(100.0, rel=1e-3)
