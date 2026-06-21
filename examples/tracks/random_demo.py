"""Random descending track on the grid (seeded, fixed start/end).

A seeded self-avoiding walk wanders from a fixed start cell to a fixed end cell —
different per seed — then descends along it at a target height drop. By default the
walk is **8-connected** (`fluid=True`), so it flows with 45°/90° turns instead of a
rigid 90° grid; diagonal X-crossings are forbidden so it stays planar and never
overlaps itself (collision-free). Set `fluid=False` for the classic 90°-only walk.

Run:  uv run python examples/tracks/random_demo.py
"""

from pathlib import Path

from marble_contraption.track import ChannelProfile
from marble_contraption.track.spacefill import (
    RandomWalkConfig,
    generate_random,
    track_stats,
)
from marble_contraption.utils.inspect import render


def build(seed=7, grid=(6, 6), height_drop=150.0):
    p = ChannelProfile(marble_diameter=16.0)
    cfg = RandomWalkConfig(grid=grid, seed=seed, height_drop=height_drop, profile=p)
    track = generate_random(cfg)
    st = track_stats(track)
    fw, fh = st["footprint_mm"]
    print(f"Random descending track (seed {seed}, grid {grid[0]}x{grid[1]}):")
    print(f"  start/end: {cfg.start} -> {cfg.end} (fixed cells)")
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
    assembly = track.compound()
    export_step(assembly, str(out / "random_assembly.step"))
    export_stl(assembly, str(out / "random_assembly.stl"))
    render(track, str(out / "random_preview.png"), views=("top", "iso"), title="Random descending")
    print(f"  exported:  assembly (STEP+STL) + preview to {out}")


if __name__ == "__main__":
    print("=== Random descending track demo ===\n")
    track = build(seed=7, grid=(6, 6), height_drop=150.0)
    print("\nExporting...")
    export(track)
