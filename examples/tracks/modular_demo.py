"""Milestone 1 demo: modular kit-of-parts track.

Builds a flat ``straight`` and a flat ``curve90`` from the new primitives,
mates them via the interface contract, verifies the joint, and exports each
piece individually plus the assembled track. This is the proof that the new
geometry path holds exactly where the old continuous-loft path breaks on curves.

Run:  uv run python examples/tracks/modular_demo.py
"""

from pathlib import Path

from marble_contraption.track import (
    ChannelProfile,
    Track,
    make_curve,
    make_straight,
)


def build_demo():
    profile = ChannelProfile(marble_diameter=16.0)

    straight = make_straight(profile, length=120.0)
    curve = make_curve(profile, radius=80.0, turn_deg=90.0, hand="L")

    print("Pieces (local frame):")
    for seg in (straight, curve):
        print(f"  {seg.name:10s} entry={seg.entry.position} {seg.entry.heading.name:2s}"
              f"  exit={tuple(round(c, 2) for c in seg.exit.position)} {seg.exit.heading.name}")

    # Assemble: straight -> curve. The Track verifies that each joint mates.
    track = Track(straight).append(curve)

    print("\nAssembled joints (exit <-> entry):")
    for a, b in track.joints():
        ok = a.mates_with(b)
        print(f"  exit {tuple(round(c, 2) for c in a.position)} {a.heading.name}"
              f"  <->  entry {tuple(round(c, 2) for c in b.position)} {b.heading.name}"
              f"   mate={'OK' if ok else 'FAIL'}")

    print(f"\nOpen cursor (next port to build from): "
          f"{tuple(round(c, 2) for c in track.cursor.position)} {track.cursor.heading.name}")

    return straight, curve, track


def export_demo(straight, curve, track, output_dir="examples/tracks/outputs"):
    from build123d import export_step, export_stl

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    files = []
    for seg in (straight, curve):
        stl = out / f"modular_{seg.name}.stl"
        export_stl(seg.solid, str(stl))
        files.append(stl)
        print(f"  exported piece: {stl.name}  (volume {seg.solid.volume / 1000:.1f} cm^3)")

    assembly = track.compound()
    step = out / "modular_assembly.step"
    stl = out / "modular_assembly.stl"
    export_step(assembly, str(step))
    export_stl(assembly, str(stl))
    files.extend([step, stl])
    print(f"  exported assembly: {step.name}, {stl.name}  "
          f"(volume {assembly.volume / 1000:.1f} cm^3)")

    return files


if __name__ == "__main__":
    print("=== Modular kit-of-parts demo (Milestone 1) ===\n")
    straight, curve, track = build_demo()
    print("\nExporting...")
    files = export_demo(straight, curve, track)
    print(f"\nDone: {len(files)} files written.")
