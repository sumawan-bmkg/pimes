"""Evidence package builder. Generates the release structure with manifest."""
import os, json, datetime, shutil
from config import PSEP_DIR, REPORTS_DIR, save_json, now_utc

MANIFEST_SECTIONS = [
    "equivalence", "shadow", "collector", "reports",
    "statistics", "provenance", "artifacts", "hash",
    "dashboard", "burnin", "acceptance", "certificate"
]

class EvidencePackage:
    """Builds the release evidence package."""
    
    def __init__(self, version: str = "0.1.0-rc1"):
        self.version = version
        self.timestamp = now_utc()
        self.release_dir = os.path.join(PSEP_DIR, "release", version)
        self.manifest = {
            "version": version,
            "created": self.timestamp,
            "sections": {},
            "pipeline_hashes": {},
            "scientific_score": None,
            "erb_verdict": None,
        }
        os.makedirs(self.release_dir, exist_ok=True)
    
    def add_section(self, name: str, data: dict):
        if name not in MANIFEST_SECTIONS:
            raise ValueError(f"Unknown section: {name}. Valid: {MANIFEST_SECTIONS}")
        dir_path = os.path.join(self.release_dir, name)
        os.makedirs(dir_path, exist_ok=True)
        path = os.path.join(dir_path, f"{name}.json")
        save_json(path, data)
        self.manifest["sections"][name] = {
            "path": f"{name}/{name}.json",
            "entries": len(data) if isinstance(data, dict) else 0,
            "timestamp": now_utc(),
        }
    
    def set_pipeline_hash(self, legacy: str, runtime: str):
        self.manifest["pipeline_hashes"]["legacy"] = legacy
        self.manifest["pipeline_hashes"]["runtime"] = runtime
        self.manifest["pipeline_hashes"]["equivalent"] = legacy == runtime
    
    def set_scientific_score(self, score: dict):
        self.manifest["scientific_score"] = score
    
    def set_erb_verdict(self, verdict: str, evidence_count: int):
        self.manifest["erb_verdict"] = verdict
        self.manifest["evidence_count"] = evidence_count
    
    def finalize(self):
        save_json(os.path.join(self.release_dir, "manifest.json"), self.manifest)
        return self.manifest
    
    def is_complete(self) -> bool:
        required = ["equivalence", "shadow", "collector", "hash"]
        present = [s for s in required if s in self.manifest["sections"]]
        return len(present) == len(required)
