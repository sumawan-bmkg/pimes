#!/usr/bin/env python3
"""
PSEP Phase 2 — RuntimeKernel Full Wiring.
Calls actual RuntimeKernel production stages. Captures per-stage artifacts.
"""
import os, sys, json, time, numpy as np
import hashlib

RUNTIME = "/opt/pimes/laws/runtime"
PSEP_DIR = os.path.join(RUNTIME, "validation", "psep")
RUNTIME_ARTIFACT_DIR = os.path.join(PSEP_DIR, "dual_execution", "runtime", "stages")
os.makedirs(RUNTIME_ARTIFACT_DIR, exist_ok=True)

# Add runtime to path
if RUNTIME not in sys.path:
    sys.path.insert(0, RUNTIME)
if os.path.join(RUNTIME, "preprocessing_bundle", "core") not in sys.path:
    sys.path.insert(0, os.path.join(RUNTIME, "preprocessing_bundle", "core"))

class Artifact:
    """Deterministic artifact capture."""
    def __init__(self):
        self.manifest = []
    
    def save_npy(self, stage: str, name: str, arr: np.ndarray) -> str:
        path = os.path.join(RUNTIME_ARTIFACT_DIR, stage)
        os.makedirs(path, exist_ok=True)
        fpath = os.path.join(path, f"{name}.npy")
        np.save(fpath, arr)
        h = hashlib.sha256(arr.tobytes()).hexdigest()
        self.manifest.append({"stage": stage, "name": name, "path": fpath,
                              "hash": h, "shape": list(arr.shape), "dtype": str(arr.dtype)})
        return h
    
    def save_json(self, stage: str, name: str, data) -> str:
        path = os.path.join(RUNTIME_ARTIFACT_DIR, stage)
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

class RuntimeKernelRunner:
    """Wraps actual RuntimeKernel pipeline with artifact capture."""
    
    def __init__(self):
        self.artifact = Artifact()
        self.kernel = None
        self.runner = None
        self._init_runtime()
    
    def _init_runtime(self):
        try:
            from runtime_core import RuntimeKernel
            from pipeline_runner import PipelineRunner
            from config_loader import load_config
            
            config = load_config()
            self.kernel = RuntimeKernel(config)
            self.runner = self.kernel._build_runner()
        except Exception as e:
            self._error = str(e)
    
    def run(self, raw_path: str, station: str, kp: float = 2.0, dst: float = -10.0) -> dict:
        """Execute RuntimeKernel pipeline with capture."""
        timing = {}
        result = {"station": station, "raw_path": raw_path}
        
        if self.runner is None:
            result["error"] = f"RuntimeKernel not loaded: {getattr(self, '_error', 'unknown')}"
            return result
        
        t0 = time.time()
        try:
            # Build context
            ctx = {"raw_data_path": raw_path, "station": station}
            
            # Execute each stage
            for stage in self.runner.stages:
                stage_name = stage.__class__.__name__.replace("Stage", "").lower()
                if not stage_name:
                    stage_name = stage.__class__.__name__
                
                try:
                    ctx = stage.execute(ctx)
                    timing[stage_name] = time.time() - t0
                    
                    # Capture stage output if available
                    if "data" in ctx:
                        data = ctx["data"]
                        if isinstance(data, np.ndarray):
                            self.artifact.save_npy(stage_name, f"{station}_output", data)
                        elif isinstance(data, dict):
                            self.artifact.save_json(stage_name, f"{station}_output", data)
                    
                    # Capture signal/tensor specifically
                    for key in ["signal", "pc3", "tensor", "prediction", "fusion", "alert"]:
                        if key in ctx:
                            val = ctx[key]
                            if isinstance(val, np.ndarray):
                                self.artifact.save_npy(stage_name, f"{station}_{key}", val)
                            else:
                                self.artifact.save_json(stage_name, f"{station}_{key}", 
                                    val if isinstance(val, (dict, list)) else str(val))
                    
                except Exception as e:
                    result[f"stage_{stage_name}"] = {"error": str(e)[:200]}
            
            result["status"] = "ok"
            result["stages_completed"] = len(timing)
            
        except Exception as e:
            result["error"] = str(e)[:500]
        
        result["timing"] = timing
        result["artifacts"] = self.artifact.get_manifest()
        return result
