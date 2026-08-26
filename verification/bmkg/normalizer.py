"""
verification/bmkg/normalizer.py -- BMKG JSON payload normalizer.

PIMES V9.5 / PVV Phase 5

Parses raw BMKG TEWS JSON payloads into ObservedEarthquakeEvent records.

Confirmed BMKG JSON schema (inspected 2026-08-26):
  autogempa.json  : {"Infogempa": {"gempa": {SINGLE_EVENT}}}
  gempaterkini.json: {"Infogempa": {"gempa": [EVENT, EVENT, ...]}}

  Event fields:
    Tanggal   : "26 Agu 2026"
    Jam       : "00:59:13 WIB"
    DateTime  : "2026-08-25T17:59:13+00:00"  -- preferred (ISO 8601 with tz)
    Coordinates: "-1.15,120.08"              -- lat,lon fallback
    Lintang   : "1.15 LS" | "3.44 LU"        -- LS=south, LU=north
    Bujur     : "120.08 BT" | "120.08 BB"    -- BT=east, BB=west
    Magnitude : "3.5"
    Kedalaman : "5 km" | ">700 km"
    Wilayah   : description string

Design:
  - DateTime preferred. Tanggal+Jam is fallback.
  - Event identity: SHA-256(origin_time_utc.isoformat() + "|" + region_text)
  - Same event fetched multiple times -> same event_id
  - Never raises: returns NormalizeResult with status
"""

from __future__ import annotations

import hashlib
import logging
import re
from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
from enum import Enum
from typing import Optional

log = logging.getLogger(__name__)

# WIB = UTC+7
_WIB = timezone(timedelta(hours=7))

_MONTH_MAP = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4,
    "mei": 5, "jun": 6, "jul": 7, "agu": 8,
    "sep": 9, "okt": 10, "nov": 11, "des": 12,
}


class NormalizeStatus(Enum):
    SUCCESS = "SUCCESS"
    EMPTY = "EMPTY"
    PARSE_ERROR = "PARSE_ERROR"
    INVALID_FIELDS = "INVALID_FIELDS"


@dataclass(frozen=True)
class ObservedEarthquakeEvent:
    """
    Normalized, immutable observation of a single BMKG earthquake event.

    event_id: Stable SHA-256 identity (origin_time_utc + region_text).
    Same BMKG event fetched multiple times produces same event_id.

    origin_time_utc: Always UTC-aware.
    latitude: float, negative = south.
    longitude: float, negative = west.
    depth_km: None if unparseable (e.g. unknown format).
    """
    event_id: str
    origin_time_utc: datetime
    latitude: float
    longitude: float
    magnitude: float
    depth_km: Optional[float]
    region_text: str
    source_endpoint: str
    acquisition_id: str
    raw_payload_reference: str

    def to_dict(self) -> dict:
        return {
            "event_id": self.event_id,
            "origin_time_utc": self.origin_time_utc.isoformat(),
            "latitude": self.latitude,
            "longitude": self.longitude,
            "magnitude": self.magnitude,
            "depth_km": self.depth_km,
            "region_text": self.region_text,
            "source_endpoint": self.source_endpoint,
            "acquisition_id": self.acquisition_id,
            "raw_payload_reference": self.raw_payload_reference,
        }

    def __repr__(self) -> str:
        return (
            f"ObservedEarthquakeEvent("
            f"event_id={self.event_id[:12]}..., "
            f"origin={self.origin_time_utc.isoformat()}, "
            f"M{self.magnitude:.1f}, "
            f"lat={self.latitude:.3f}, lon={self.longitude:.3f})"
        )


@dataclass
class NormalizeResult:
    """Result of normalizing a raw BMKG payload."""
    status: NormalizeStatus
    events: list
    error_message: Optional[str] = None
    raw_event_count: int = 0

    @property
    def is_success(self) -> bool:
        return self.status == NormalizeStatus.SUCCESS and len(self.events) > 0

    @property
    def event_count(self) -> int:
        return len(self.events)


# ---- Parsing helpers --------------------------------------------------------

def _parse_datetime(raw_dt: str) -> Optional[datetime]:
    """Parse BMKG DateTime field (ISO 8601 with tz). Returns UTC-aware or None."""
    if not raw_dt:
        return None
    try:
        dt = datetime.fromisoformat(raw_dt)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except (ValueError, TypeError):
        return None


