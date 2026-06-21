"""Sloped Gosper (flowsnake) space-filling track.

A hexagonal space-filling curve (60° turns) routed on the hex rail, with every
piece descending at a fixed grade (or solved to a target height drop). Demonstrates
that the framework handles non-90° turns via the value-object Heading.

Run:  uv run python examples/tracks/gosper_demo.py
(order 2 builds ~80 pieces and can take a couple of minutes.)
"""

from pathlib import Path

from marble_contraption.track import ChannelProfile, Grade
from marble_contraption.track.spacefill import GosperConfig, generate_gosper, track_stats
from marble_contraption.utils.inspect import render


def build(order=2, height_drop=200.0):
    cfg = GosperConfig(
        order=order,
        height_drop=height_drop,   # solve the grade to descend exactly this much
        profile=ChannelProfile(marble_diameter=16.0),
    )
    track = generate_gosper(cfg)
    st = track_stats(track)
    fw, fh = st["footprint_mm"]
    print(f"Gosper order {order}:")
    print(f"  pieces:    {st['pieces']}")
    print(f"  footprint: {fw:.0f} x {fh:.0f} mm")
    print(f"  descent:   {st['total_drop_mm']:.1f} mm (target {height_drop:.0f}, "
          f"monotone={st['descends_monotonically']})")
    hits = track.collisions()
    print(f"  collisions:{' none ✅' if not hits else f' {len(hits)} ⚠️'}")
    assert not hits and all(a.mates_with(b) for a, b in track.joints())
    return track


def export(track, output_dir="examples/tracks/outputs"):
    from build123d import export_step, export_stl

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    for ps in track.placed:
        export_stl(ps.solid, str(out / f"gosper_{ps.segment.name}.stl"))
    assembly = track.compound()
    export_step(assembly, str(out / "gosper_assembly.step"))
    export_stl(assembly, str(out / "gosper_assembly.stl"))
    render(track, str(out / "gosper_preview.png"), views=("top", "iso"), title="Gosper")
    print(f"  exported:  {len(track.placed)} pieces + assembly + preview to {out}")


if __name__ == "__main__":
    print("=== Sloped Gosper (flowsnake) demo ===\n")
    track = build(order=2, height_drop=200.0)
    print("\nExporting...")
    export(track)
