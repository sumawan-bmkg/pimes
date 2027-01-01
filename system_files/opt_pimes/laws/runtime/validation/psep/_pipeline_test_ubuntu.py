#!/usr/bin/env python3
"""Full pipeline test - runs on Ubuntu."""
import sys, os, json

sys.path = [os.path.dirname(__file__)] + sys.path

# Force clear any cached import
for k in list(sys.modules.keys()):
    if 'legacy_wiring' in k:
        del sys.modules[k]

from legacy_wiring import LegacyPipelineRunner

runner = LegacyPipelineRunner()
result = runner.run("/opt/pimes/data/raw/ALR/S260611.ALR", "ALR")

print(json.dumps({
    "reader": result.get("reader"),
    "signal": result.get("signal"),
    "tensor": result.get("tensor"),
    "inference": result.get("inference"),
    "timing": result.get("timing"),
    "artifact_count": len(result.get("artifacts", [])),
    "artifacts_simple": [{"stage": a["stage"], "name": a["name"]} for a in result.get("artifacts", [])],
}, indent=2))
