"""3-level hashing: Artifact → Stage → Pipeline. Deterministic by design."""
import hashlib, json, os, struct
from config import PSEP_DIR

def hash_artifact(data: bytes, artifact_name: str = "") -> str:
    """Level 1: SHA256 of deterministic artifact content.
    
    Rules:
    - Only hash data bytes. Never hash str(obj) or repr(obj).
    - For tensors: hash .detach().cpu().numpy().tobytes()
    - For dicts: json.dumps(data, sort_keys=True).encode()
    - For lists: sort before hashing if order-independent.
    """
    return hashlib.sha256(data).hexdigest()

def hash_tensor(tensor) -> str:
    """Hash a PyTorch tensor deterministically."""
    import torch
    arr = tensor.detach().cpu().numpy()
    return hashlib.sha256(arr.tobytes()).hexdigest()

def hash_numpy(arr) -> str:
    """Hash numpy array."""
    return hashlib.sha256(arr.tobytes()).hexdigest()

def hash_stage(artifact_hashes: list) -> str:
    """Level 2: SHA256 of sorted artifact hashes in a stage."""
    h = hashlib.sha256()
    for ah in sorted(artifact_hashes):
        h.update(ah.encode())
    return h.hexdigest()

def hash_pipeline(stage_hashes: dict) -> str:
    """Level 3: SHA256 of all stage hashes ordered by stage name."""
    h = hashlib.sha256()
    for stage_name in sorted(stage_hashes.keys()):
        h.update(stage_name.encode())
        h.update(stage_hashes[stage_name].encode())
    return h.hexdigest()

def hash_dict(data: dict) -> str:
    """Hash a dict deterministically."""
    raw = json.dumps(data, sort_keys=True, ensure_ascii=False).encode()
    return hash_artifact(raw, "dict")

class PipelineFingerprint:
    """Manages 3-level hash tracking for a pipeline."""
    
    def __init__(self, pipeline_name: str):
        self.name = pipeline_name
        self.stage_hashes = {}
        self.artifact_log = []
    
    def record_artifact(self, stage: str, artifact_name: str, data: bytes):
        ah = hash_artifact(data, artifact_name)
        self.artifact_log.append({
            "stage": stage, "artifact": artifact_name,
            "hash": ah, "size": len(data)
        })
        return ah
    
    def finalize_stage(self, stage: str) -> str:
        artifacts = [a for a in self.artifact_log if a["stage"] == stage]
        sh = hash_stage([a["hash"] for a in artifacts])
        self.stage_hashes[stage] = sh
        return sh
    
    def finalize(self) -> str:
        return hash_pipeline(self.stage_hashes)
    
    def to_dict(self):
        return {
            "pipeline": self.name,
            "stage_hashes": self.stage_hashes,
            "pipeline_hash": self.finalize(),
            "artifact_count": len(self.artifact_log),
            "artifacts": self.artifact_log,
        }
