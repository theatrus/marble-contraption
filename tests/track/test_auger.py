"""Check screw hand, roller paths, and the mating faces of the printed tower."""

import shutil

import numpy as np
import pytest

from marble_contraption.printing.auger import export
from marble_contraption.printing.auger_checks import check_exports, paths
from marble_contraption.track.auger import Auger
from marble_contraption.track.central import CentralMachine


@pytest.mark.parametrize("stroke", [110, 145, 180, 215])
def test_auger(stroke):
    m = Auger(stroke)
    assert m.manifest()["ports"] == CentralMachine(stroke).manifest()["ports"]
    assert m.turns * m.pitch == stroke + 30
    assert m.shell < m.shaft_radius
    assert m.bore - m.rim == pytest.approx(0.8)
    (_, feed, f), (_, lift, r), (_, exit_path, e) = paths(m)
    np.testing.assert_allclose(feed[-1], lift[0])
    np.testing.assert_allclose(f[-1], r[0])
    np.testing.assert_allclose(lift[-1], exit_path[0])
    np.testing.assert_allclose(r[-1], e[0])
    assert np.all(np.diff(feed[:, 2]) <= 0)
    assert np.all(np.diff(exit_path[:, 2]) <= 1e-6)
    z = lift[:, 2]
    assert np.all(np.diff(z) > 0)
    # Angle in screw coordinates minus world angle is clockwise hand travel.
    d = np.unwrap(np.arctan2(r[:, 1], r[:, 0]) - np.arctan2(lift[:, 1], lift[:, 0]))
    assert np.all(np.diff(d) > 0)
    guide = (z > m.lower) & (z < m.upper)
    rise = np.diff(z[guide]) * 2 * np.pi / np.diff(d[guide])
    np.testing.assert_allclose(rise, m.lift_per_turn)
    assert m.marble < m.lift_per_turn < m.pitch


def test_partial_turn():
    with pytest.raises(ValueError, match="whole turns"):
        Auger(150)


@pytest.mark.skipif(not shutil.which("solidcraft-cli"), reason="needs SolidCraft")
def test_print_set(tmp_path):
    m = Auger(110)
    export(m, tmp_path)
    assert len(check_exports(m, tmp_path)) == 9
