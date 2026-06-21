"""Fluid descending track — 45°/90° turns instead of a rigid 90° grid.

Every other space-filling generator moves on a 4-connected square grid, so the
only turn it can make is 90° and the track looks blocky. `generate_fluid` walks an
**8-connected** grid (45° headings) with a backtracking DFS, so the path flows
diagonally with gentle 45° bends. Like the dense stack it re-crosses its footprint
and the descent is solved so every crossing clears.

Run:  uv run python examples/tracks/fluid_demo.py
"""

from pathlib import Path

from marble_contraption.track import ChannelProfile
from marble_contraption.track.spacefill import RandomWalkConfig, generate_fluid, track_stats
from marble_contraption.utils.inspect import render


def build(grid=(7, 7), n_steps=60, clearance=6.0, seed=2):
    p = ChannelProfile(marble_diameter=16.0)
    wc = RandomWalkConfig(grid=grid, profile=p)
    track = generate_fluid(wc, n_steps=n_steps, clearance=clearance, seed=seed)
    st = track_stats(track)
    fw, fh = st["footprint_mm"]
    pitch = abs(track.placed[0].exit.grade.pitch_deg)
    headroom = track.crossing_clearance(p.total_width, 6.0 * wc.radius) - p.loaded_height
    hr = "inf (no re-crossings)" if headroom == float("inf") else f"{headroom:.1f} mm"
    print(f"Fluid walk: 8-connected (45°) backtracking walk on a {grid[0]}x{grid[1]} grid")
    print(f"  pieces:    {st['pieces']}")
    print(f"  footprint: {fw:.0f} x {fh:.0f} mm")
    print(f"  descent:   {st['total_drop_mm']:.0f} mm at a solved {pitch:.1f}° pitch")
    print(f"  headroom:  {hr} between re-crossing passes")
    clears = headroom == float("inf") or headroom >= -1e-6
    print(f"  clears:    {'✅' if clears else '⚠️'} (headroom {hr})")
    assert clears and all(a.mates_with(b) for a, b in track.joints())
    return track


def export(track, output_dir="examples/tracks/outputs"):
    from build123d import export_step, export_stl

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    assembly = track.compound()
    export_step(assembly, str(out / "fluid_assembly.step"))
    export_stl(assembly, str(out / "fluid_assembly.stl"))
    render(track, str(out / "fluid_preview.png"), views=("top", "iso", "front"), title="Fluid walk (45°/90°)")
    print(f"  exported:  assembly (STEP+STL) + preview to {out}")


if __name__ == "__main__":
    print("=== Fluid walk demo ===\n")
    track = build()
    print("\nExporting...")
    export(track)
