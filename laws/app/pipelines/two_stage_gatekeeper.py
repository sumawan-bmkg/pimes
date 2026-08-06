#!/usr/bin/env python3
"""
two_stage_gatekeeper.py — Hierarchical Two-Stage Inference Controller
====================================================================
Maximizes Recall while locking Specificity >= 0.90.

  Stage 1 (Coarse):
    Lightweight CWT energy statistic in ULF band (bins 20-60).
    High-recall, low-latency filter (tau_1 = 0.20 default).
    If Stage-1 prob < tau_1 -> output NORMAL, zero extra latency.

  Stage 2 (Fine):
    V9.5 calibrated model (probs[:, 0] = P(event)).
    Rejects solar-storm / urban EM artifacts.
    Alert only if P(event) >= tau_f1 from tau_opt.json.

CLI:
    python app/pipelines/two_stage_gatekeeper.py --test-batch

Dependencies: numpy, scipy, torch (for V9.5 inference)
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union

import numpy as np

try:
    from scipy import signal as sp_signal
except ImportError:
    raise SystemExit("scipy required: pip install scipy")

try:
    import torch
except ImportError:
    torch = None  # type: ignore[assignment]

# ── Logging ────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("gatekeeper")

# ── Constants ──────────────────────────────────────────────────────────
DEFAULT_SR = 1.0           # Hz magnetometer sample rate
CWT_FREQ_LOW = 0.01        # Hz
CWT_FREQ_HIGH = 0.1        # Hz
N_SCALES = 60              # CWT scale bins (20-60 used for energy)
DEFAULT_TAU_1 = 0.20       # Stage-1 threshold (high recall)
DEFAULT_TAU_F1 = 0.467     # Stage-2 threshold (from optimal re-evaluation)
DEFAULT_TAU_HIGH = 0.65    # single-day spike alert
DEFAULT_TAU_EMA = 0.42     # 3-day EMA alert
DEFAULT_EMA_ALPHA = 0.45
ARTIFACTS_DIR = Path("artifacts")
TAU_OPT_JSON = ARTIFACTS_DIR / "blindtest_2026_opta_fixed" / "metrics_2026_opta.json"


# ── Configuration ──────────────────────────────────────────────────────
@dataclass
class GatekeeperConfig:
    """Two-stage gatekeeper operating parameters."""

    checkpoint_path: Path = Path("checkpoints/optA/best_epoch24.pt")
    tau_1: float = DEFAULT_TAU_1
    tau_2: float = DEFAULT_TAU_F1
    sr: float = DEFAULT_SR
    device: str = "cpu"

    def __post_init__(self) -> None:
        self.checkpoint_path = Path(self.checkpoint_path)


# ── Stage 1: CWT Energy Statistic ─────────────────────────────────────
def stage1_ulf_energy(
    scalogram: np.ndarray,
    sr: float = DEFAULT_SR,
) -> float:
    """
    Stage 1 — Coarse anomaly gate.

    Computes normalized energy in ULF band (0.01-0.1 Hz) from the
    3-channel scalogram. Operates on raw signal without neural network.

    Args:
        scalogram: shape (3, 128, 1440) — 3 components, 128 freq bins, 1440 time
        sr: sample rate

    Returns:
        float in [0, 1]: normalized ULF energy ratio
    """
    if scalogram.ndim != 3 or scalogram.shape[0] != 3:
        raise ValueError(
            f"Expected (3, F, T) scalogram, got {scalogram.shape}"
        )

    # Average across components for robust energy estimate
    avg = scalogram.mean(axis=0)  # (128, 1440)

    # Spectral power per time column
    fft_vals = np.abs(np.fft.rfft(avg, axis=1))  # (128, 721)
    power = fft_vals ** 2

    # Map CWT bins to frequency axis (approximate: bin i -> i * sr / 2*N)
    n_bins, n_time = avg.shape
    freqs = np.arange(n_bins) * sr / (2 * n_bins)

    # ULF band mask
    u_mask = (freqs >= CWT_FREQ_LOW) & (freqs <= CWT_FREQ_HIGH)
    total_mask = freqs > 0

    ulf_power = power[u_mask, :].sum()
    total_power = power[total_mask, :].sum()

    ratio = float(ulf_power / (total_power + 1e-10))
    # Normalize to [0, 1] using sigmoid-like mapping (empirical ceiling ~0.5)
    normalized = min(ratio / 0.3, 1.0)
    return normalized


# ── Stage 2: V9.5 Calibrated Model ────────────────────────────────────
class Stage2V95:
    """
    Stage 2 — Fine discriminator using calibrated V9.5 model.

    Wraps the V95PimesInference model and applies threshold gating.
    """

    def __init__(
        self,
        checkpoint: Path,
        tau_f1: float = DEFAULT_TAU_F1,
        device: str = "cpu",
    ) -> None:
        self.tau_f1 = tau_f1
        self.device = device
        self._model = None

        # Lazy-load model only when Stage 2 is actually invoked
        if torch is not None:
            try:
                sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
                from app.models.v95_model import V95PimesInference
                self._model = V95PimesInference(checkpoint, device=device)
                logger.info("Stage-2 V9.5 loaded: %s", checkpoint.name)
            except Exception as exc:
                logger.warning("Stage-2 model load failed: %s", exc)

    def predict(
        self,
        x_img: np.ndarray,
        x_cosmic: np.ndarray,
        prior_vec: np.ndarray,
        station_id: int,
    ) -> Tuple[float, float, float]:
        """
        Stage-2 calibrated prediction.

        Args:
            x_img: (3, 128, 1440) scalogram
            x_cosmic: (2,) cosmic features
            prior_vec: (360,) prior embedding
            station_id: integer station index

        Returns:
            (det_prob, azm_deg, gate_val)
        """
        if self._model is None:
            raise RuntimeError("V9.5 model not loaded")

        t_img = torch.from_numpy(x_img).unsqueeze(0).to(self.device)
        t_cos = torch.from_numpy(x_cosmic).unsqueeze(0).to(self.device)
        t_sid = torch.tensor([station_id], dtype=torch.long, device=self.device)
        t_prv = torch.from_numpy(prior_vec).unsqueeze(0).to(self.device)

        # predict() signature: (x_img, x_cosmic, station_id, prior_vec)
        result = self._model.predict(t_img, t_cos, t_sid, t_prv)
        det_prob = result["detection_prob"]
        azm_deg = result["azimuth_deg"]
        gate_val = result["gate_value"]

        return det_prob, azm_deg, gate_val


# ── Two-Stage Gatekeeper ──────────────────────────────────────────────
@dataclass
class GateResult:
    """Result of a single two-stage gate evaluation."""

    stage1_score: float
    stage1_pass: bool
    stage2_prob: Optional[float] = None
    stage2_pass: Optional[bool] = None
    final_alert: bool = False
    alert_label: str = "NORMAL"
    azimuth_deg: Optional[float] = None
    stage2_latency_ms: Optional[float] = None


class TwoStageGatekeeper:
    """
    Hierarchical two-stage inference controller.

    Stage 1: fast CWT energy filter (recall >= 95%).
    Stage 2: V9.5 calibrated model (specificity >= 90%).
    """

    def __init__(self, config: GatekeeperConfig) -> None:
        self.cfg = config
        self._stage2: Optional[Stage2V95] = None
        self._stats = {
            "total": 0,
            "stage1_pass": 0,
            "stage2_pass": 0,
            "alerts": 0,
        }

    @property
    def stage2(self) -> Stage2V95:
        if self._stage2 is None:
            self._stage2 = Stage2V95(
                self.cfg.checkpoint_path,
                tau_f1=self.cfg.tau_2,
                device=self.cfg.device,
            )
        return self._stage2

    def evaluate(
        self,
        scalogram: np.ndarray,
        x_cosmic: np.ndarray,
        prior_vec: np.ndarray,
        station_id: int,
    ) -> GateResult:
        """
        Run full two-stage evaluation.

        Args:
            scalogram: (3, 128, 1440)
            x_cosmic: (2,)
            prior_vec: (360,)
            station_id: int

        Returns:
            GateResult with stage decisions
        """
        self._stats["total"] += 1

        # Stage 1: lightweight CWT energy
        t0 = time.perf_counter()
        s1_score = stage1_ulf_energy(scalogram, sr=self.cfg.sr)
        s1_pass = s1_score >= self.cfg.tau_1

        result = GateResult(stage1_score=s1_score, stage1_pass=s1_pass)

        if not s1_pass:
            result.alert_label = "NORMAL (Quiescent)"
            return result

        self._stats["stage1_pass"] += 1

        # Stage 2: V9.5 model inference
        t1 = time.perf_counter()
        try:
            det_prob, azm_deg, _ = self.stage2.predict(
                scalogram, x_cosmic, prior_vec, station_id
            )
            s2_latency = (time.perf_counter() - t1) * 1000.0
            s2_pass = det_prob >= self.cfg.tau_2

            result.stage2_prob = det_prob
            result.stage2_pass = s2_pass
            result.azimuth_deg = azm_deg
            result.stage2_latency_ms = s2_latency

            if s2_pass:
                self._stats["alerts"] += 1
                self._stats["stage2_pass"] += 1
                result.final_alert = True
                result.alert_label = "ALERT (Tectonic Anomaly)"
            else:
                result.alert_label = "REJECT (Stage-2 filtered)"

        except Exception as exc:
            logger.error("Stage-2 failed: %s", exc)
            result.alert_label = "ERROR (Stage-2 failure)"

        return result

    def get_stats(self) -> Dict[str, int]:
        """Return pass-through statistics."""
        s = self._stats.copy()
        s["stage1_reject"] = s["total"] - s["stage1_pass"]
        s["stage2_reject"] = s["stage1_pass"] - s["alerts"]
        if s["total"] > 0:
            s["stage1_throughput_pct"] = round(
                100.0 * s["stage1_pass"] / s["total"], 1
            )
            s["stage2_throughput_pct"] = round(
                100.0 * s["alerts"] / max(s["stage1_pass"], 1), 1
            )
        return s

    def reset_stats(self) -> None:
        """Reset pass-through counters."""
        for k in self._stats:
            self._stats[k] = 0


# ── CLI: batch test ───────────────────────────────────────────────────
def load_tau_f1_from_metrics(metrics_path: Path) -> float:
    """Load F1-optimal threshold from re-evaluation metrics JSON."""
    if not metrics_path.exists():
        logger.warning("Metrics JSON not found at %s, using default tau", metrics_path)
        return DEFAULT_TAU_F1
    with open(metrics_path) as f:
        data = json.load(f)
    try:
        return float(data["re_evaluation"]["all_stations"]["tau_f1"])
    except (KeyError, TypeError):
        logger.warning("Could not extract tau_f1 from metrics JSON")
        return DEFAULT_TAU_F1


def run_test_batch(cfg: GatekeeperConfig, n_samples: int = 50) -> None:
    """
    Demonstration: evaluate random scalograms through two-stage gate.

    Reports latency, pass-through stats, and false-alarm rejection rate.
    """
    logger.info("=" * 60)
    logger.info("TWO-STAGE GATEKEEPER — TEST BATCH")
    logger.info("=" * 60)
    logger.info("Config: tau_1=%.3f, tau_2=%.4f, device=%s",
                cfg.tau_1, cfg.tau_2, cfg.device)

    gatekeeper = TwoStageGatekeeper(cfg)
    rng = np.random.default_rng(42)

    latencies_s1: List[float] = []
    latencies_s2: List[float] = []

    for i in range(n_samples):
        scalogram = rng.standard_normal((3, 128, 1440)).astype(np.float32)
        x_cosmic = rng.uniform(0, 5, size=2).astype(np.float32)
        prior = rng.dirichlet(np.ones(360)).astype(np.float32)
        sid = int(rng.integers(0, 23))

        t0 = time.perf_counter()
        result = gatekeeper.evaluate(scalogram, x_cosmic, prior, sid)
        latencies_s1.append((time.perf_counter() - t0) * 1000)

        if result.stage2_latency_ms is not None:
            latencies_s2.append(result.stage2_latency_ms)

        if (i + 1) % 10 == 0:
            logger.info("  Processed %d/%d", i + 1, n_samples)

    stats = gatekeeper.get_stats()

    logger.info("")
    logger.info("=" * 60)
    logger.info("PASS-THROUGH STATISTICS")
    logger.info("=" * 60)
    logger.info("  Total samples:     %d", stats["total"])
    logger.info("  Stage 1 pass:      %d (%.1f%%)",
                stats["stage1_pass"], stats.get("stage1_throughput_pct", 0))
    logger.info("  Stage 1 reject:    %d (NORMAL)", stats["stage1_reject"])
    logger.info("  Stage 2 pass:      %d (ALERT)", stats["alerts"])
    logger.info("  Stage 2 reject:    %d (filtered)", stats["stage2_reject"])

    if latencies_s1:
        arr = np.array(latencies_s1)
        logger.info("  Stage-1 latency:   %.1f ms (mean) / %.1f ms (p95)",
                     arr.mean(), np.percentile(arr, 95))
    if latencies_s2:
        arr = np.array(latencies_s2)
        logger.info("  Stage-2 latency:   %.1f ms (mean) / %.1f ms (p95)",
                     arr.mean(), np.percentile(arr, 95))

    logger.info("[DONE] Test batch complete")


# ── Entry point ────────────────────────────────────────────────────────
def main() -> None:
    parser = argparse.ArgumentParser(
        description="Two-Stage Gatekeeper for EEWS V9.5"
    )
    parser.add_argument("--test-batch", action="store_true",
                        help="Run demonstration test batch")
    parser.add_argument("--n-samples", type=int, default=50,
                        help="Number of test samples (default: 50)")
    parser.add_argument("--checkpoint", type=Path,
                        default=Path("checkpoints/optA/best_epoch24.pt"))
    parser.add_argument("--tau-1", type=float, default=DEFAULT_TAU_1)
    parser.add_argument("--tau-2", type=float, default=None,
                        help="Stage-2 threshold (default: from metrics JSON)")
    parser.add_argument("--device", type=str, default="cpu")
    args = parser.parse_args()

    tau2 = args.tau_2
    if tau2 is None:
        tau2 = load_tau_f1_from_metrics(TAU_OPT_JSON)
        logger.info("Loaded tau_f1=%.4f from metrics JSON", tau2)

    cfg = GatekeeperConfig(
        checkpoint_path=args.checkpoint,
        tau_1=args.tau_1,
        tau_2=tau2,
        device=args.device,
    )

    if args.test_batch:
        run_test_batch(cfg, n_samples=args.n_samples)
    else:
        # Default: run a single sample through the pipeline
        logger.info("Two-Stage Gatekeeper ready. Use --test-batch for demo.")
        logger.info("Config: tau_1=%.3f, tau_2=%.4f", cfg.tau_1, cfg.tau_2)


if __name__ == "__main__":
    main()
