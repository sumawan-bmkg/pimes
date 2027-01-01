#!/usr/bin/env python3
"""
PSEP Phase 1 — Legacy Pipeline Full Wiring v2.
Calls actual production legacy code. No placeholders.
Captures per-stage artifacts deterministically.
"""
import os, sys, json, time, numpy as np
import hashlib, uuid as uuid_mod
from typing import Any, Dict, Optional

# ── Add legacy paths ─────────────────────────────────────
LEGACY = "/opt/pimes/deployv8/deploy/scripts"
DATA_FETCHING = "/opt/pimes/laws/preprocessing_bundle/data_fetching"
PREPROC_CORE = "/opt/pimes/laws/preprocessing_bundle/core"
V8_OP = "/opt/pimes/v8_operational"
RUNTIME = "/opt/pimes/laws/runtime"

for p in [LEGACY, os.path.join(LEGACY, "inference"),
          os.path.join(LEGACY, "preprocessing"),
          DATA_FETCHING, PREPROC_CORE,
          os.path.join(V8_OP, "models")]:
    if p not in sys.path:
        sys.path.insert(0, p)

# ── PSEP Paths ───────────────────────────────────────────
PSEP_DIR = os.path.join(RUNTIME, "validation", "psep")
LEGACY_ARTIFACT_DIR = os.path.join(PSEP_DIR, "dual_execution", "legacy", "stages")
os.makedirs(LEGACY_ARTIFACT_DIR, exist_ok=True)


class Artifact:
    """Deterministic artifact capture."""
    def __init__(self):
        self.manifest = []
    
    def save_npy(self, stage: str, name: str, arr: np.ndarray) -> str:
        path = os.path.join(LEGACY_ARTIFACT_DIR, stage)
        os.makedirs(path, exist_ok=True)
        fpath = os.path.join(path, f"{name}.npy")
        np.save(fpath, arr)
        h = hashlib.sha256(np.ascontiguousarray(arr).tobytes()).hexdigest()
        self.manifest.append({"stage": stage, "name": name, "path": fpath,
                              "hash": h, "shape": list(arr.shape), "dtype": str(arr.dtype)})
        return h
    
    def save_json(self, stage: str, name: str, data: Any) -> str:
        path = os.path.join(LEGACY_ARTIFACT_DIR, stage)
        os.makedirs(path, exist_ok=True)
        fpath = os.path.join(path, f"{name}.json")
        with open(fpath, "w") as f:
            json.dump(data, f, indent=2, sort_keys=True, default=str)
        raw = json.dumps(data, sort_keys=True, default=str).encode()
        h = hashlib.sha256(raw).hexdigest()
        self.manifest.append({"stage": stage, "name": name, "path": fpath, "hash": h})
        return h
    
    def get_manifest(self) -> list:
        return self.manifest


