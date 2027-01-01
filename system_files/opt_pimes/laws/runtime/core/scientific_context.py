"""
ScientificContext — geophysical and space weather metadata.

Carried through RuntimeContext for all pipeline stages.
Five sub-contexts: Geomagnetic, SpaceWeather, Station, Processing, Experiment.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class GeomagneticContext:
    """Geomagnetic field context."""
    geomagnetic_latitude: float = 0.0
    geomagnetic_longitude: float = 0.0
    aacgm_latitude: float = 0.0
    aacgm_longitude: float = 0.0
    igrf_region: str = ""
    conductivity_zone: str = ""


@dataclass(frozen=True)
class SpaceWeatherContext:
    """Space weather / solar-terrestrial context."""
    kp: float = 0.0
    dst: float = 0.0
    f107: float = 0.0
    solar_wind_speed: float = 0.0
    solar_wind_density: float = 0.0
    ae: float = 0.0
    sym_h: float = 0.0


@dataclass(frozen=True)
class StationContext:
    """Station-specific geophysical context."""
    station_code: str = ""
    latitude: float = 0.0
    longitude: float = 0.0
    elevation: float = 0.0
    sensor_temperature: float = 0.0
    instrument_drift: float = 0.0
    noise_floor: float = 0.0


@dataclass(frozen=True)
class ProcessingContext:
    """Temporal and processing metadata."""
    utc: str = ""
    doy: int = 0
    local_time: str = ""
    season: str = ""
    solar_zenith_angle: float = 0.0
    git_commit: str = ""
    pipeline_uuid: str = ""
    stage_name: str = ""
    batch_uuid: str = ""


@dataclass(frozen=True)
class ExperimentContext:
    """Scientific experiment metadata (for papers/reproducibility)."""
    paper_version: str = ""
    experiment_id: str = ""
    training_dataset: str = ""
    checkpoint_hash: str = ""
    validation_protocol: str = ""


@dataclass(frozen=True)
class ScientificPartition:
    """Bag of scientific contexts attached to RuntimeContext.scientific."""
    geomagnetic: GeomagneticContext = field(default_factory=GeomagneticContext)
    space_weather: SpaceWeatherContext = field(default_factory=SpaceWeatherContext)
    station: StationContext = field(default_factory=StationContext)
    processing: ProcessingContext = field(default_factory=ProcessingContext)
    experiment: ExperimentContext = field(default_factory=ExperimentContext)