def _parse_tanggal_jam(tanggal: str, jam: str) -> Optional[datetime]:
    """
    Fallback: parse Tanggal + Jam fields.
    Tanggal: "26 Agu 2026"
    Jam: "00:59:13 WIB"
    Returns UTC-aware datetime or None.
    """
    try:
        parts = tanggal.strip().split()
        if len(parts) != 3:
            return None
        day = int(parts[0])
        month = _MONTH_MAP.get(parts[1].lower())
        if month is None:
            return None
        year = int(parts[2])
        time_part = jam.strip().split()[0]
        h, m, s = (int(x) for x in time_part.split(":"))
        dt_wib = datetime(year, month, day, h, m, s, tzinfo=_WIB)
        return dt_wib.astimezone(timezone.utc)
    except (ValueError, IndexError, AttributeError):
        return None


def _parse_lintang(raw: str) -> Optional[float]:
    """Parse Lintang. "1.15 LS" -> -1.15, "3.44 LU" -> +3.44."""
    if not raw:
        return None
    m = re.match(r"^([0-9]+(?:\.[0-9]+)?)\s*(LS|LU)$", raw.strip(), re.IGNORECASE)
    if not m:
        return None
    val = float(m.group(1))
    return -val if m.group(2).upper() == "LS" else val


def _parse_bujur(raw: str) -> Optional[float]:
    """Parse Bujur. "120.08 BT" -> +120.08, "95.12 BB" -> -95.12."""
    if not raw:
        return None
    m = re.match(r"^([0-9]+(?:\.[0-9]+)?)\s*(BT|BB)$", raw.strip(), re.IGNORECASE)
    if not m:
        return None
    val = float(m.group(1))
    return -val if m.group(2).upper() == "BB" else val


def _parse_coordinates(raw: str) -> Optional[tuple]:
    """Parse Coordinates "lat,lon" fallback. Returns (lat, lon) or None."""
    if not raw:
        return None
    parts = raw.strip().split(",")
    if len(parts) != 2:
        return None
    try:
        return float(parts[0].strip()), float(parts[1].strip())
    except ValueError:
        return None


def _parse_kedalaman(raw: str) -> Optional[float]:
    """Parse Kedalaman. "5 km" -> 5.0, ">700 km" -> 700.0."""
    if not raw:
        return None
    cleaned = re.sub(r"^[>~<]", "", raw.strip()).strip()
    m = re.match(r"^([0-9]+(?:\.[0-9]+)?)\s*km?$", cleaned, re.IGNORECASE)
    if not m:
        return None
    return float(m.group(1))


def _parse_magnitude(raw: str) -> Optional[float]:
    """Parse Magnitude. "3.5" -> 3.5."""
    if not raw:
        return None
    try:
        return float(raw.strip())
    except ValueError:
        return None


def _make_event_id(origin_time_utc: datetime, region_text: str) -> str:
    """
    Compute stable SHA-256 event identity.
    Same origin_time_utc + region_text -> same event_id across all polls.
    """
    canonical = f"{origin_time_utc.isoformat()}|{region_text.strip()}"
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


# ---- Single event normalizer ------------------------------------------------