class LegacyPipelineRunner:
    """Runs full legacy pipeline using actual production code."""
    
    def __init__(self):
        self.artifact = Artifact()
        self._import_modules()
    
    def _import_modules(self):
        try:
            from read_mdata import read_604rcsv_new_python
            self.reader = read_604rcsv_new_python
        except ImportError as e:
            self.reader = None
            self._reader_error = str(e)
        
        try:
            from tensor_generator import V2TensorGenerator
            self.tensor_gen = V2TensorGenerator()
        except Exception as e:
            self.tensor_gen = None
            self._tensor_error = str(e)
        
        try:
            from signal_processing import GeomagneticSignalProcessor
            self.signal_proc = GeomagneticSignalProcessor(sampling_rate=1.0)
        except Exception as e:
            self.signal_proc = None
            self._signal_error = str(e)
        
        try:
            import torch
            from V3_Model_v8 import MultiTaskScalogramV3_v8, azimuth_from_sincos
            self.torch = torch
            self.model_class = MultiTaskScalogramV3_v8
            self.azimuth_fn = azimuth_from_sincos
        except Exception as e:
            self.model_class = None
            self._model_error = str(e)
    
    def run(self, raw_path: str, station: str, kp: float = 2.0, dst: float = -10.0) -> dict:
        timing = {}
        result = {"station": station, "raw_path": raw_path, "kp": kp, "dst": dst}
        
        # ── Stage 1: Raw Reader ──────────────────────────
        t0 = time.time()
        raw_data = None
        if self.reader:
            try:
                fname = os.path.basename(raw_path)
                yr = fname[1:3]
                mo = fname[3:5]
                dy = fname[5:7]
                raw_data = self.reader(int("20" + yr), int(mo), int(dy), station.lower(), "/opt/pimes/data/raw/")
                self.artifact.save_json("raw_reader", f"{station}_meta", {k: str(type(v)) for k, v in raw_data.items()})
                result["reader"] = {"status": "ok", "path": raw_path,
                                    "keys": list(raw_data.keys()) if isinstance(raw_data, dict) else "N/A"}
            except Exception as e:
                result["reader"] = {"status": "error", "detail": str(e)[:200]}
        else:
            result["reader"] = {"status": "missing", "detail": getattr(self, '_reader_error', '')}
        timing["reader"] = time.time() - t0
        
        if raw_data is None or not isinstance(raw_data, dict):
            result["error"] = "Reader failed"
            return result
        
        # ── Stage 2: Signal Processing / PC3 ─────────────
        t0 = time.time()
        if self.signal_proc:
            try:
                signals = {}
                for comp in ["H", "D", "Z"]:
                    if comp in raw_data:
                        arr = np.asarray(raw_data[comp], dtype=np.float64)
                        cleaned, mask = self.signal_proc.handle_gaps(arr)
                        filtered, _ = self.signal_proc.bandpass_filter(cleaned)
                        signals[comp] = filtered
                        self.artifact.save_npy("signal", f"{station}_{comp}_pc3", filtered)
                        self.artifact.save_npy("signal", f"{station}_{comp}_mask", mask)
                
                result["signal"] = {"status": "ok", "components": list(signals.keys()),
                                    "shapes": {k: list(v.shape) for k, v in signals.items()}}
            except Exception as e:
                result["signal"] = {"status": "error", "detail": str(e)[:300]}
        else:
            result["signal"] = {"status": "unavailable"}
        timing["signal"] = time.time() - t0
        
        # ── Stage 3: Tensor Generation ───────────────────
        t0 = time.time()
        tensor = None
        if self.tensor_gen:
            try:
                h_arr = np.asarray(raw_data.get("H", []), dtype=np.float64)
                d_arr = np.asarray(raw_data.get("D", []), dtype=np.float64)
                z_arr = np.asarray(raw_data.get("Z", []), dtype=np.float64)
                
                # generate_tensor(h_data, d_data, z_data, apply_pooling=True) -> (tensor, mask)
                tensor_output, tensor_mask = self.tensor_gen.generate_tensor(h_arr, d_arr, z_arr)
                
                if tensor_output is not None:
                    tensor = np.asarray(tensor_output, dtype=np.float32)
                    self.artifact.save_npy("tensor", f"{station}_tensor", tensor)
                    if tensor_mask is not None:
                        mask_arr = np.asarray(tensor_mask, dtype=np.float32)
                        self.artifact.save_npy("tensor", f"{station}_mask", mask_arr)
                    result["tensor"] = {"status": "ok", "shape": list(tensor.shape)}
                else:
                    result["tensor"] = {"status": "no_output"}
            except Exception as e:
                result["tensor"] = {"status": "error", "detail": str(e)[:300]}
        timing["tensor"] = time.time() - t0
        
        # ── Stage 4: Inference ───────────────────────────
        t0 = time.time()
        prediction = None
        if self.model_class is not None and tensor is not None:
            try:
                device = 'cpu'
                model = self.model_class(pretrained=False).to(device)
                ckpt = os.path.join(V8_OP, "checkpoints", "v3_v8_conv_fpr_best_weights.pth")
                state = self.torch.load(ckpt, map_location=device, weights_only=True)
                if isinstance(state, dict) and 'model_state_dict' in state:
                    state = state['model_state_dict']
                model.load_state_dict(state, strict=False)
                model.eval()
                
                cosmic = np.array([[kp, dst]], dtype=np.float32)
                if tensor.ndim == 3:
                    tensor_batch = np.expand_dims(tensor, 0)
                else:
                    tensor_batch = tensor
                
                with self.torch.no_grad():
                    x = self.torch.from_numpy(tensor_batch).float().to(device)
                    c = self.torch.from_numpy(cosmic).float().to(device)
                    det, mag, azm, _, _, _, _ = model(x, c)
                    probs = self.torch.softmax(det, dim=1)[:, 1].cpu().numpy()
                    azm_deg = self.azimuth_fn(azm).cpu().numpy()
                    mag_bins = np.array([3.5, 4.5, 5.5, 6.5, 7.5])
                    mag_pred = mag_bins[self.torch.argmax(mag, dim=1).cpu().numpy()]
                
                prediction = {
                    "probability": float(probs[0]) if len(probs) > 0 else 0.0,
                    "azimuth": float(azm_deg[0]) if len(azm_deg) > 0 else 0.0,
                    "magnitude": float(mag_pred[0]) if len(mag_pred) > 0 else 0.0,
                }
                self.artifact.save_json("inference", f"{station}_prediction", prediction)
                self.artifact.save_npy("inference", f"{station}_probs", probs)
                result["inference"] = {"status": "ok", "prediction": prediction}
            except Exception as e:
                result["inference"] = {"status": "error", "detail": str(e)[:300]}
        else:
            result["inference"] = {"status": "unavailable"}
        timing["inference"] = time.time() - t0
        
        result["timing"] = timing
        result["artifacts"] = self.artifact.get_manifest()
        return result
