from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class PropagationModel(str, Enum):
    ITM = "itm"
    ITWOM = "itwom"


class Polarization(str, Enum):
    HORIZONTAL = "horizontal"
    VERTICAL = "vertical"


@dataclass(slots=True)
class PropagationParameters:
    frequency_mhz: float
    erp_watts: float = 0.0
    model: PropagationModel = PropagationModel.ITM
    polarization: Polarization = Polarization.HORIZONTAL
    earth_dielectric_constant: float = 15.0
    ground_conductivity: float = 0.005
    atmospheric_bending: float = 301.0
    radio_climate: int = 5
    fraction_of_situations: float = 0.5
    fraction_of_time: float = 0.5

    def __post_init__(self) -> None:
        if not 20.0 <= self.frequency_mhz <= 20_000.0:
            raise ValueError("Frequency must be between 20 MHz and 20,000 MHz.")
        if self.erp_watts < 0.0:
            raise ValueError("ERP cannot be negative.")
        if not 1 <= self.radio_climate <= 7:
            raise ValueError("Radio climate code must be between 1 and 7.")
        if not 0.0 < self.fraction_of_situations <= 1.0:
            raise ValueError("Fraction of situations must be greater than 0 and at most 1.")
        if not 0.0 < self.fraction_of_time <= 1.0:
            raise ValueError("Fraction of time must be greater than 0 and at most 1.")

