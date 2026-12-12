"""SolidCraft model for a hand-driven, three-lane screw elevator."""

from dataclasses import dataclass
from math import cos, radians, sin
from pathlib import Path

from ..track.auger import Auger
from .central import Design, run_solidcraft


@dataclass
class ScrewDesign(Design):
    machine: Auger

    def __post_init__(self):
        super().__post_init__()
        m = self.machine
        for name, value in (
            ("Core", m.core),
            ("Rim", m.rim),
            ("Pitch", m.pitch),
            ("StartZ", m.start),
            ("Barrel", m.shell),
            ("Outer", m.wall),
            ("Side", m.half_slot),
            ("BaseZ", m.lower),
        ):
            self.add("parameters.add", name=name, expression=f"{value} mm")
        self.add("parameters.add", name="LidZ", expression="ExitFloor + 33")
        self.add("parameters.add", name="Turn", unit="deg", expression="0 deg")

    def profile(self, label, points, plane="XZ", **options):
        self.add("sketch.create", name=label, plane=plane, **options)
        self.add("sketch.line", points=points, closed=True, infer=False)
        self.add("sketch.solve")
        self.add("sketch.finish")

    def rotor(self):
        self.cylinder("Screw", "Spindle", [0, 0, 4], "Core", "LidZ + 4", "new")
        self.box("Screw", "Square drive", [-7, -7, "LidZ + 8"], [14, 14, 9], "join")
        # A bevel under each flight lets the screw print upright.
        self.profile(
            "Flight",
            [
                ["Core - 1", "-StartZ + 3 + Rim - Core + 1"],
                ["Rim", "-StartZ + 3"],
                ["Rim", "-StartZ"],
                ["Core - 1", f"-StartZ + {self.machine.bank} * (Rim - Core + 1)"],
            ],
        )
        self.feature(
            "solid.coil",
            "Screw",
            "Right hand flight",
            "join",
            sketch="Flight",
            axis="Z",
            pitch="Pitch",
            turns="(Stroke + 30) / Pitch",
        )
        self.profile(
            "Ejector",
            [
                ["Core - 1", "-ExitFloor - 8"],
                ["Core", "-ExitFloor - 8"],
                ["Core + 6", "-ExitFloor - 17"],
                ["Core + 6", "-ExitFloor - 21"],
                ["Core - 1", "-ExitFloor - 21"],
            ],
        )
        self.feature(
            "solid.revolve",
            "Screw",
            "Push balls over lip",
            "join",
            axis="Z",
            sketch="Ejector",
        )
        self.cylinder("Wheel", "Palm wheel", [0, 0, "LidZ + 8"], 34, 10, "new")
        self.box(
            "Wheel",
            "Drive socket",
            ["-7 - Fit", "-7 - Fit", "LidZ + 7"],
            ["14 + 2 * Fit", "14 + 2 * Fit", 12],
        )
        for i in range(3):
            self.cylinder("Wheel", f"Finger hole {i+1}", [22, 0, "LidZ + 7"], 9, 12)
            self.rotate("Wheel", 120, f"Space hole {i+1}")
        self.add(
            "solid.move",
            bodies=["Screw", "Wheel"],
            angle="-Turn",
            axis=[0, 0, 1],
            origin=[0, 0, 0],
            name="Turn clockwise to lift",
        )

    def guide(self):
        self.cylinder(
            "Guide", "Twist sleeve", [0, 0, "BaseZ"], "Barrel", "SplitZ - BaseZ", "new"
        )
        self.cylinder(
            "Guide",
            "Swept clearance",
            [0, 0, "BaseZ - 1"],
            "Bore",
            "SplitZ - BaseZ + 2",
        )
        self.add("sketch.create", name="Rise", plane="XZ")
        self.add(
            "sketch.line",
            points=[["0 * Lane", "-BaseZ"], ["0 * Lane", "-SplitZ"]],
            infer=False,
        )
        self.add("sketch.finish")
        self.profile(
            "Pocket",
            [
                ["Lane", "-Side"],
                ["Outer", "-Side"],
                ["Outer", "Side"],
                ["Lane", "Side"],
            ],
            "XY",
            offset="BaseZ",
        )
        for i in range(3):
            self.feature(
                "solid.sweep",
                "Guide",
                f"Guide lane {i+1}",
                "cut",
                sketch="Pocket",
                path_sketch="Rise",
                path=["l1"],
                twist="-60 deg",
            )
            self.rotate("Guide", -120, f"Index lane {i+1}")
        self.rotate("Guide", 60, "Match returns")
        # Offset the sight slits. Leave a solid strip behind the ball centre.
        self.add("sketch.create", name="Sight line", plane="XZ")
        self.add(
            "sketch.line",
            points=[["0 * Lane", "-BaseZ - 12"], ["0 * Lane", "-SplitZ + 12"]],
            infer=False,
        )
        self.add("sketch.finish")
        self.profile(
            "Window",
            [
                ["Outer - 2", "Side - 6.5"],
                ["Barrel + 2", "Side - 6.5"],
                ["Barrel + 2", "Side - 1"],
                ["Outer - 2", "Side - 1"],
            ],
            "XY",
            offset="BaseZ + 12",
        )
        self.window_index("Space windows", 1)
        for i in range(3):
            self.feature(
                "solid.sweep",
                "Guide",
                f"Window {i+1}",
                "cut",
                sketch="Window",
                path_sketch="Sight line",
                path=["l1"],
                twist="-60 deg * (1 - 24 mm / (SplitZ - BaseZ))",
            )
            self.rotate("Guide", -120, f"Index window {i+1}")
        self.window_index("Align windows", -1)

    def window_index(self, name, sign):
        self.add(
            "solid.move",
            bodies=["Guide"],
            axis=[0, 0, 1],
            origin=[0, 0, 0],
            angle=f"{sign} * (-60 deg + 60 deg * 12 mm / (SplitZ - BaseZ))",
            name=name,
        )

    def register(self, below, above, z, *, offset):
        # Short pegs print on the lower half. Each piece stands on a flat face.
        for i in range(3):
            a = radians(120 * i + offset)
            x, y = 31 * cos(a), 31 * sin(a)
            self.cylinder(below, f"{below} peg {i+1}", [x, y, z], "Pin", 5, "join")
            self.cylinder(
                above, f"{above} socket {i+1}", [x, y, f"{z} - 1"], "Pin + Fit", 7.5
            )

    def ends(self, lower):
        body = "Inlet" if lower else "Outlet"
        bottom, height, top = (
            (0, "BaseZ", "Intake + 22")
            if lower
            else ("SplitZ", "LidZ - SplitZ", "ExitFloor + 12")
        )
        self.cylinder(body, f"{body} hub", [0, 0, bottom], "Barrel", height, "new")
        for i in range(3):
            label = f"{body} {i+1}"
            self.box(
                body,
                f"{label} arm",
                [28, -18, bottom],
                ["Reach - 28", 36, top if lower else 30],
                "join",
            )
            self.seats(body, label, "Reach - Seat", top)
            self.rotate(body, -120, f"{label} index")
        self.cylinder(
            body,
            f"{body} clearance",
            [0, 0, 14 if lower else "SplitZ - 1"],
            "Bore",
            f"{height} + 2",
        )
        if lower:
            self.cylinder(body, "Foot bearing", [0, 0, 4], "Core + 0.4", 11)
        for i in range(3):
            label = f"{body} {i+1}"
            self.ramp(
                body,
                f"{label} lane",
                "Lane",
                "Reach + 1",
                "Intake" if lower else "ExitFloor",
                "Slope" if lower else "-Slope",
                "Intake + 22.2" if lower else "LidZ + 1",
                "Lane",
            )
            if lower:
                self.arch(label, "Lane / 2", "Intake + 22.2", body=body, depth=41)
            self.box(
                body,
                f"{label} lift",
                ["Lane", "-Side", "Intake + 4" if lower else "SplitZ - 1"],
                ["Outer - Lane", "Side * 2", height],
            )
            self.rotate(body, -120, f"{label} turn")
        if lower:
            self.rotate(body, 60, "Match guide")

    def cap(self):
        self.cylinder("Cap", "Top plate", [0, 0, "LidZ"], "Barrel", 6, "new")
        self.cylinder("Cap", "Top bearing", [0, 0, "LidZ - 1"], "Core + 0.4", 8)

    def build(self, *, plate=False):
        self.rotor()
        self.guide()
        self.ends(True)
        self.ends(False)
        self.cap()
        self.register("Inlet", "Guide", "BaseZ", offset=0)
        self.register("Guide", "Outlet", "SplitZ", offset=60)
        self.register("Outlet", "Cap", "LidZ", offset=60)
        if plate:
            self.move("Inlet", [100, 95, 0])
            self.move("Outlet", [218, 95, "-SplitZ"])
            self.move("Guide", [64, 222, "-BaseZ"])
            self.move("Cap", [150, 222, "-LidZ"])
            self.move("Wheel", [230, 222, "-LidZ - 8"])
            self.move("Screw", [296, 222, -4])
        else:
            for body, color in COLORS.items():
                self.add("appearance.assign", bodies=[body], color=color)
        self.add("inspect.interference")
        self.add("inspect.measure")
        return self.commands


COLORS = {
    "Inlet": "#236275",
    "Outlet": "#EDB553",
    "Cap": "#216477",
    "Screw": "#ED6D26",
    "Wheel": "#EB552C",
    "Guide": "#238785",
}


def export(machine: Auger, out: Path):
    out.mkdir(parents=True, exist_ok=True)
    run_solidcraft(
        ScrewDesign(machine).build(),
        "--save",
        out / "Auger.sc",
        "--out",
        out / "Assembly.3mf",
        "--out",
        out / "Auger.step",
        expected_bodies=len(COLORS),
    )
    run_solidcraft(
        ScrewDesign(machine).build(plate=True),
        "--out",
        out / "H3C.3mf",
        expected_bodies=len(COLORS),
    )
