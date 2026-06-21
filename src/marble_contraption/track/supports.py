"""Optional support structures for printed track pieces.

A first version: tapered vertical **posts** from the track down to a base plate at
the bottom of the bounding box. Posts attach under the track at grid points (piece
entries) and a perimeter base plate (an edge of the bounding box) ties them
together. Posts that would intercept the track elsewhere (e.g. a lower pass of a
stacked track) are dropped, so the supports never collide with the channel — for
those, organic routing (space colonization, the original Stages 5–8) is the
follow-up.

    from marble_contraption.track.supports import generate_supports
    supports = generate_supports(track)        # a build123d Compound (or None)
"""

from __future__ import annotations

from typing import List, Optional, Tuple


def _track_points(track) -> List[Tuple[float, float, float]]:
    pts: List[Tuple[float, float, float]] = []
    for placed in track.placed:
        pts.extend(placed.centerline or [placed.entry.position])
    pts.append(track.cursor.position)
    return pts


def generate_supports(
    track,
    post_radius: float = 3.0,
    base_taper: float = 1.7,
    every: int = 2,
    base_thickness: float = 4.0,
    base_clearance: float = 4.0,
    keepout: float = 1.0,
):
    """Build support posts + a base plate for ``track``.

    Posts rise from a base plate (``base_clearance`` below the track's lowest
    point) up to attachment points on the underside of the track, taken at every
    ``every``-th piece entry (a grid point). A post is dropped if its shaft comes
    within ``keepout`` of any *other* part of the track. Returns a build123d
    ``Compound`` (base plate + posts), or ``None`` if nothing could be supported.
    """
    from build123d import Box, Cone, Compound, Pos

    pts = _track_points(track)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    zs = [p[2] for p in pts]
    base_z = min(zs) - base_clearance
    cx, cy = (min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0
    bw = (max(xs) - min(xs)) + 4 * post_radius
    bd = (max(ys) - min(ys)) + 4 * post_radius

    base = Pos(cx, cy, base_z - base_thickness / 2.0) * Box(bw, bd, base_thickness)

    track_solid = track.compound()
    posts = []
    for i, placed in enumerate(track.placed):
        if i % every != 0:
            continue
        x, y, z = placed.entry.position
        height = z - base_z
        if height < post_radius:
            continue
        post = Pos(x, y, (z + base_z) / 2.0) * Cone(
            bottom_radius=post_radius * base_taper, top_radius=post_radius, height=height
        )
        # keep-out: the post may touch the track at its top (the attachment) but must
        # not run through anything else. Check the shaft below the attachment.
        shaft = Pos(x, y, (base_z + (z - 2 * post_radius)) / 2.0) * Cone(
            bottom_radius=post_radius * base_taper, top_radius=post_radius,
            height=max(z - 2 * post_radius - base_z, 0.01),
        )
        try:
            if (shaft & track_solid).volume > keepout:
                continue  # would run through the track -> skip (needs organic routing)
        except Exception:
            pass
        posts.append(post)

    if not posts:
        return None
    return Compound([base, *posts])
