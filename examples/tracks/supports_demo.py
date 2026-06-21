"""Track + optional support structures.

Generates a (single-layer) track and a first-pass support structure: tapered posts
from a base plate up to grid points under the track. Posts that would run through
the track are dropped. Exports the track and supports together.

Run:  uv run python examples/tracks/supports_demo.py
"""

from pathlib import Path

from marble_contraption.track import ChannelProfile, Grade
from marble_contraption.track.spacefill import SpaceFillingConfig, generate_hilbert, track_stats
from marble_contraption.track.supports import generate_supports
from marble_contraption.utils.inspect import render


def build():
    p = ChannelProfile(marble_diameter=16.0)
    track = generate_hilbert(SpaceFillingConfig(order=2, straight=0.0, grade=Grade.DOWN_SMALL, profile=p))
    supports = generate_supports(track, post_radius=3.0, every=2)
    st = track_stats(track)
    print(f"Track: {st['pieces']} pieces, {st['footprint_mm'][0]:.0f}x{st['footprint_mm'][1]:.0f} mm")
    print(f"Supports: {'generated ✅' if supports is not None else 'none'} (posts to a base plate)")
    return track, supports


def export(track, supports, output_dir="examples/tracks/outputs"):
    from build123d import Compound, export_step, export_stl

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    parts = [track.compound()] + ([supports] if supports is not None else [])
    combined = Compound(parts)
    export_step(combined, str(out / "supports_assembly.step"))
    export_stl(combined, str(out / "supports_assembly.stl"))
    render(combined, str(out / "supports_preview.png"), views=("iso", "front"), title="Track + supports")
    print(f"  exported:  track + supports (STEP+STL) + preview to {out}")


if __name__ == "__main__":
    print("=== Track + supports demo ===\n")
    track, supports = build()
    print("\nExporting...")
    export(track, supports)
