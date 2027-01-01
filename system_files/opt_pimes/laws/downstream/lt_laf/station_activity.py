"""
LAWS Spatio-Temporal Downstream — LT-LAF Station Activity Index (Calibrated V9.5-R)
===================================================================================
Consumes 128D L2-normalized embedding from Shared Core + raw H/D/Z components,
producing a calibrated Station Activity Index (0-100) per station without mutating
frozen backbone weights.
"""
import json, warnings
import numpy as np
from pathlib import Path
from typing import Optional

from laws.downstream.lt_laf.dca_transfer_function import SingleStationTransferFunction

warnings.filterwarnings("ignore")

LAWS = Path(__file__).resolve().parents[2]
CENTROID_CACHE = Path("/opt/pimes/runtime/stlaf_baseline_centroid.npy")


class StationActivityIndex:
    """
    Computes calibrated Station Activity Index (0-100) from 128D unit-sphere
    embedding directional deviation + Hattori ULF transfer function coherence.
    """

    def __init__(self):
        priors_path = LAWS / "edge" / "models" / "priors_stacked.npy"
        self.priors = np.load(str(priors_path)) if priors_path.exists() else None

        stations_path = LAWS / "edge" / "models" / "stations.json"
        if stations_path.exists():
            with open(str(stations_path)) as f:
                self.stations = json.load(f)
        else:
            self.stations = []

        self.dca = SingleStationTransferFunction(sampling_rate_hz=1.0)
        self.baseline_centroid: Optional[np.ndarray] = None
        if CENTROID_CACHE.exists():
            try:
                c = np.load(str(CENTROID_CACHE)).flatten().astype(np.float64)
                nrm = np.linalg.norm(c)
                if c.shape == (128,) and nrm > 1e-8:
                    self.baseline_centroid = c / nrm
            except Exception:
                self.baseline_centroid = None

        print(f"[StationActivityIndex] {len(self.stations)} stations (Directional-128D + ULF-DCA active)")

    def update_network_baseline(self, embeddings: list[np.ndarray], alpha: float = 0.05) -> None:
        """Update persistent unit-sphere quiet centroid via robust median + EMA."""
        valid = []
        for e in embeddings:
            v = e.flatten().astype(np.float64)
            nrm = np.linalg.norm(v)
            if v.shape == (128,) and nrm > 1e-8:
                valid.append(v / nrm)
        if not valid:
            return
        net_vec = np.median(np.stack(valid, axis=0), axis=0)
        net_nrm = np.linalg.norm(net_vec)
        if net_nrm <= 1e-8:
            return
        net_vec = net_vec / net_nrm

        if self.baseline_centroid is None:
            self.baseline_centroid = net_vec
        else:
            blended = (1.0 - alpha) * self.baseline_centroid + alpha * net_vec
            self.baseline_centroid = blended / (np.linalg.norm(blended) + 1e-12)

        try:
            CENTROID_CACHE.parent.mkdir(parents=True, exist_ok=True)
            np.save(str(CENTROID_CACHE), self.baseline_centroid.astype(np.float32))
        except Exception:
            pass

    def compute(
        self,
        proj_128d: np.ndarray,
        station: str = None,
        prior_idx: int = None,
        h_comp: Optional[np.ndarray] = None,
        d_comp: Optional[np.ndarray] = None,
        z_comp: Optional[np.ndarray] = None,
    ) -> dict:
        v = proj_128d.flatten().astype(np.float64)
        v_unit = v / (np.linalg.norm(v) + 1e-12)

        # 1. Directional angular deviation on the 128D unit hypersphere (radians)
        # Quiet background sits around 0.02-0.05 rad; elevated anomalies >= 0.11 rad
        if self.baseline_centroid is not None:
            cos_sim = float(np.clip(np.dot(v_unit, self.baseline_centroid), -1.0, 1.0))
            theta_rad = float(np.arccos(cos_sim))
            dir_score = float(np.clip((theta_rad - 0.015) / 0.145, 0.0, 1.0))
        else:
            # Fallback concentration deviation from uniform 1/sqrt(128) energy
            top4_energy = float(np.sum(np.sort(v_unit ** 2)[-4:]))
            dir_score = float(np.clip((top4_energy - 0.135) / 0.085, 0.0, 1.0))

        # 2. Physical ULF Transfer Function evidence (Hattori DCA, 0.01-0.05 Hz)
        ulf_score = 0.0
        ca_coh = 0.0
        ca_amp = 0.0
        if h_comp is not None and d_comp is not None and z_comp is not None and len(h_comp) >= 256:
            tf = self.dca.compute_transfer_function(h_comp, d_comp, z_comp, station=station or "UNK")
            raw_coh = float(tf.get("ca_coherence", 0.0) or 0.0)
            raw_amp = float(tf.get("ca_amplitude", 0.0) or 0.0)
            ca_coh = raw_coh if np.isfinite(raw_coh) else 0.0
            ca_amp = raw_amp if np.isfinite(raw_amp) else 0.0
            coh_norm = float(np.clip((ca_coh - 0.03) / 0.37, 0.0, 1.0))
            amp_norm = float(np.clip((ca_amp - 0.15) / 0.55, 0.0, 1.0))
            ulf_score = 0.60 * coh_norm + 0.40 * amp_norm

        # 3. Calibrated composite anomaly score (0..1) and Activity Index (0..100)
        # Maps quiet days to ~0.18-0.30, elevated to ~0.35-0.54, WATCH >= 0.55, WARNING >= 0.62
        if not np.isfinite(dir_score):
            dir_score = 0.0
        if not np.isfinite(ulf_score):
            ulf_score = 0.0
        raw_evidence = 0.60 * dir_score + 0.40 * ulf_score
        calibrated_prob = float(np.clip(0.16 + 0.78 * raw_evidence, 0.05, 0.99))
        activity = round(calibrated_prob * 100.0, 2)

        return {
            "activity_index": activity,
            "anomaly_score": round(raw_evidence, 4),
            "ca_coherence": round(ca_coh, 4),
            "ca_amplitude": round(ca_amp, 4),
            "station": station or "unknown",
        }
