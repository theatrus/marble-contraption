"""Visual + numeric inspection helpers for track geometry.

Avoids re-writing the export-to-STL + trimesh + matplotlib boilerplate every time
you want to eyeball a solid, a Segment, or an assembled Track.

    from marble_contraption.utils.inspect import render, stats

    render(track, "/tmp/look.png")                  # multi-view PNG, pieces auto-coloured
    render(segment.solid, "/tmp/piece.png", views=("top",))
    render([seg_a, seg_b], "/tmp/two.png")          # list -> distinct colours per item
    print(stats(segment))                           # watertight / euler / volume / bounds

Accepts a build123d solid/Compound, a Segment, a Track, an STL path, a trimesh
mesh, or a list mixing any of those. Heavy deps (build123d, trimesh, matplotlib)
are imported lazily so importing this module stays cheap.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import List, Tuple

# Named camera angles as (elevation, azimuth) for matplotlib's view_init.
VIEWS = {
    "top": (90, -90),
    "bottom": (-90, -90),
    "iso": (25, -60),
    "front": (0, -90),
    "side": (0, 0),
    "back": (0, 90),
}

_PALETTE = [
    "#d05050", "#50a050", "#5070d0", "#d0a050",
    "#a050d0", "#50b0b0", "#b0b050", "#d05090",
]


def _export_mesh(solid):
    import trimesh
    from build123d import export_stl

    f = tempfile.mktemp(suffix=".stl")
    try:
        export_stl(solid, f)
        return trimesh.load(f, process=True)  # process=True merges STL's duplicate verts
    finally:
        if os.path.exists(f):
            os.remove(f)


def as_meshes(obj) -> List[Tuple[object, str]]:
    """Normalise any supported input to a list of ``(trimesh.Trimesh, label)``."""
    import trimesh

    if isinstance(obj, (list, tuple)):
        out: List[Tuple[object, str]] = []
        for item in obj:
            out.extend(as_meshes(item))
        return out
    if isinstance(obj, (str, Path)):
        return [(trimesh.load(str(obj), process=True), Path(obj).name)]
    if isinstance(obj, trimesh.Trimesh):
        return [(obj, "mesh")]
    if hasattr(obj, "placed"):  # Track
        return [(_export_mesh(ps.solid), getattr(ps.segment, "name", f"p{i}"))
                for i, ps in enumerate(obj.placed)]
    if hasattr(obj, "solid") and hasattr(obj, "entry"):  # Segment
        return [(_export_mesh(obj.solid), getattr(obj, "name", "segment"))]
    return [(_export_mesh(obj), "solid")]  # assume a build123d solid/Compound


def render(
    obj,
    out_path,
    views=("top", "iso"),
    colors=None,
    title=None,
    show_edges=True,
    dpi=140,
    figsize_per=6.0,
):
    """Render ``obj`` to a multi-view PNG and return the path.

    ``views`` is any mix of names from :data:`VIEWS` or explicit ``(elev, azim)``
    tuples. Multiple pieces (Track/list) get distinct colours so joints and
    overlaps are visible.
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    meshes = as_meshes(obj)
    if not meshes:
        raise ValueError("nothing to render")
    view_list = [views] if isinstance(views, str) else list(views)
    palette = colors or _PALETTE

    bounds = np.vstack([m.bounds for m, _ in meshes])
    lo, hi = bounds.min(0), bounds.max(0)
    span = [max(hi[k] - lo[k], 1.0) for k in range(3)]

    fig = plt.figure(figsize=(figsize_per * len(view_list), figsize_per))
    for i, v in enumerate(view_list):
        elev, azim = VIEWS[v] if isinstance(v, str) else v
        ax = fig.add_subplot(1, len(view_list), i + 1, projection="3d")
        for j, (m, _) in enumerate(meshes):
            ax.add_collection3d(Poly3DCollection(
                m.triangles,
                facecolor=palette[j % len(palette)],
                edgecolor="#111111" if show_edges else "none",
                linewidth=0.15,
            ))
        ax.set_xlim(lo[0], hi[0])
        ax.set_ylim(lo[1], hi[1])
        ax.set_zlim(lo[2], hi[2])
        try:
            ax.set_box_aspect(span)
        except Exception:
            pass
        ax.view_init(elev=elev, azim=azim)
        ax.set_axis_off()
        label = v if isinstance(v, str) else f"{v}"
        ax.set_title(f"{title + ' · ' if title else ''}{label}")

    fig.tight_layout()
    fig.savefig(out_path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    return out_path


def stats(obj) -> List[dict]:
    """Per-mesh watertightness / euler / volume / bounding-box, for quick checks."""
    rows = []
    for m, name in as_meshes(obj):
        rows.append({
            "name": name,
            "watertight": bool(m.is_watertight),
            "euler": int(m.euler_number),
            "winding_consistent": bool(m.is_winding_consistent),
            "volume_cm3": round(float(m.volume) / 1000.0, 2),
            "bodies": int(m.body_count),
            "size_mm": tuple(round(float(x), 1) for x in (m.bounds[1] - m.bounds[0])),
        })
    return rows
