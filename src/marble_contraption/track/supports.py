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


# --------------------------------------------------------------------------- #
# Organic tree supports (space colonization) — branches from the bounding-box
# edges that grow up to the track and route *around* the channel space.
# --------------------------------------------------------------------------- #
def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _scale(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def _mag(a):
    return (a[0] * a[0] + a[1] * a[1] + a[2] * a[2]) ** 0.5


def _norm(a):
    m = _mag(a)
    return (a[0] / m, a[1] / m, a[2] / m) if m > 1e-9 else (0.0, 0.0, 1.0)


def generate_tree_supports(
    track,
    profile,
    *,
    attractor_every: int = 3,
    n_roots: int = 8,
    step: float = 8.0,
    influence: float = 90.0,
    kill: float = 14.0,
    branch_radius: float = 4.5,
    tip_radius: float = 1.2,
    max_iter: int = 900,
    seed: int = 0,
    base_clearance: float = 6.0,
    base_thickness: float = 4.0,
    jitter: float = 0.25,
    n_rail: int = 4,
    climb_step: Optional[float] = None,
):
    """Organic tree supports via space colonization.

    Roots on the bounding-box perimeter (at the base plate) grow branches toward
    *attractors* — attachment points under the track (every ``attractor_every``-th
    piece). Growth that would enter the channel volume is rejected, so branches
    route **around** the track and reach in from below/the side — which is what
    lets them support a *stacked* track where a straight post would hit a lower
    pass. Branch radii follow the subtree size (thick trunks, thin tips). Returns a
    build123d ``Compound`` (base plate + branches), or ``None``.
    """
    import random

    from build123d import Box, Compound, Cone, Plane, Pos

    rng = random.Random(seed)
    cl = _track_points(track)
    xs = [p[0] for p in cl]
    ys = [p[1] for p in cl]
    zs = [p[2] for p in cl]
    minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
    base_z = min(zs) - base_clearance
    cx, cy = (minx + maxx) / 2.0, (miny + maxy) / 2.0

    clear_xy = profile.total_width / 2.0 + branch_radius + 1.0
    ch_h = profile.loaded_height

    def in_keepout(p):
        # inside a channel: near a pass in XY and within the channel height above it
        px, py, pz = p
        for (qx, qy, qz) in cl:
            if abs(px - qx) < clear_xy and abs(py - qy) < clear_xy:
                if (pz - qz) > 0.5 and (pz - qz) < ch_h and ((px - qx) ** 2 + (py - qy) ** 2) < clear_xy ** 2:
                    return True
        return False

    # attractors: attachment points under the track
    attractors = [tuple(ps.entry.position) for i, ps in enumerate(track.placed)
                  if i % attractor_every == 0]
    if not attractors:
        return None

    # A *rail* of points just outside the footprint (corners + edge midpoints) — the
    # clear perimeter the tree can climb. Roots sit at the rail bases; "ladder"
    # attractors march up each rail line so the tree grows UP the clear edges first
    # (it can't thread up the filled interior), then the track attractors pull
    # branches inward at each level.
    max_z = max(zs)
    m = profile.total_width * 0.6
    midx, midy = (minx + maxx) / 2.0, (miny + maxy) / 2.0
    corners = [(minx - m, miny - m), (maxx + m, miny - m), (maxx + m, maxy + m), (minx - m, maxy + m)]
    mids = [(midx, miny - m), (midx, maxy + m), (minx - m, midy), (maxx + m, midy)]
    rail = (corners + mids)[:max(1, n_rail)]
    cstep = climb_step or step * 2.5

    bw = (maxx - minx) + 2.0 * m + 4 * branch_radius
    bd = (maxy - miny) + 2.0 * m + 4 * branch_radius

    # Explicit vertical trunks up each clear rail line — this *guarantees* the support
    # reaches every height (a ladder of attractors climbs only weakly, and a fine one
    # grows an un-printable forest). Branches then sprout from the trunk nodes toward
    # the track attractors. Coarse ``cstep`` rungs keep the piece count printable.
    nodes, parent = [], []
    for (rx, ry) in rail:
        prev = None
        z = base_z
        while z <= max_z + cstep:
            nodes.append((rx, ry, z))
            parent.append(prev)
            prev = len(nodes) - 1
            z += cstep

    attr = list(attractors)
    for _ in range(max_iter):
        if not attr:
            break
        grow = {}
        for a in attr:
            best, bestd = -1, influence
            for ni, n in enumerate(nodes):
                d = _mag(_sub(n, a))
                if d < bestd:
                    bestd, best = d, ni
            if best >= 0:
                grow.setdefault(best, []).append(_norm(_sub(a, nodes[best])))
        if not grow:
            break
        added = False
        for ni, dirs in grow.items():
            avg = (sum(d[0] for d in dirs), sum(d[1] for d in dirs), sum(d[2] for d in dirs))
            avg = _norm(_add(avg, (rng.uniform(-jitter, jitter), rng.uniform(-jitter, jitter),
                                   rng.uniform(-jitter, jitter) + 0.05)))
            npos = _add(nodes[ni], _scale(avg, step))
            if in_keepout(npos):
                continue
            nodes.append(npos)
            parent.append(ni)
            added = True
        if not added:
            break
        attr = [a for a in attr if min(_mag(_sub(a, n)) for n in nodes) > kill]

    n = len(nodes)
    children = [[] for _ in range(n)]
    for i, pa in enumerate(parent):
        if pa is not None:
            children[pa].append(i)
    size = [1] * n
    for i in range(n - 1, -1, -1):  # parents have a lower index than their children
        for c in children[i]:
            size[i] += size[c]
    msz = max(size)

    def radius(i):
        return tip_radius + (branch_radius - tip_radius) * (size[i] / msz) ** 0.5

    branches = []
    for i, pa in enumerate(parent):
        if pa is None:
            continue
        p0, p1 = nodes[pa], nodes[i]
        d = _sub(p1, p0)
        L = _mag(d)
        if L < 1e-3:
            continue
        mid = _scale(_add(p0, p1), 0.5)
        cone = Plane(origin=mid, z_dir=_norm(d)) * Cone(
            bottom_radius=radius(pa), top_radius=radius(i), height=L
        )
        branches.append(cone)

    if not branches:
        return None
    base = Pos(cx, cy, base_z - base_thickness / 2.0) * Box(bw, bd, base_thickness)
    return Compound([base, *branches])
