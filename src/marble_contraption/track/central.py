"""Interfaces for a hand-operated, single-marble lift. All distances are mm."""

from dataclasses import asdict, dataclass
from math import atan, degrees
from typing import ClassVar

from .interface import Grade, Heading, Port


@dataclass(frozen=True)
class CentralMachine:
    """The common dimensions for the SolidCraft build and future track modules.

    Z=0 is the bed. Ports on this open, flat-bottomed channel mark the rolling
    surface. An adapter must account for the floor of a circular ChannelProfile.
    """

    stroke: float = 180.0
    fit: float = 0.25  # radial allowance on each side of the joint pins
    marble: ClassVar = 16.0
    radius: ClassVar = 75.0
    grade: ClassVar = 0.12
    shaft_radius: ClassVar = 40.0
    bore: ClassVar = 14.0  # leaves guide lands between the slots and the inlets
    inlet_z: ClassVar = 44.0  # extrapolate the ramp to the axis
    piston_z: ClassVar = 40.0
    pin_offset: ClassVar = 8.0
    pin_spacing: ClassVar = 27.0
    pin_radius: ClassVar = 2.4
    coupon_length: ClassVar = 40.0

    def __post_init__(self):
        # The socket shoulders, windows and key seats belong to this revision.
        if not 100 <= self.stroke <= 240 or not 0.1 <= self.fit <= 0.45:
            raise ValueError("Use 100–240 mm of travel and 0.10–0.45 mm radial fit")

    @property
    def outlet_z(self):
        return self.piston_z + self.stroke - 1

    @property
    def channel_width(self):
        return self.marble + 2

    def ports(self, *, returns: bool) -> tuple[Port, ...]:
        sign = 1 if returns else -1
        z = (
            self.inlet_z if returns else self.outlet_z
        ) + sign * self.grade * self.radius
        pitch = Grade(sign * degrees(atan(self.grade)))
        local = Port((self.radius, 0, z), Heading.E, pitch)
        return tuple(
            local.transformed(a + (60 if returns else 0), (0, 0, 0))
            for a in (0, 120, 240)
        )

    def manifest(self):
        """Shared mating dimensions for downstream routes and return adapters."""
        return {
            "interface": "central-flat-v1",
            "units": "mm",
            "marble_diameter": self.marble,
            "stroke": self.stroke,
            "shaft_keepout_radius": self.shaft_radius,
            "lane_width": self.channel_width,
            "outer_width": 36,
            "port_datum": "center of rolling surface on vertical end face",
            "key": {
                "seat_from_face": self.pin_offset,
                "lateral_spacing": self.pin_spacing,
                "hole_radius": self.pin_radius + self.fit,
                "hole_depth": 11,
                "pin_radius": self.pin_radius,
            },
            "ports": [
                dict(
                    id=f"{kind}{i}",
                    **asdict(port),
                    rail_top_z=self.inlet_z + 22 if returns else self.outlet_z + 12,
                )
                for kind, returns in (("OUT", False), ("IN", True))
                for i, port in enumerate(self.ports(returns=returns), 1)
            ],
        }
