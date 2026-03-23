from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class Site:
    name: str
    latitude_deg: float
    longitude_deg: float
    antenna_height_m: float

    def __post_init__(self) -> None:
        self.name = self.name.strip()
        if not self.name:
            raise ValueError("Site name cannot be empty.")
        if not -90.0 <= self.latitude_deg <= 90.0:
            raise ValueError("Latitude must be between -90 and 90 degrees.")
        if not -180.0 <= self.longitude_deg <= 180.0:
            raise ValueError("Longitude must be between -180 and 180 degrees.")
        if self.antenna_height_m < 0.0:
            raise ValueError("Antenna height cannot be negative.")

