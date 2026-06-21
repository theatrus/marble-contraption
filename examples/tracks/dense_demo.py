"""Compact, varied, stacked track from a single tabu random walk.

One random walk wanders a fixed grid footprint with variable-length sweeps,
re-crossing its own footprint at lower levels (the "stack"). Recently-visited
cells are tabu so re-crossings stay far apart on the path; the descent is then
solved so every re-crossing clears by the requested headroom. Result: a compact
footprint (one grid) packed with a long, varied, twisting descent — collision-free.

Run:  uv run python examples/tracks/dense_demo.py
"""

from pathlib import Path

from marble_contraption.track import ChannelProfile
from marble_contraption.track.spacefill import (
    RandomWalkConfig,
    generate_stacked_dense,
    track_stats,
)
from marble_contraption.utils.inspect import render


def build(grid=(8, 8), n_steps=200, clearance=6.0, seed=0):
    # The backtracking walk fills reliably at high tabu, giving a gentle ~5° descent;
    # n_steps ~ 3 * grid cells then stacks that to a full ~3-layer footprint.
    p = ChannelProfile(marble_diameter=16.0)
    wc = RandomWalkConfig(grid=grid, profile=p)
    # fluid=False keeps the classic 90° square-grid stacking (the fluid 45° variant
    # is the default now, and is shown by fluid_demo.py).
    track = generate_stacked_dense(wc, n_steps=n_steps, clearance=clearance, seed=seed, fluid=False)
    st = track_stats(track)
    fw, fh = st["footprint_mm"]
    pitch = abs(track.placed[0].exit.grade.pitch_deg)
    headroom = track.crossing_clearance(p.total_width, 3 * wc.cell) - p.loaded_height
    hr = "inf (no re-crossings)" if headroom == float("inf") else f"{headroom:.1f} mm"
    print(f"Compact dense stack: tabu walk on a {grid[0]}x{grid[1]} grid")
    print(f"  pieces:    {st['pieces']}")
    print(f"  footprint: {fw:.0f} x {fh:.0f} mm (one grid — the walk stacks within it)")
    print(f"  descent:   {st['total_drop_mm']:.0f} mm at a solved {pitch:.1f}° pitch")
    print(f"  headroom:  {hr} between re-crossing passes")
    # Collision-free by construction: the descent is solved so every re-crossing
    # clears. Verify with the fast geometric clearance, not the O(n^2) boolean
    # collisions() (which OOMs on a track this long).
    clears = headroom == float("inf") or headroom >= -1e-6
    print(f"  clears:    {'✅' if clears else '⚠️'} (headroom {hr})")
    assert clears and all(a.mates_with(b) for a, b in track.joints())
    return track


def export(track, output_dir="examples/tracks/outputs"):
    from build123d import export_step, export_stl

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    assembly = track.compound()
    export_step(assembly, str(out / "dense_assembly.step"))
    export_stl(assembly, str(out / "dense_assembly.stl"))
    render(track, str(out / "dense_preview.png"), views=("top", "iso", "front"), title="Compact dense stack")
    print(f"  exported:  assembly (STEP+STL) + preview to {out}")


if __name__ == "__main__":
    print("=== Compact dense sweep stack demo ===\n")
    track = build()
    print("\nExporting...")
    export(track)
