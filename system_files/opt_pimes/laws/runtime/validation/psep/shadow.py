"""Shadow Mode — 14-day parallel running."""
import os, json, datetime, time
from config import PSEP_DIR, save_json, load_json, now_utc

SHADOW_DAYS = 14

class ShadowMode:
    """Shadow mode orchestrator. RuntimeKernel runs parallel, no production output."""
    
    def __init__(self):
        self.shadow_dir = os.path.join(PSEP_DIR, "shadow")
        self.state_path = os.path.join(self.shadow_dir, "state.json")
        os.makedirs(self.shadow_dir, exist_ok=True)
        self.state = load_json(self.state_path) or {
            "status": "PENDING", "start": None, "days_completed": 0,
            "total_days": SHADOW_DAYS, "cycles": [], "drift": [],
        }
    
    def start(self):
        self.state["status"] = "RUNNING"
        self.state["start"] = now_utc()
        self._save()
    
    def record_cycle(self, cycle_data: dict):
        self.state["cycles"].append(cycle_data)
        self.state["days_completed"] = len(self.state["cycles"])
        self._save()
    
    def record_drift(self, drift_metric: dict):
        self.state["drift"].append(drift_metric)
        self._save()
    
    def is_complete(self) -> bool:
        return self.state["days_completed"] >= self.state["total_days"]
    
    def score(self) -> float:
        if not self.state["drift"]:
            return 0.0
        # Simple drift score: average of 1 - abs(drift)
        scores = []
        for d in self.state["drift"]:
            val = min(abs(d.get("prediction_diff", 0)), 1)
            scores.append(1 - val)
        return (sum(scores) / len(scores)) * 100 if scores else 0
    
    def get_report(self) -> dict:
        return {
            "status": self.state["status"],
            "start": self.state["start"],
            "days_completed": self.state["days_completed"],
            "total_days": self.state["total_days"],
            "cycle_count": len(self.state["cycles"]),
            "drift_count": len(self.state["drift"]),
            "shadow_score": self.score(),
            "complete": self.is_complete(),
        }
    
    def _save(self):
        save_json(self.state_path, self.state)
