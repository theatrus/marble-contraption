"""Mechanical interface and exported parts for the central hand lift."""

import math
import shutil

import numpy as np
import pytest
import trimesh

from marble_contraption.printing.central import export
from marble_contraption.printing.central_checks import check_exports, paths
from marble_contraption.track.central import CentralMachine
from marble_contraption.track.interface import Port


@pytest.mark.parametrize("stroke", [100, 180, 240])
def test_central_ports(stroke):
    machine = CentralMachine(stroke=stroke)
    manifest = machine.manifest()
    outputs = machine.ports(returns=False)
    inputs = machine.ports(returns=True)
    assert len(manifest["ports"]) == 6
    assert manifest["key"]["hole_radius"] - machine.pin_radius == pytest.approx(0.25)
    for i, port in enumerate(outputs + inputs):
        assert np.linalg.norm(port.position[:2]) == pytest.approx(75)
        assert port.position[2] == pytest.approx(stroke + 30 if i < 3 else 53)
        assert port.heading.angle_deg == (120 * i + (60 if i >= 3 else 0)) % 360
        assert math.tan(math.radians(port.grade.pitch_deg)) == pytest.approx(
            0.12 if i >= 3 else -0.12
        )
        assert port.mates_with(
            Port(port.position, port.heading.reverse, port.grade.reverse)
        )
    for stage, xyz in paths(machine):
        if stage == "lift":
            assert xyz[-1, 2] - xyz[0, 2] == pytest.approx(stroke)
            assert (
                np.linalg.norm(xyz[:, :2], axis=1).max() + machine.marble / 2
                <= machine.bore + 1e-6
            )
        else:
            assert np.all(np.diff(xyz[:, 2]) < 0)


@pytest.mark.parametrize(
    "params", [{"stroke": 99}, {"stroke": 241}, {"fit": 0}, {"fit": float("nan")}]
)
def test_bad_fit_or_travel(params):
    with pytest.raises(ValueError):
        CentralMachine(**params)


@pytest.mark.skipif(not shutil.which("solidcraft-cli"), reason="needs SolidCraft")
def test_solidcraft_machine(tmp_path):
    machine = CentralMachine(stroke=135, fit=0.30)
    export(machine, tmp_path)
    checks = check_exports(machine, tmp_path)
    assert len(checks) == 9
    assembly = trimesh.load_scene(tmp_path / "Assembly.3mf")
    parts = assembly.geometry
    assert parts["Stand"].bounds[1, 2] == pytest.approx(156)
    assert parts["Collector"].bounds[1, 2] == pytest.approx(156)
    assert parts["Distributor"].bounds[0, 2] == pytest.approx(156)
    # Probe the actual running surfaces on both sides of the keyed joint.
    for part, x in [("Distributor", 74.9), ("Catch", 75.1)]:
        hits, _, _ = parts[part].ray.intersects_location([[x, 0, 250]], [[0, 0, -1]])
        assert hits[:, 2].max() == pytest.approx(
            machine.outlet_z - x * machine.grade, abs=0.01
        )
    # The sliding face slopes toward the handle and sits 1 mm above the exit.
    hits, _, _ = parts["Piston"].ray.intersects_location([[10, 0, 100]], [[0, 0, -1]])
    assert hits[:, 2].max() + machine.stroke == pytest.approx(
        machine.outlet_z - 10 * machine.grade + 1, abs=0.01
    )
