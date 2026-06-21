"""Generate organic tree supports for every demo track type.

For each track style (hilbert, gosper, random, stacked, varied, dense) this builds
the track, grows space-colonization tree supports around it, and exports a
`<name>_supported.stl` + `<name>_supported.png`. The stacked styles are the real
test of the organic routing — a straight post would hit a lower pass, so the tree
must branch up from the bounding-box edges and reach in.

Run:  uv run python examples/tracks/all_supports.py    (slow — builds every track)
"""

from pathlib import Path

from marble_contraption.track import ChannelProfile
from marble_contraption.track.spacefill import (
    GosperConfig,
    RandomWalkConfig,
    SpaceFillingConfig,
    generate_gosper,
    generate_hilbert,
    generate_random,
    generate_stacked,
    generate_stacked_dense,
    generate_stacked_varied,
    track_stats,
)
from marble_contraption.track.supports import generate_tree_supports
from marble_contraption.utils.inspect import render

P = ChannelProfile(marble_diameter=16.0)

BUILDERS = {
    "hilbert": lambda: generate_hilbert(SpaceFillingConfig(order=2, straight=0.0, profile=P)),
    "gosper": lambda: generate_gosper(GosperConfig(order=2, height_drop=200.0, profile=P)),
    "random": lambda: generate_random(RandomWalkConfig(grid=(6, 6), seed=7, height_drop=150.0, profile=P)),
    "stacked": lambda: generate_stacked(SpaceFillingConfig(order=1, straight=0.0, profile=P), n_layers=3, clearance=8.0),
    "varied": lambda: generate_stacked_varied(SpaceFillingConfig(order=1, straight=0.0, profile=P), n_layers=3, clearance=6.0),
    "dense": lambda: generate_stacked_dense(RandomWalkConfig(grid=(8, 8), profile=P), n_steps=70, clearance=6.0, seed=0),
}


def main(output_dir="examples/tracks/outputs"):
    from build123d import Compound, export_stl

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    for name, build in BUILDERS.items():
        print(f"=== {name} ===")
        track = build()
        tree = generate_tree_supports(track, P, seed=1)
        combined = Compound([track.compound()] + ([tree] if tree is not None else []))
        export_stl(combined, str(out / f"{name}_supported.stl"))
        render(combined, str(out / f"{name}_supported.png"), views=("iso", "front"),
               title=f"{name} + tree supports")
        st = track_stats(track)
        print(f"  {st['pieces']} pieces, footprint {st['footprint_mm'][0]:.0f}x{st['footprint_mm'][1]:.0f}mm, "
              f"supports {'✅' if tree is not None else 'none'}, exported")


if __name__ == "__main__":
    print("=== Tree supports for all demo tracks ===\n")
    main()
    print("\nDone.")
