"""Modular serpentine: the case the old continuous-loft pipeline could not build.

A serpentine is just a composition of clean arc primitives — no global spline,
no twisting loft, no min-radius collapse. Each piece is an independent watertight
solid; ports guarantee exact mating; a 3D collision pass confirms the track does
not fold back onto itself.

Run:  uv run python examples/tracks/modular_serpentine.py
"""

from pathlib import Path

from marble_contraption.track import (
    ChannelProfile,
    Track,
    make_curve,
    make_straight,
)


def build_serpentine():
    profile = ChannelProfile(marble_diameter=16.0)
    r = 80.0

    # straight · curve90L · straight · curve90R · straight  -> one S-bend.
    pieces = [
        make_straight(profile, length=100.0, name="s0"),
        make_curve(profile, radius=r, turn_deg=90.0, hand="L", name="cL"),
        make_straight(profile, length=100.0, name="s1"),
        make_curve(profile, radius=r, turn_deg=90.0, hand="R", name="cR"),
        make_straight(profile, length=100.0, name="s2"),
    ]

    track = Track(pieces[0]).extend(pieces[1:])

    print("Assembled serpentine:")
    for p in track.placed:
        print(f"  {p.segment.name:4s} entry={tuple(round(c, 1) for c in p.entry.position)} "
              f"{p.entry.heading.name:2s}  exit={tuple(round(c, 1) for c in p.exit.position)} "
              f"{p.exit.heading.name}")

    bad_joint = [(a, b) for a, b in track.joints() if not a.mates_with(b)]
    print(f"\nJoints: {len(track.joints())} total, {len(bad_joint)} bad")

    print("Running 3D collision pass...")
    hits = track.collisions()
    if hits:
        for i, j, vol in hits:
            print(f"  COLLISION: piece {i} ∩ piece {j} = {vol:.1f} mm³")
    else:
        print("  no collisions — track does not self-intersect ✅")

    assert not bad_joint, "some joints do not mate"
    assert not hits, "serpentine should not self-collide"
    return track


def export(track, output_dir="examples/tracks/outputs"):
    from build123d import export_step, export_stl

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    files = []
    for p in track.placed:
        f = out / f"modular_serp_{p.segment.name}.stl"
        export_stl(p.solid, str(f))
        files.append(f)
    step = out / "modular_serpentine_assembly.step"
    export_step(track.compound(), str(step))
    files.append(step)
    print(f"\nExported {len(files)} files (5 printable pieces + 1 assembly).")
    return files


if __name__ == "__main__":
    print("=== Modular serpentine demo ===\n")
    track = build_serpentine()
    export(track)
