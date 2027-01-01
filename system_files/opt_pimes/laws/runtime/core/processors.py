"""
Concrete signal processors for ULF preprocessing pipeline.

Immutable contract: each process() returns a NEW PreprocessedSignal.
Never mutates the input.

Dependency graph via requires/provides.

Implementation is placeholder (returns input unchanged, copies flags).
Marked with ponytail: for integration with real PIMES scientific code.
"""
from __future__ import annotations

from core.station_data import PreprocessedSignal
from core.signal_pipeline import SignalProcessor, register_processor


def _copy(signal: PreprocessedSignal, **overrides) -> PreprocessedSignal:
    """Return new PreprocessedSignal with overrides.  Never mutates input."""
    return PreprocessedSignal(
        station_code=overrides.get("station_code", signal.station_code),
        timestamps=overrides.get("timestamps", signal.timestamps),
        h_signal=overrides.get("h_signal", signal.h_signal),
        d_signal=overrides.get("d_signal", signal.d_signal),
        z_signal=overrides.get("z_signal", signal.z_signal),
        sample_count=overrides.get("sample_count", signal.sample_count),
        sampling_rate_hz=overrides.get("sampling_rate_hz", signal.sampling_rate_hz),
        duration_seconds=overrides.get("duration_seconds", signal.duration_seconds),
        detrend_applied=overrides.get("detrend_applied", signal.detrend_applied),
        despiked=overrides.get("despiked", signal.despiked),
        pc3_filtered=overrides.get("pc3_filtered", signal.pc3_filtered),
        normalized=overrides.get("normalized", signal.normalized),
        normalization_method=overrides.get("normalization_method", signal.normalization_method),
        resampled=overrides.get("resampled", signal.resampled),
        interpolated=overrides.get("interpolated", signal.interpolated),
        windowed=overrides.get("windowed", signal.windowed),
    )


@register_processor
class TimestampRepairProcessor(SignalProcessor):
    """Repair missing or malformed timestamps."""

    name = "TimestampRepair"
    version = "1.0"
    provides = ("timestamps_repaired",)

    def process(self, signal: PreprocessedSignal) -> PreprocessedSignal:
        # ponytail: implement real timestamp repair
        return _copy(signal)


@register_processor
class GapInterpolationProcessor(SignalProcessor):
    """Interpolate small gaps in signal data."""

    name = "GapInterpolation"
    version = "1.0"
    requires = ("timestamps_repaired",)
    provides = ("gaps_interpolated",)

    def __init__(self, max_gap_samples: int = 5, method: str = "linear"):
        self.max_gap_samples = max_gap_samples
        self.method = method

    def process(self, signal: PreprocessedSignal) -> PreprocessedSignal:
        # ponytail: implement real gap interpolation
        return _copy(signal, interpolated=True)


@register_processor
class DespikeProcessor(SignalProcessor):
    """Remove impulsive noise spikes from signal."""

    name = "Despike"
    version = "1.0"
    provides = ("despiked",)

    def __init__(self, threshold: float = 5.0):
        self.threshold = threshold

    def process(self, signal: PreprocessedSignal) -> PreprocessedSignal:
        # ponytail: implement real despike
        return _copy(signal, despiked=True)


@register_processor
class BaselineCorrectionProcessor(SignalProcessor):
    """Remove long-period baseline drift."""

    name = "BaselineCorrection"
    version = "1.0"
    provides = ("baseline_removed",)

    def process(self, signal: PreprocessedSignal) -> PreprocessedSignal:
        # ponytail: implement baseline removal
        return _copy(signal)


@register_processor
class TrendRemovalProcessor(SignalProcessor):
    """Remove linear/quadratic trend from signal."""

    name = "TrendRemoval"
    version = "1.0"
    requires = ("baseline_removed",)
    provides = ("detrended",)

    def process(self, signal: PreprocessedSignal) -> PreprocessedSignal:
        # ponytail: implement trend removal
        return _copy(signal, detrend_applied=True)


@register_processor
class PC3BandpassProcessor(SignalProcessor):
    """PC3 bandpass filter (0.001–0.1 Hz)."""

    name = "PC3Bandpass"
    version = "1.0"
    requires = ("detrended",)
    provides = ("pc3_filtered",)

    def __init__(self, low: float = 0.001, high: float = 0.1):
        self.low = low
        self.high = high

    def process(self, signal: PreprocessedSignal) -> PreprocessedSignal:
        # ponytail: implement PC3 bandpass
        return _copy(signal, pc3_filtered=True)


@register_processor
class NormalizationProcessor(SignalProcessor):
    """Normalize signal amplitude."""

    name = "Normalization"
    version = "1.0"
    requires = ("pc3_filtered",)
    provides = ("normalized",)

    def __init__(self, method: str = "minmax"):
        self.method = method

    def process(self, signal: PreprocessedSignal) -> PreprocessedSignal:
        # ponytail: implement normalization
        return _copy(signal, normalized=True, normalization_method=self.method)


@register_processor
class WindowExtractionProcessor(SignalProcessor):
    """Extract time window for tensor generation."""

    name = "WindowExtraction"
    version = "1.0"
    requires = ("normalized",)
    provides = ("windowed",)

    def __init__(self, window_seconds: int = 3600):
        self.window_seconds = window_seconds

    def process(self, signal: PreprocessedSignal) -> PreprocessedSignal:
        # ponytail: implement window selection
        return _copy(signal, windowed=True,
                     duration_seconds=min(signal.duration_seconds, self.window_seconds))
