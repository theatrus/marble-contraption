"""Build the central machine as editable SolidCraft features in millimetres."""

import json
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from ..track.central import CentralMachine


@dataclass
class Design:
    machine: CentralMachine
    commands: list = field(default_factory=list)

    def add(self, command, **params):
        self.commands.append({"command": command, "params": params})

    def __post_init__(self):
        m = self.machine
        for name, value in (
            ("Stroke", m.stroke),
            ("Fit", m.fit),
            ("Bore", m.bore),
            ("Lane", m.channel_width),
            ("Reach", m.radius),
            ("LiftTop", m.piston_z),
            ("Intake", m.inlet_z),
            ("Pin", m.pin_radius),
            ("Seat", m.pin_offset),
            ("Rail", m.pin_spacing / 2),
            ("Runout", m.coupon_length),
        ):
            self.add("parameters.add", name=name, expression=f"{value} mm")
        self.add("parameters.add", name="Slope", unit="", expression=str(m.grade))
        self.add("parameters.add", name="ExitFloor", expression="LiftTop + Stroke - 1")
        self.add("parameters.add", name="SplitZ", expression="ExitFloor - 18")
        self.add("parameters.add", name="Travel", expression="0 mm")

    def feature(self, command, body, name, mode, **kwargs):
        scope = {"body_name": body} if mode == "new" else {"targets": [body]}
        self.add(command, name=name, operation=mode, **scope, **kwargs)

    def box(self, body, name, corner, dims, mode="cut"):
        self.feature(
            "solid.box",
            body,
            name,
            mode,
            corner=corner,
            length=dims[0],
            width=dims[1],
            height=dims[2],
        )

    def cylinder(self, body, name, base, r, h, mode="cut", axis="Z"):
        self.feature(
            "solid.cylinder", body, name, mode, base=base, radius=r, height=h, axis=axis
        )

    def rotate(self, body, angle, name):
        self.add(
            "solid.move",
            bodies=[body],
            angle=f"{angle} deg",
            origin=[0, 0, 0],
            axis=[0, 0, 1],
            name=name,
        )

    def ramp(self, body, name, x0, x1, floor, slope, roof, width):
        # In SolidCraft's XZ sketch plane positive sketch Y points down.
        def z(x):
            return f"-({floor} + ({x}) * ({slope}))"

        self.add("sketch.create", name=f"{name} section", plane="XZ")
        self.add(
            "sketch.line",
            closed=True,
            infer=False,
            points=[
                [x0, z(x0)],
                [x1, z(x1)],
                [x1, f"-({roof})"],
                [x0, f"-({roof})"],
            ],
        )
        self.add("sketch.solve")
        self.add("sketch.finish")
        self.feature(
            "solid.extrude", body, name, "cut", distance=width, direction="symmetric"
        )

    def seats(self, body, label, x, top):
        for side, y in (("L", "Rail"), ("R", "-Rail")):
            self.cylinder(
                body, f"{label} key {side}", [x, y, f"{top} - 11"], "Pin + Fit", 12
            )

    def arch(self, label, half_width, height, *, body="Collector", depth=26):
        # A 1.2:1 rise closes the opening without bridging the guide bore.
        self.add("sketch.create", name=f"{label} roof", plane="YZ")
        self.add(
            "sketch.line",
            closed=True,
            infer=False,
            points=[
                [f"-({half_width})", height],
                [half_width, height],
                ["0 * Lane", f"{height} + 1.2 * ({half_width})"],
            ],
        )
        self.add("sketch.solve")
        self.add("sketch.finish")
        self.feature("solid.extrude", body, f"{label} arch", "cut", distance=depth)

    def stator(self, *, lower):
        """Build in a radial frame. Each third turn brings a fresh face to +X."""
        body = "Collector" if lower else "Distributor"
        bottom, height, top = (
            (0, "SplitZ", "Intake + 22") if lower else ("SplitZ", 30, "SplitZ + 30")
        )
        self.cylinder(body, f"{body} collar", [0, 0, bottom], 24, height, "new")
        for i in range(3):
            label = f"{body} {i+1}"
            self.box(
                body,
                f"{label} arm",
                [12, -18, bottom],
                ["Reach - 12", 36, top if lower else 30],
                "join",
            )
            self.seats(body, label, "Reach - Seat", top)
            self.rotate(body, -120, f"{label} index")
        self.cylinder(
            body, f"{body} guide", [0, 0, f"{bottom} - 1"], "Bore", f"{height} + 2"
        )
        for i in range(3):
            label = f"{body} {i+1}"
            self.ramp(
                body,
                f"{label} lane",
                "0 * Reach",
                "Reach + 1",
                "Intake" if lower else "ExitFloor",
                "Slope" if lower else "-Slope",
                "Intake + 22.2" if lower else "ExitFloor + 15",
                "Lane",
            )
            if lower:
                self.arch(f"{label} inlet", "Lane / 2", "Intake + 22.2")
            self.rotate(body, -120, f"{label} turn")
        if lower:
            self.rotate(body, 60, "Stagger returns")
        for i in range(3):
            label = f"{body} {i+1}"
            if lower:
                self.box(
                    body, f"{label} handle slot", [0, -3, 9.5], [32, 6, "Stroke + 2.85"]
                )
                self.arch(f"{label} handle", "Lane / 6", "Stroke + 12.35")
            # Dowels sit halfway between the outlet cuts, on the return axes.
            self.cylinder(
                body,
                f"{label} alignment",
                [9, 15.588457268, "SplitZ - 12"],
                "Pin + Fit",
                44,
            )
            self.rotate(body, -120, f"{label} next dowel")

    def piston(self):
        self.cylinder("Piston", "Slide", [0, 0, 0], "Bore - 0.4", "LiftTop + 4", "new")
        self.ramp(
            "Piston",
            "Selector slope",
            "-Bore - 1",
            "Bore + 1",
            "LiftTop",
            "-Slope",
            "LiftTop + 6",
            "Bore * 3",
        )
        self.cylinder("Piston", "Handle socket", [-5, 0, 12], 2.7, "Bore + 6", axis="X")

    def extension(self):
        self.box(
            "Catch",
            "Test extension",
            ["Reach", -18, "SplitZ"],
            ["Runout", 36, 30],
            "new",
        )
        self.ramp(
            "Catch",
            "Runout lane",
            "Reach - 1",
            "Reach + Runout - 4",
            "ExitFloor",
            "-Slope",
            "ExitFloor + 15",
            "Lane",
        )
        self.seats("Catch", "Runout", "Reach + Seat", "SplitZ + 30")

    def key(self, body):
        self.box(
            body,
            f"{body} bridge",
            ["-Seat - 4", -3.5, 0],
            ["2 * Seat + 8", 7, 4],
            "new",
        )
        for side, x in (("inner", "-Seat"), ("outer", "Seat")):
            self.cylinder(body, f"{body} {side}", [x, 0, 4], "Pin", 10, "join")

    def move(self, body, xyz, angle=0, axis=(1, 0, 0)):
        self.add(
            "solid.move",
            bodies=[body],
            translate=xyz,
            origin=[0, 0, 0],
            angle=f"{angle} deg",
            axis=axis,
            name=f"Place {body}",
        )

    def build(self, *, plate=False):
        self.stator(lower=True)
        self.stator(lower=False)
        self.piston()
        self.extension()
        self.box("Stand", "Foot", ["Reach - 7", -27, 0], ["Runout + 14", 54, 4], "new")
        self.box(
            "Stand", "Column", ["Reach", -18, 4], ["Runout", 36, "SplitZ - 4"], "join"
        )
        self.box(
            "Stand", "Open core", ["Reach + 3", -15, 4], ["Runout - 6", 30, "SplitZ"]
        )
        self.cylinder("Handle", "Thumb grip", [0, 0, 0], 7, 12, "new")
        self.cylinder("Handle", "Rod", [0, 0, 12], 2.5, 30, "join")
        for i in range(3):
            body = f"Dowel{i+1}"
            self.cylinder(body, f"Cap pin {i+1}", [0, 0, 0], "Pin", 41, "new")
            if plate:
                self.move(body, [202 + 12 * i, 204, 0])
            else:
                self.move(body, [9, 15.588457268, "SplitZ - 11"])
                if i:
                    self.rotate(body, i * 120, f"Index {body}")
        for i, body in enumerate(("LeftKey", "RightKey")):
            self.key(body)
            if plate:
                self.move(body, [260, 190 + 14 * i, 0])
            else:
                self.move(
                    body, ["Reach", "Rail" if i == 0 else "-Rail", "SplitZ + 34"], 180
                )
        if plate:
            self.move("Collector", [95, 90, 0])
            self.move("Distributor", [215, 90, "-SplitZ"])
            self.move("Catch", ["16 - Reach", 207, "-SplitZ"])
            self.move("Stand", ["82 - Reach", 207, 0])
            self.move("Piston", [157, 208, 0])
            self.move("Handle", [182, 208, 0])
        else:
            self.move("Piston", [0, 0, "Travel"])
            self.move("Handle", [38, 0, "Travel + 12"], -90, (0, 1, 0))
        if not plate:
            self.colors()
        self.add("inspect.interference")
        self.add("inspect.measure")
        return self.commands

    def colors(self):
        for color, bodies in [
            ("#216475", ["Collector"]),
            ("#EBC776", ["Distributor"]),
            ("#ED771D", ["Catch"]),
            ("#274B5B", ["Stand"]),
            ("#EB552C", ["Handle", "Piston"]),
            ("#16AB85", ["LeftKey", "RightKey", "Dowel1", "Dowel2", "Dowel3"]),
        ]:
            self.add("appearance.assign", bodies=bodies, color=color)


