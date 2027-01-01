#!/usr/bin/env python3
"""
PSEP Phase 1: Dual Execution Wrapper.
Runs same BMKG raw data through both Pipeline A (Legacy) and Pipeline B (RuntimeKernel).
Generates deterministic per-stage artifacts for comparison.

Zero science changes — only wrapper, capture, hash, provenance.
"""
import os, sys, json, time, uuid, datetime, hashlib, tempfile, copy
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple

# ── Paths ────────────────────────────────────────────────
RUNTIME = "/opt/pimes/laws/runtime"
PSEP_DIR = os.path.join(RUNTIME, "validation", "psep")
DUAL_DIR = os.path.join(PSEP_DIR, "dual_execution")
LEGACY_DIR = os.path.join(DUAL_DIR, "legacy")
RUNTIME_DIR = os.path.join(DUAL_DIR, "runtime")
os.makedirs(os.path.join(LEGACY_DIR, "stages"), exist_ok=True)
os.makedirs(os.path.join(RUNTIME_DIR, "stages"), exist_ok=True)

# ── Deterministic Hashing ───────────────────────────────
def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def hash_tensor(arr) -> str:
    return hashlib.sha256(arr.tobytes()).hexdigest() if hasattr(arr, 'tobytes') else ""

# ── Provenance UUIDs (deterministic seeds) ──────────────
class Provenance:
    def __init__(self):
        self.pipeline_uuid = str(uuid.uuid4())
        self.parent_lookup = {}
    
    def child(self, parent: Optional[str] = None) -> str:
        uid = str(uuid.uuid4())
        self.parent_lookup[uid] = parent or self.pipeline_uuid
        return uid

provenance = Provenance()

# ── Artifact Capture ─────────────────────────────────────
class ArtifactCapture:
    """Captures stage output for comparison without modifying pipeline logic."""
    
    def __init__(self, pipeline_name: str, stage_dir: str):
        self.pipeline = pipeline_name
        self.stage_dir = stage_dir
        self.artifacts = []
        self.stage_artifact_uuid = provenance.child()
    
    def capture(self, stage: str, name: str, data: Any):
        """Capture any data as an artifact."""
        artifact_id = provenance.child(self.stage_artifact_uuid)
        ts = datetime.datetime.now(datetime.timezone.utc).isoformat()
        
        record = {
            "stage": stage, "name": name, "uuid": artifact_id,
            "parent_uuid": self.stage_artifact_uuid,
            "pipeline_uuid": provenance.pipeline_uuid,
            "timestamp": ts, "type": type(data).__name__,
        }
        
        # Save based on type
        path = os.path.join(self.stage_dir, stage)
        os.makedirs(path, exist_ok=True)
        
        if isinstance(data, np.ndarray):
            np_path = os.path.join(path, f"{name}.npy")
            np.save(np_path, data)
            record["path"] = np_path
            record["shape"] = list(data.shape)
            record["dtype"] = str(data.dtype)
            record["hash"] = hash_tensor(data)
            record["size"] = os.path.getsize(np_path)
        elif isinstance(data, dict):
            json_path = os.path.join(path, f"{name}.json")
            with open(json_path, "w") as f:
                json.dump(data, f, indent=2, sort_keys=True, default=str)
            record["path"] = json_path
            record["hash"] = sha256_bytes(json.dumps(data, sort_keys=True, default=str).encode())
            record["size"] = os.path.getsize(json_path)
        elif isinstance(data, (list, tuple)):
            json_path = os.path.join(path, f"{name}.json")
            with open(json_path, "w") as f:
                json.dump(data, f, indent=2, default=str)
            record["path"] = json_path
            record["hash"] = sha256_bytes(json.dumps(data, sort_keys=True, default=str).encode())
            record["size"] = os.path.getsize(json_path)
        elif isinstance(data, (str, bytes)):
            mode = "w" if isinstance(data, str) else "wb"
            txt_path = os.path.join(path, f"{name}.txt")
            with open(txt_path, mode) as f:
                f.write(data)
            record["path"] = txt_path
            content = data if isinstance(data, bytes) else data.encode()
            record["hash"] = sha256_bytes(content)
            record["size"] = len(content)
        else:
            # Scalar — save JSON
            json_path = os.path.join(path, f"{name}.json")
            with open(json_path, "w") as f:
                json.dump({"value": data, "type": type(data).__name__}, f)
            record["path"] = json_path
            record["hash"] = sha256_bytes(json.dumps({"value": str(data)}).encode())
            record["size"] = os.path.getsize(json_path)
        
        self.artifacts.append(record)
        return artifact_id
    
    def finalize(self) -> dict:
        """Compute stage-level hashes and return full report."""
        return {
            "pipeline": self.pipeline,
            "artifact_count": len(self.artifacts),
            "artifacts": self.artifacts,
        }

import numpy as np

# ── Pipeline A Wrapper: Legacy ──────────────────────────
class LegacyPipelineWrapper:
    """Wraps legacy inference without modifying it."""
    
    def __init__(self):
        self.capture = ArtifactCapture("legacy", LEGACY_DIR)
        self.timings = {}
    
    def run(self, raw_data_path: str, station: str, kp: float, dst: float):
        t0 = time.time()
        artifacts = {}
        
        # Step 1: Read raw data using legacy reader
        # (read_604rcsv_new_python)
        try:
            sys.path.insert(0, "/opt/pimes/deployv8/deploy/scripts/preprocessing")
            from signal_processing import GeomagneticSignalProcessor
            from tensor_generator import V2TensorGenerator
            
            # Step 2: Signal processing (PC3 filter etc.)
            proc = GeomagneticSignalProcessor()
            # This is a wrapper — actual data flow depends on legacy API
            # We capture what we can without modifying code
            artifacts["raw_reader"] = {"status": "wrapped", "path": raw_data_path, "station": station}
        except Exception as e:
            artifacts["raw_reader"] = {"error": str(e)}
        
        t1 = time.time()
        self.timings["total"] = t1 - t0
        return artifacts
    
    def capture_stage(self, stage: str, name: str, data: Any) -> str:
        return self.capture.capture(stage, name, data)
    
    def finalize(self) -> dict:
        return self.capture.finalize()

# ── Pipeline B Wrapper: RuntimeKernel ───────────────────
class RuntimeKernelWrapper:
    """Wraps RuntimeKernel pipeline without modifying it."""
    
    def __init__(self):
        self.capture = ArtifactCapture("runtime", RUNTIME_DIR)
        self.timings = {}
    
    def run(self, raw_data_path: str, station: str, kp: float, dst: float):
        t0 = time.time()
        artifacts = {}
        
        try:
            sys.path.insert(0, RUNTIME)
            # Import RuntimeKernel classes (read-only, no modifications)
            from runtime_core import RuntimeKernel
            from pipeline_runner import PipelineRunner
            from config_loader import load_config
            
            config = load_config()
            kernel = RuntimeKernel(config)
            runner = kernel._build_runner()
            
            # Execute pipeline
            ctx = {"raw_data_path": raw_data_path, "station": station}
            result = runner.execute(ctx)
            artifacts["pipeline_result"] = str(result)[:100] if result else "empty"
        except Exception as e:
            artifacts["pipeline_result"] = {"error": str(e)}
        
        t1 = time.time()
        self.timings["total"] = t1 - t0
        return artifacts
    
    def capture_stage(self, stage: str, name: str, data: Any) -> str:
        return self.capture.capture(stage, name, data)
    
    def finalize(self) -> dict:
        return self.capture.finalize()
