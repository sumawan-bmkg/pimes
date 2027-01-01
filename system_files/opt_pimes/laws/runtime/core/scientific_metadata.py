"""
ScientificMetadata — geophysical and space weather context.

Attached to RuntimeContext for all pipeline stages.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ScientificMetadata:
    """Immutable geophysical and space weather metadata.

    Carried through RuntimeContext for all pipeline stages.
    Populated by HealthStage or a dedicated metadata stage.
    """

    # Space weather
    kp: float = 0.0
    dst: float = 0.0
    f107: float = 0.0
    solar_wind_speed: float = 0.0
    solar_wind_density: float = 0.0
    ae: float = 0.0
    sym_h: float = 0.0

    # Time / location
    local_time: str = ""
    mlt: float = 0.0
    season: str = ""

    # Geomagnetic coordinates
    geomagnetic_latitude: float = 0.0
    geomagnetic_longitude: float = 0.0

    # Station
    station_noise: float = 0.0
    instrument_sensitivity: float = 1.0
    earth_conductivity_region: str = ""

    def to_dict(self) -> dict:
        return {
            "kp": self.kp,
            "dst": self.dst,
            "f107": self.f107,
            "solar_wind_speed": self.solar_wind_speed,
            "solar_wind_density": self.solar_wind_density,
            "ae": self.ae,
            "sym_h": self.sym_h,
            "local_time": self.local_time,
            "mlt": self.mlt,
            "season": self.season,
            "geomagnetic_latitude": self.geomagnetic_latitude,
            "geomagnetic_longitude": self.geomagnetic_longitude,
            "station_noise": self.station_noise,
            "instrument_sensitivity": self.instrument_sensitivity,
            "earth_conductivity_region": self.earth_conductivity_region,
        }
