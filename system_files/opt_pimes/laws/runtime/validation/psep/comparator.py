"""Stage-to-stage comparison engine. Reads artifacts, invokes statistics."""
import os, json, numpy as np
from typing import Optional
import statistics as stats
from config import ACCEPTANCE, save_json, load_json, REPORTS_DIR
from hash import PipelineFingerprint, hash_artifact, hash_tensor

STAGES = [
    "raw", "validation", "pc3", "wavelet", "tensor",
    "inference_input", "inference", "prediction_metadata",
    "evidence", "fusion", "alert", "archive", "database"
]

class StageComparison:
    """Compare one stage between Pipeline A and Pipeline B."""
    
    def __init__(self, stage: str, path_a: str, path_b: str):
        self.stage = stage
        self.path_a = path_a
        self.path_b = path_b
        self.results = {"stage": stage, "comparisons": []}
        self.fingerprint_a = PipelineFingerprint(f"legacy_{stage}")
        self.fingerprint_b = PipelineFingerprint(f"runtime_{stage}")
    
    def _load_npy(self, path: str) -> Optional[np.ndarray]:
        try: return np.load(path)
        except: return None
    
    def _load_json(self, path: str) -> Optional[dict]:
        return load_json(path)
    
    def compare_array(self, name: str, arr_a: np.ndarray, arr_b: np.ndarray):
        result = stats.compare_stage(arr_a, arr_b, f"{self.stage}/{name}")
        
        # Hash
        if hasattr(arr_a, 'tobytes'):
            self.fingerprint_a.record_artifact(self.stage, name, arr_a.tobytes())
            self.fingerprint_b.record_artifact(self.stage, name, arr_b.tobytes())
        
        result["hash_a"] = self.fingerprint_a.record_artifact(self.stage, f"{name}_a", arr_a.tobytes())
        result["hash_b"] = self.fingerprint_b.record_artifact(self.stage, f"{name}_b", arr_b.tobytes())
        
        self.results["comparisons"].append(result)
        return result
    
    def compare_scalar(self, name: str, val_a: float, val_b: float):
        result = stats.compare_scalar(val_a, val_b, f"{self.stage}/{name}")
        self.results["comparisons"].append(result)
        return result
    
    def compare_string(self, name: str, str_a: str, str_b: str):
        result = stats.compare_strings(str_a, str_b, f"{self.stage}/{name}")
        self.results["comparisons"].append(result)
        return result
    
    def finalize(self):
        self.results["hash_a_stage"] = self.fingerprint_a.finalize_stage(self.stage)
        self.results["hash_b_stage"] = self.fingerprint_b.finalize_stage(self.stage)
        self.results["hash_identical"] = self.results["hash_a_stage"] == self.results["hash_b_stage"]
        
        # Aggregate pass/fail
        all_pass = all(
            c.get("bit_identical", False) or c.get("identical", False)
            for c in self.results["comparisons"]
            if "bit_identical" in c or "identical" in c
        )
        self.results["pass"] = all_pass
        return self.results

class PipelineComparer:
    """Full pipeline comparison orchestrator."""
    
    def __init__(self, dataset_dir: str, legacy_dir: str, runtime_dir: str):
        self.dataset_dir = dataset_dir
        self.legacy_dir = legacy_dir
        self.runtime_dir = runtime_dir
        self.results = []
        self.fingerprint_legacy = PipelineFingerprint("legacy")
        self.fingerprint_runtime = PipelineFingerprint("runtime")
    
    def compare_all(self) -> dict:
        for stage in STAGES:
            comp = StageComparison(stage, self.legacy_dir, self.runtime_dir)
            
            # Try to load stage artifacts
            arr_a = comp._load_npy(os.path.join(self.legacy_dir, stage, "output.npy"))
            arr_b = comp._load_npy(os.path.join(self.runtime_dir, stage, "output.npy"))
            
            if arr_a is not None and arr_b is not None:
                comp.compare_array("output", arr_a, arr_b)
            
            # Load metadata
            meta_a = comp._load_json(os.path.join(self.legacy_dir, stage, "metadata.json"))
            meta_b = comp._load_json(os.path.join(self.runtime_dir, stage, "metadata.json"))
            
            if meta_a and meta_b:
                for key in set(list(meta_a.keys()) + list(meta_b.keys())):
                    if isinstance(meta_a.get(key), (int, float)):
                        comp.compare_scalar(key, meta_a.get(key, 0), meta_b.get(key, 0))
                    elif isinstance(meta_a.get(key), str):
                        comp.compare_string(key, meta_a.get(key, ""), meta_b.get(key, ""))
            
            comp.finalize()
            self.results.append(comp)
        
        return {
            "dataset": self.dataset_dir,
            "legacy": self.legacy_dir,
            "runtime": self.runtime_dir,
            "stage_results": [r.results for r in self.results],
            "legacy_pipeline_hash": self.fingerprint_legacy.finalize(),
            "stages_compared": len(self.results),
            "stages_passed": sum(1 for r in self.results if r.results.get("pass")),
        }
