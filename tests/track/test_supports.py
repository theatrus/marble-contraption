"""Tests for the (first-pass) support-structure generator."""

import pytest

from marble_contraption.track import primitives
from marble_contraption.track import ChannelProfile, Grade, Track, make_curve, make_straight
from marble_contraption.track.spacefill import SpaceFillingConfig, generate_hilbert, generate_stacked
from marble_contraption.track.supports import (
    generate_supports,
    generate_tree_supports,
    _track_points,
)

requires_cad = pytest.mark.skipif(
    not primitives.BUILD123D_AVAILABLE, reason="build123d not installed"
)


@requires_cad
def test_supports_generated_above_a_base():
    # A short L-track (straight + curve + straight) should get posts on a base plate.
    p = ChannelProfile(marble_diameter=16.0)
    track = Track(make_straight(p, 80.0, name="s0")).extend([
        make_curve(p, 40.0, 90.0, "L", name="c"),
        make_straight(p, 80.0, name="s1"),
    ])
    supports = generate_supports(track, post_radius=3.0, every=1)
    assert supports is not None
    # the support structure sits below the track's lowest point
    base_z = min(pt[2] for pt in _track_points(track))
    assert supports.bounding_box().min.Z <= base_z + 1e-6
    assert supports.volume > 0


@requires_cad
def test_tree_supports_grow_from_base_to_track():
    # Space-colonization branches grow from the base up to a descending track.
    p = ChannelProfile(marble_diameter=16.0)
    track = generate_hilbert(SpaceFillingConfig(order=1, straight=0.0,
                                                grade=Grade.DOWN_SMALL, profile=p))
    tree = generate_tree_supports(track, p, seed=0, n_roots=4)
    assert tree is not None
    assert tree.volume > 0
    # rooted below the track's lowest point (on the base plate)
    assert tree.bounding_box().min.Z < min(pt[2] for pt in _track_points(track))


@requires_cad
def test_tree_supports_climb_a_tall_stack():
    # the perimeter ladder lets the tree climb a multi-layer stack (where a tree
    # growing only from the base stalled near the bottom).
    p = ChannelProfile(marble_diameter=16.0)
    track = generate_stacked(SpaceFillingConfig(order=1, straight=0.0, profile=p),
                             n_layers=3, clearance=8.0)
    tree = generate_tree_supports(track, p, seed=1)
    assert tree is not None
    zs = [pt[2] for pt in _track_points(track)]
    bot, top = min(zs), max(zs)
    # reaches at least 70% of the way up the stack
    assert tree.bounding_box().max.Z >= bot + 0.7 * (top - bot)
