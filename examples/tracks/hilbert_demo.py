"""Sloped Hilbert space-filling track (M2.3).

Packs a long descending marble run into a compact footprint: a Hilbert curve
routes in plan while every piece descends at a fixed grade, so the marble always
rolls downhill and space-adjacent passes are separated both horizontally (one
grid cell) and vertically (the accumulating descent).

Run:  uv run python examples/tracks/hilbert_demo.py
"""

from pathlib import Path

from marble_contraption.track import ChannelProfile, Grade
from marble_contraption.track.spacefill import (
    SpaceFillingConfig,
    generate_hilbert,
    track_stats,
)


def build(order=2, grade=Grade.DOWN_SMALL, straight=20.0, chamfer=12.0):
    cfg = SpaceFillingConfig(
        order=order,
        # radius defaults to profile.min_curve_radius (a clean, non-pinching turn).
        # chamfer>0 rounds each 90° corner into two 45° turns + a diagonal so the
        # Hilbert flows instead of reading as a blocky grid; it needs room
        # (straight ≥ √2·chamfer). For the tightest *blocky* layout use
        # straight=0, chamfer=0 (cell = 2R, no wasted gap).
        straight=straight,
        chamfer=chamfer,
        grade=grade,
        profile=ChannelProfile(marble_diameter=16.0),
    )
    track = generate_hilbert(cfg)
    st = track_stats(track)
    fw, fh = st["footprint_mm"]
    style = f"chamfered/{chamfer:.0f}mm" if chamfer else "blocky"
    print(f"Hilbert order {order}, grade {grade.name} ({style}):")
    print(f"  pieces:    {st['pieces']}")
    print(f"  footprint: {fw:.0f} x {fh:.0f} mm")
    print(f"  descent:   {st['total_drop_mm']:.1f} mm (monotone={st['descends_monotonically']})")

    bad = [(a, b) for a, b in track.joints() if not a.mates_with(b)]
    hits = track.collisions()
    print(f"  joints:    {len(track.joints())} ({len(bad)} bad)")
    print(f"  collisions:{' none ✅' if not hits else f' {len(hits)} ⚠️'}")
    assert not bad and not hits
    return track


def export(track, output_dir="examples/tracks/outputs"):
    from build123d import export_step, export_stl

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    for ps in track.placed:
        export_stl(ps.solid, str(out / f"hilbert_{ps.segment.name}.stl"))
    export_step(track.compound(), str(out / "hilbert_assembly.step"))
    export_stl(track.compound(), str(out / "hilbert_assembly.stl"))
    from marble_contraption.utils.inspect import render
    render(track, str(out / "hilbert_preview.png"), views=("top", "iso"), title="Hilbert")
    print(f"  exported:  {len(track.placed)} pieces + assembly + preview to {out}")


if __name__ == "__main__":
    print("=== Sloped Hilbert space-filling demo ===\n")
    track = build(order=2, grade=Grade.DOWN_SMALL)
    print("\nExporting...")
    export(track)