def _normalize_single_event(
    raw_event: dict,
    source_endpoint: str,
    acquisition_id: str,
    raw_payload_reference: str,
) -> Optional[ObservedEarthquakeEvent]:
    """Normalize one raw BMKG event dict. Returns None if required fields fail."""

    # 1. DateTime (preferred), fallback Tanggal+Jam
    origin_utc = _parse_datetime(raw_event.get("DateTime", ""))
    if origin_utc is None:
        origin_utc = _parse_tanggal_jam(
            raw_event.get("Tanggal", ""),
            raw_event.get("Jam", ""),
        )
    if origin_utc is None:
        log.warning("normalizer: cannot parse origin time from event")
        return None

    # 2. Latitude/Longitude
    lat = _parse_lintang(raw_event.get("Lintang", ""))
    lon = _parse_bujur(raw_event.get("Bujur", ""))
    # Fallback: Coordinates field
    if lat is None or lon is None:
        coords = _parse_coordinates(raw_event.get("Coordinates", ""))
        if coords is not None:
            lat_f, lon_f = coords
            if lat is None:
                lat = lat_f
            if lon is None:
                lon = lon_f
    if lat is None or lon is None:
        log.warning("normalizer: cannot parse lat/lon from event")
        return None

    # 3. Magnitude (required)
    magnitude = _parse_magnitude(raw_event.get("Magnitude", ""))
    if magnitude is None:
        log.warning("normalizer: cannot parse Magnitude")
        return None

    # 4. Optional fields
    depth_km = _parse_kedalaman(raw_event.get("Kedalaman", ""))
    region_text = str(raw_event.get("Wilayah", "")).strip()

    # 5. Event identity
    event_id = _make_event_id(origin_utc, region_text)

    event = ObservedEarthquakeEvent(
        event_id=event_id,
        origin_time_utc=origin_utc,
        latitude=lat,
        longitude=lon,
        magnitude=magnitude,
        depth_km=depth_km,
        region_text=region_text,
        source_endpoint=source_endpoint,
        acquisition_id=acquisition_id,
        raw_payload_reference=raw_payload_reference,
    )

    log.info(
        "normalizer: event %s origin=%s M%.1f lat=%.3f lon=%.3f depth=%s",
        event.event_id[:12] + "...",
        origin_utc.isoformat(),
        magnitude,
        lat,
        lon,
        f"{depth_km:.0f} km" if depth_km is not None else "unknown",
    )
    return event


# ---- Main normalizer --------------------------------------------------------

class BmkgNormalizer:
    """
    Normalizes raw BMKG JSON payloads into ObservedEarthquakeEvent records.

    Handles both single-event (autogempa) and multi-event (gempaterkini) formats.
    Never raises -- returns NormalizeResult with status.
    """

    def normalize(
        self,
        payload: bytes,
        source_endpoint: str,
        acquisition_id: str,
        raw_payload_reference: str,
    ) -> NormalizeResult:
        """Normalize a raw BMKG payload. Returns NormalizeResult."""
        if not payload:
            return NormalizeResult(
                status=NormalizeStatus.EMPTY, events=[],
                error_message="Empty payload",
            )

        # JSON parse
        try:
            import json
            obj = json.loads(payload.decode("utf-8", errors="replace"))
        except Exception as exc:
            log.error("normalizer: JSON parse failed: %s", exc)
            return NormalizeResult(
                status=NormalizeStatus.PARSE_ERROR, events=[],
                error_message=f"JSON parse error: {type(exc).__name__}",
            )

        # Extract gempa
        infogempa = obj.get("Infogempa", {})
        if not infogempa:
            return NormalizeResult(
                status=NormalizeStatus.EMPTY, events=[],
                error_message="No Infogempa key", raw_event_count=0,
            )

        gempa = infogempa.get("gempa")
        if gempa is None:
            return NormalizeResult(
                status=NormalizeStatus.EMPTY, events=[],
                error_message="No gempa key", raw_event_count=0,
            )

        # Normalize to list
        if isinstance(gempa, dict):
            raw_events = [gempa]
        elif isinstance(gempa, list):
            raw_events = gempa
        else:
            return NormalizeResult(
                status=NormalizeStatus.PARSE_ERROR, events=[],
                error_message=f"Unexpected gempa type: {type(gempa).__name__}",
                raw_event_count=0,
            )

        if not raw_events:
            return NormalizeResult(
                status=NormalizeStatus.EMPTY, events=[],
                error_message="Empty gempa list", raw_event_count=0,
            )

        # Normalize each event
        events = []
        for raw_event in raw_events:
            if not isinstance(raw_event, dict):
                continue
            event = _normalize_single_event(
                raw_event=raw_event,
                source_endpoint=source_endpoint,
                acquisition_id=acquisition_id,
                raw_payload_reference=raw_payload_reference,
            )
            if event is not None:
                events.append(event)

        if not events:
            return NormalizeResult(
                status=NormalizeStatus.INVALID_FIELDS, events=[],
                error_message="All events failed normalization",
                raw_event_count=len(raw_events),
            )

        log.info(
            "normalizer: %s -> %d/%d events normalized",
            source_endpoint, len(events), len(raw_events),
        )
        return NormalizeResult(
            status=NormalizeStatus.SUCCESS, events=events,
            raw_event_count=len(raw_events),
        )