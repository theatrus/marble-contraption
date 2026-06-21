"""Varied vertically-stacked track (rotated layers + solved clearance).

Like stacked_demo, but each layer is rotated from the last, so the layers differ
instead of being identical copies. Because varying breaks the free uniform
clearance of identical stacking, the generator builds the layout flat, finds the
tightest crossing, and solves the descent so even that crossing clears by the
requested headroom.

Run:  uv run python examples/tracks/varied_demo.py
"""

from pathlib import Path

from marble_contraption.track import ChannelProfile
from marble_contraption.track.spacefill import (
    SpaceFillingConfig,
    generate_stacked_varied,
    track_stats,
)
from marble_contraption.utils.inspect import render


def build(order=1, n_layers=3, clearance=6.0, vary_turn=90.0, straight=20.0, chamfer=12.0):
    p = ChannelProfile(marble_diameter=16.0)
    # chamfer>0 -> the rotated Moore layers flow with 45° turns (needs straight room).
    cfg = SpaceFillingConfig(order=order, straight=straight, chamfer=chamfer, profile=p)
    track = generate_stacked_varied(cfg, n_layers=n_layers, clearance=clearance, vary_turn=vary_turn)
    st = track_stats(track)
    fw, fh = st["footprint_mm"]
    pitch = abs(track.placed[0].exit.grade.pitch_deg)
    headroom = track.crossing_clearance(p.total_width, 3 * cfg.cell) - p.loaded_height
    print(f"Varied stack: Moore order {order} x {n_layers} layers, {vary_turn:.0f}° rotation/layer")
    print(f"  pieces:    {st['pieces']}")
    print(f"  footprint: {fw:.0f} x {fh:.0f} mm")
    print(f"  descent:   {st['total_drop_mm']:.0f} mm at a solved {pitch:.1f}° pitch")
    print(f"  headroom:  {headroom:.1f} mm between crossing passes (target {clearance:.0f})")
    # collision-free by construction (the pitch is solved so every crossing clears);
    # verify via crossing_clearance, not the O(n^2) collisions().
    clears = headroom == float("inf") or headroom >= -1e-6
    print(f"  clears:    {'✅' if clears else '⚠️'}")
    assert clears and all(a.mates_with(b) for a, b in track.joints())
    return track


def export(track, output_dir="examples/tracks/outputs"):
    from build123d import export_step, export_stl

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    assembly = track.compound()
    export_step(assembly, str(out / "varied_assembly.step"))
    export_stl(assembly, str(out / "varied_assembly.stl"))
    render(track, str(out / "varied_preview.png"), views=("top", "iso", "front"), title="Varied stack")
    print(f"  exported:  assembly (STEP+STL) + preview to {out}")


if __name__ == "__main__":
    print("=== Varied stacked track demo ===\n")
    track = build()
    print("\nExporting...")
    export(track)
