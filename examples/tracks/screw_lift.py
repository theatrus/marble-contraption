"""Generate the screw lift, its H3C print plate, and a motion study."""

import argparse
import json
import subprocess
from math import cos, pi, sin
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from marble_contraption.printing.auger import Auger, export
from marble_contraption.printing.auger_checks import check_exports


def snapshot(out, name, *opts, commands=()):
    subprocess.run(
        [
            "solidcraft-cli",
            "snapshot",
            "-",
            "--in",
            out / "Auger.sc",
            "--out",
            name,
            "--width",
            "620",
            "--height",
            "820",
            "--no-grid",
            "--no-axes",
            *opts,
        ],
        text=True,
        input=json.dumps({"commands": commands}),
        check=True,
        stdout=subprocess.DEVNULL,
    )


def pose(m, turn):
    """Display marbles on the helical flight. Exclude feed and release."""
    commands = []
    base = m.start + m.contact_height
    for lane, color in enumerate(("#2079D2", "#8444B6", "#00AB89")):
        azimuth = lane * 2 * pi / 3
        for i in range(-1, m.turns):
            # z = start + offset + pitch*(turn + i + guide_angle(z)/360).
            z = base + m.pitch * (turn + i + lane / 3)
            twist = m.pitch / (6 * (m.upper - m.lower))
            z = min(z + m.pitch / 6, max(z, (z + twist * m.upper) / (1 + twist)))
            if not m.inlet_z + 13 < z < m.outlet_z + 4:
                continue
            angle = azimuth + pi / 3 * min(
                1, max(0, (m.upper - z) / (m.upper - m.lower))
            )
            xyz = [m.run_radius * cos(angle), m.run_radius * sin(angle), z]
            body = f"Lane{lane+1}Ball{i+1}"
            commands.append(
                {
                    "command": "solid.sphere",
                    "params": {
                        "body_name": body,
                        "name": body,
                        "radius": m.marble / 2,
                        "center": xyz,
                    },
                }
            )
            commands.append(
                {
                    "command": "appearance.assign",
                    "params": {"bodies": [body], "color": color},
                }
            )
    return commands


def animate(m, out, frames=30):
    height = m.outlet_z + 51
    camera = {
        "target": [0, 0, height / 2],
        "yaw": 0.16,
        "pitch": 0.53,
        "distance": height + 130,
        "fov": 0.92,
    }
    with TemporaryDirectory() as tmp:
        images = []
        for i in range(frames):
            path = Path(tmp) / f"{i}.png"
            turn = i / frames
            snapshot(
                out,
                path,
                "--camera",
                json.dumps(camera),
                "--param",
                f"Turn={360*turn} deg",
                "--body",
                "Inlet:opacity=0.32",
                "--body",
                "Outlet:opacity=0.32",
                "--body",
                "Guide:opacity=0.10",
                commands=pose(m, turn),
            )
            with Image.open(path) as image:
                images.append(image.convert("RGB"))
        images[0].save(
            out / "Climb.gif",
            save_all=True,
            append_images=images[1:],
            duration=90,
            loop=0,
        )


def build(machine, out, motion=False):
    export(machine, out)
    manifest = machine.manifest()
    manifest["clearance_samples"] = check_exports(machine, out)
    (out / "ports.json").write_text(json.dumps(manifest, indent=2) + "\n")
    snapshot(out, out / "Auger.png", "--view", "iso")
    snapshot(out, out / "Section.png", "--view", "front", "--section", "y=0,flip")
    if motion:
        animate(machine, out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stroke", type=float, default=Auger.stroke)
    parser.add_argument("--fit", type=float, default=Auger.fit)
    parser.add_argument("--motion", action="store_true")
    parser.add_argument(
        "--out", type=Path, default=Path("examples/tracks/outputs/auger")
    )
    args = parser.parse_args()
    build(Auger(args.stroke, args.fit), args.out, args.motion)
