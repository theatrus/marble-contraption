"""Three tracks share one continuous right-hand screw. Dimensions in mm."""

from dataclasses import dataclass
from math import asin, cos, pi, sqrt
from typing import ClassVar

from .central import CentralMachine


@dataclass(frozen=True)
class Auger(CentralMachine):
    """Use the same mating faces as the hand lift. Stroke sets port heights."""

    bore: ClassVar = 25.3
    core: ClassVar = 14.0
    rim: ClassVar = 24.5
    shell: ClassVar = 39.0
    wall: ClassVar = 32.0
    half_slot: ClassVar = 9.5
    pitch: ClassVar = 35.0
    start: ClassVar = 30.0
    lower: ClassVar = 80.0
    bank: ClassVar = 0.20

    def __post_init__(self):
        super().__post_init__()
        if self.stroke not in (110, 145, 180, 215):
            raise ValueError("Choose 110, 145, 180 or 215 mm for whole turns")

    @property
    def turns(self):
        return int((self.stroke + 30) / self.pitch)

    @property
    def upper(self):
        return self.outlet_z - 18

    @property
    def run_radius(self):
        return self.core + self.marble / 2

    @property
    def lift_per_turn(self):
        # The guide turns clockwise by 1/6 rev. Only relative motion lifts.
        return 1 / (1 / self.pitch + 1 / (6 * (self.upper - self.lower)))

    @property
    def contact_height(self):
        return self.flight_offset(self.run_radius)

    def flight_offset(self, radius):
        # Maximize z over possible contacts between sphere and helicoid.
        # At a given angle the contact is on the bank or on the outer rim.
        from scipy.optimize import minimize_scalar

        def height(t):
            x = radius * cos(t)
            chord = sqrt((self.marble / 2) ** 2 - radius**2 + x * x)
            r = min(self.rim, x + chord * self.bank / sqrt(1 + self.bank**2))
            return (
                self.pitch * t / (2 * pi)
                + self.bank * (r - self.rim)
                + sqrt(chord**2 - (x - r) ** 2)
            )

        gap = radius - self.rim
        # At the rim, angles beyond this bound miss the sphere entirely.
        limit = 2 * asin(
            sqrt(((self.marble / 2) ** 2 - gap**2) / (4 * radius * self.rim))
        )
        if limit == 0:
            return 0.0
        best = minimize_scalar(
            lambda t: -height(t), bounds=(0, limit), method="bounded"
        )
        return -best.fun

    def manifest(self):
        info = super().manifest()
        info["drive"] = {
            "type": "auger",
            "turn": "clockwise from above",
            "pitch_mm": self.pitch,
            "turns_of_flight": self.turns,
            "rise_per_turn_in_guide_mm": self.lift_per_turn,
            "guide_angle_deg": -60,
            "connections": {f"IN{i}": f"OUT{i}" for i in range(1, 4)},
        }
        return info
