"""Generate the hand lift, bench test and H3C print set with solidcraft-cli."""

import argparse
import json
import subprocess
from pathlib import Path

from marble_contraption.printing.central import export
from marble_contraption.printing.central_checks import check_exports
from marble_contraption.track.central import CentralMachine


def build(machine, out):
    export(machine, out)
    checks = check_exports(machine, out)
    manifest = machine.manifest()
    manifest["clearance_samples"] = checks
    (out / "ports.json").write_text(json.dumps(manifest, indent=2) + "\n")
    for name, view, option, value in (
        ("Central", "iso", "--param", "Travel=Stroke * 0.7"),
        ("Section", "front", "--section", "y=0,flip"),
    ):
        subprocess.run(
            [
                "solidcraft-cli",
                "snapshot",
                out / "Central.sc",
                "--out",
                out / f"{name}.png",
                "--view",
                view,
                "--width",
                "900",
                "--height",
                "960",
                "--no-grid",
                "--no-axes",
                option,
                value,
            ],
            check=True,
        )
    print(f"{sum(c['samples'] for c in checks)} ball positions checked. Files in {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stroke", type=float, default=CentralMachine.stroke)
    parser.add_argument("--fit", type=float, default=CentralMachine.fit)
    parser.add_argument(
        "--out", type=Path, default=Path("examples/tracks/outputs/central")
    )
    args = parser.parse_args()
    build(CentralMachine(stroke=args.stroke, fit=args.fit), args.out)
