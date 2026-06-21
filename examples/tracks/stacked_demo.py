"""Vertically stacked space-filling track (volume-filling).

Repeats a Moore (closed-loop) space-filling layer N times, each descending one
`layer_spacing = track_height + clearance` so the layers overlay in XY and clear
each other vertically by exactly `clearance`. The marble keeps rolling at one
gentle pitch the whole way down — long track, small footprint, full use of Z.

Run:  uv run python examples/tracks/stacked_demo.py
(builds ~25 graded pieces per layer; a few layers can take a couple of minutes.)
"""

from pathlib import Path

from marble_contraption.track import ChannelProfile
from marble_contraption.track.spacefill import (
    SpaceFillingConfig,
    generate_stacked,
    track_stats,
)
from marble_contraption.utils.inspect import render


def build(order=1, n_layers=3, clearance=8.0, straight=20.0, chamfer=12.0):
    # chamfer>0 rounds each Moore corner into two 45° turns so the stacked track
    # flows; it needs room (straight >= sqrt(2)*chamfer). For the tightest *blocky*
    # stack use straight=0, chamfer=0 (cell = 2R, no wasted gap).
    p = ChannelProfile(marble_diameter=16.0)
    cfg = SpaceFillingConfig(order=order, straight=straight, chamfer=chamfer, profile=p)
    track = generate_stacked(cfg, n_layers=n_layers, clearance=clearance)
    st = track_stats(track)
    fw, fh = st["footprint_mm"]
    print(f"Stacked Moore order {order} x {n_layers} layers (clearance {clearance}mm):")
    print(f"  pieces:    {st['pieces']}")
    print(f"  footprint: {fw:.0f} x {fh:.0f} mm  (one layer — they stack)")
    print(f"  descent:   {st['total_drop_mm']:.1f} mm (monotone={st['descends_monotonically']})")
    print(f"  layer gap: {p.loaded_height:.1f}mm (seated marble) + {clearance:.1f}mm headroom")
    # Collision-free by construction (identical layers clear by the uniform layer
    # spacing); verify via the fast geometric clearance, not the O(n^2) collisions().
    headroom = track.crossing_clearance(p.total_width, 3 * cfg.cell) - p.loaded_height
    clears = headroom == float("inf") or headroom >= -1e-6
    print(f"  clears:    {'✅' if clears else '⚠️'} (headroom {headroom:.1f}mm)")
    assert clears and all(a.mates_with(b) for a, b in track.joints())
    return track


def export(track, output_dir="examples/tracks/outputs"):
    from build123d import export_step, export_stl

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    assembly = track.compound()
    export_step(assembly, str(out / "stacked_assembly.step"))
    export_stl(assembly, str(out / "stacked_assembly.stl"))
    render(track, str(out / "stacked_preview.png"),
           views=("top", "iso", "front"), title="Stacked Moore")
    print(f"  exported:  assembly (STEP+STL) + preview to {out}")


if __name__ == "__main__":
    print("=== Vertically stacked space-filling demo ===\n")
    track = build()  # chamfered (flowing) Moore, 8mm headroom above the seated marble
    print("\nExporting...")
    export(track)