JOINT_PARTS = ["Distributor", "Catch", "LeftKey", "RightKey"]
LIFT_PARTS = ["Collector", "Piston", "Handle", "Stand", "Dowel1", "Dowel2", "Dowel3"]
CHORD = 0.015


def run_solidcraft(commands, *args, expected_bodies=11):
    result = subprocess.run(
        [
            "solidcraft-cli",
            "run",
            "-",
            "--param-check",
            "strict",
            "--results",
            "--chord",
            str(CHORD),
            *args,
        ],
        input=json.dumps({"commands": commands}),
        capture_output=True,
        text=True,
    )
    if result.returncode:
        raise RuntimeError(result.stderr or result.stdout[-1000:])
    replies = json.loads(result.stdout)
    for cmd, reply in zip(commands, replies, strict=True):
        if reply.get("warning") and "CPU rasterizer" not in reply["warning"]:
            raise ValueError(f"{cmd}: {reply['warning']}")
        if cmd["command"] == "sketch.solve" and (
            reply["dof"] or reply["status"] != "solved" or reply["profiles"] != 1
        ):
            raise ValueError(f"Invalid ramp sketch {reply}")
        if cmd["command"] == "inspect.interference" and (
            reply["count"]
            or reply["unchecked"]
            or reply["truncated"]
            or reply["pairs_not_checked"]
            or reply["checked"] != expected_bodies
        ):
            raise ValueError(f"Interference check failed {reply}")
        if cmd["command"] == "inspect.measure":
            if reply["body_count"] != expected_bodies or not all(
                b["closed"] for b in reply["bodies"]
            ):
                raise ValueError(f"Expected {expected_bodies} closed parts")
    return replies


def export(machine: CentralMachine, out: Path):
    """Build the editable assembly and a separate arrangement for printing."""
    out.mkdir(parents=True, exist_ok=True)
    assembly = Design(machine).build()
    run_solidcraft(
        assembly,
        "--save",
        out / "Central.sc",
        "--out",
        out / "Central.step",
        "--out",
        out / "Assembly.3mf",
    )
    for t in (machine.stroke / 2, machine.stroke):
        replies = run_solidcraft(assembly, "--param", f"Travel={t} mm")
        positions = {b["name"]: b["bbox"]["min"][2] for b in replies[-1]["bodies"]}
        if (
            abs(positions["Piston"] - t) > 1e-4
            or abs(positions["Handle"] - t - 5) > 1e-4
        ):
            raise ValueError(f"Lift failed to reach {t} mm")

    plate = Design(machine)
    plate.build(plate=True)
    for name, parts in (("Joint", JOINT_PARTS), ("Lift", LIFT_PARTS)):
        plate.add(
            "file.export_3mf",
            path=str((out / f"{name}.3mf").resolve()),
            bodies=parts,
            chord=CHORD,
        )
    run_solidcraft(plate.commands, "--out", out / "H3C.3mf")
