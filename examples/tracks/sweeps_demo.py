"""Long organic descending track — variable sweeps + twists.

Stacks a *different* seeded random loop per layer (variable-length sweeps) and
twists between layers, with the descent solved so every crossing clears. Unlike
the compact `varied`/`stacked` demos, the random layers wander, so this produces a
long, sprawling, organic descent rather than a tight stack.

Run:  uv run python examples/tracks/sweeps_demo.py
"""

from pathlib import Path

from marble_contraption.track import ChannelProfile
from marble_contraption.track.spacefill import (
    RandomWalkConfig,
    generate_stacked_random,
    track_stats,
)
from marble_contraption.utils.inspect import render


def build(grid=(5, 5), n_layers=3, clearance=6.0, vary_turn=90.0, seed0=10):
    p = ChannelProfile(marble_diameter=16.0)
    wc = RandomWalkConfig(grid=grid, profile=p)
    track = generate_stacked_random(wc, n_layers=n_layers, clearance=clearance,
                                    vary_turn=vary_turn, seed0=seed0)
    st = track_stats(track)
    fw, fh = st["footprint_mm"]
    pitch = abs(track.placed[0].exit.grade.pitch_deg)
    print(f"Sweeps + twists: {n_layers} random loops on a {grid[0]}x{grid[1]} grid")
    print(f"  pieces:    {st['pieces']}")
    print(f"  footprint: {fw:.0f} x {fh:.0f} mm (wanders — not a compact stack)")
    print(f"  descent:   {st['total_drop_mm']:.0f} mm at a {pitch:.1f}° pitch")
    hits = track.collisions()
    print(f"  collisions:{' none ✅' if not hits else f' {len(hits)} ⚠️'}")
    assert not hits and all(a.mates_with(b) for a, b in track.joints())
    return track


def export(track, output_dir="examples/tracks/outputs"):
    from build123d import export_step, export_stl

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    assembly = track.compound()
    export_step(assembly, str(out / "sweeps_assembly.step"))
    export_stl(assembly, str(out / "sweeps_assembly.stl"))
    render(track, str(out / "sweeps_preview.png"), views=("top", "iso", "front"), title="Sweeps + twists")
    print(f"  exported:  assembly (STEP+STL) + preview to {out}")


if __name__ == "__main__":
    print("=== Long sweeps + twists demo ===\n")
    track = build()
    print("\nExporting...")
    export(track)
