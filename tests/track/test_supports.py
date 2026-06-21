"""Tests for the (first-pass) support-structure generator."""

import pytest

from marble_contraption.track import primitives
from marble_contraption.track import ChannelProfile, Track, make_curve, make_straight
from marble_contraption.track.supports import generate_supports, _track_points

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
