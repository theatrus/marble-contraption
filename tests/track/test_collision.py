"""Tests for the 3D collision pass (the chosen float-mating safety net)."""

import pytest

from marble_contraption.track import primitives
from marble_contraption.track import (
    ChannelProfile,
    Track,
    make_curve,
    make_straight,
    solids_overlap,
)

requires_cad = pytest.mark.skipif(
    not primitives.BUILD123D_AVAILABLE, reason="build123d not installed"
)


@requires_cad
def test_solids_overlap_predicate():
    from build123d import Box, Pos

    a = Box(10, 10, 10)
    overlapping = Pos(5, 0, 0) * Box(10, 10, 10)   # 5mm of overlap in X
    touching = Pos(10, 0, 0) * Box(10, 10, 10)     # share a face only
    disjoint = Pos(50, 0, 0) * Box(10, 10, 10)     # far apart

    assert solids_overlap(a, overlapping) == pytest.approx(500.0, rel=1e-3)
    assert solids_overlap(a, touching) < 1.0       # shared face ~ 0 volume
    assert solids_overlap(a, disjoint) == 0.0      # AABB-rejected


@requires_cad
def test_serpentine_has_no_collisions():
    p = ChannelProfile(marble_diameter=16.0)
    r = 80.0
    track = Track(make_straight(p, 100.0, name="s0")).extend([
        make_curve(p, r, 90.0, "L", name="cL"),
        make_straight(p, 100.0, name="s1"),
        make_curve(p, r, 90.0, "R", name="cR"),
        make_straight(p, 100.0, name="s2"),
    ])
    # Every joint mates and nothing folds back onto anything else.
    assert all(a.mates_with(b) for a, b in track.joints())
    assert track.collisions() == []


@requires_cad
def test_collision_detected_when_track_loops_and_retraces():
    # A full 360° loop (four left turns) returns the cursor to the start heading
    # East; a final straight then retraces the very first straight, guaranteeing a
    # large self-overlap. (A simple U-turn at min radius only *touches*, so it
    # would not collide — that minimum is exactly what prevents it.)
    p = ChannelProfile(marble_diameter=16.0)
    r = p.total_width / 2.0
    track = Track(make_straight(p, 300.0, name="s0")).extend([
        make_curve(p, r, 90.0, "L", name="c1"),
        make_straight(p, 100.0, name="s1"),
        make_curve(p, r, 90.0, "L", name="c2"),
        make_straight(p, 300.0, name="s2"),
        make_curve(p, r, 90.0, "L", name="c3"),
        make_straight(p, 100.0, name="s3"),
        make_curve(p, r, 90.0, "L", name="c4"),  # back to heading East near origin
        make_straight(p, 300.0, name="s4"),       # retraces s0 -> overlap
    ])
    hits = track.collisions()
    assert hits, "expected the retracing leg to collide with the first leg"
