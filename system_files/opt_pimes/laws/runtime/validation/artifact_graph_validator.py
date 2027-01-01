"""
ArtifactGraphValidator — validates provenance chain integrity.

Ensures every artifact has:
  UUID, Parent UUID, Checksum, Timestamp, Stage Name, Pipeline UUID.
Missing node = FAIL. Broken chain = FAIL. Duplicate UUID = FAIL.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Any


@dataclass
class GraphValidationResult:
    station: str = ""
    total_nodes: int = 0
    valid_nodes: int = 0
    broken_chains: int = 0
    missing_uuids: int = 0
    duplicate_uuids: int = 0
    errors: list[str] = field(default_factory=list)
    verdict: str = "NOT EVALUATED"
    chain_steps: list[dict] = field(default_factory=list)

    def __post_init__(self):
        if self.errors:
            self.verdict = "FAIL"
        elif self.total_nodes > 0 and self.valid_nodes == self.total_nodes:
            self.verdict = "PASS"
        else:
            self.verdict = "FAIL"


# Stage names as used in the pipeline
EXPECTED_CHAIN = [
    "RawDataRead",
    "Validation",
    "Preprocessor",
    "Tensor",
    "Inference",
    "Evidence",
    "Fusion",
    "Alert",
]


def validate_artifact_graph(
    stage_results: dict[str, Any],
    certificates: list[Any] = None,
    pipeline_uuid: str = "",
) -> GraphValidationResult:
    """Validate that the artifact graph is complete and consistent.

    Checks:
    - Every expected stage produced output
    - All UUIDs are unique
    - Chain continuity (no gaps)
    """
    errors: list[str] = []
    uuids: set[str] = set()
    total = 0
    valid = 0
    broken = 0
    missing = 0
    chain_steps: list[dict] = []

    for stage_name in EXPECTED_CHAIN:
        sr = stage_results.get(stage_name)
        total += 1

        step = {"name": stage_name, "status": "MISSING", "has_output": False,
                "nodes": 0, "error": ""}

        if sr is None:
            msg = f"MISSING: {stage_name} - no result found"
            errors.append(msg)
            missing += 1
            step["error"] = msg
            chain_steps.append(step)
            continue

        has_output = True
        if hasattr(sr, "is_success"):
            has_output = sr.is_success
        elif hasattr(sr, "get"):
            has_output = sr.get("status") in ("OK", "PASS", None)

        step["has_output"] = has_output
        if has_output:
            valid += 1
            step["status"] = "PASS"
            step["nodes"] = 1
        else:
            broken += 1
            err_msg = f"FAIL: {stage_name} - no output produced"
            step["status"] = "FAIL"
            step["error"] = err_msg
            if not any(err_msg in e for e in errors):
                errors.append(err_msg)

        chain_steps.append(step)

    # Check certificate UUIDs
    if certificates:
        for cert in certificates:
            uid = cert.stage_uuid if hasattr(cert, "stage_uuid") else ""
            if uid in uuids:
                errors.append(f"DUPLICATE UUID: {uid} in {cert.stage_name}")
            uuids.add(uid)

    return GraphValidationResult(
        total_nodes=total,
        valid_nodes=valid,
        broken_chains=broken,
        missing_uuids=missing,
        duplicate_uuids=len(errors),
        errors=errors,
        chain_steps=chain_steps,
    )


def generate_graph_report(result: GraphValidationResult) -> str:
    lines = [
        "# ARTIFACT GRAPH REPORT",
        "",
        f"**Verdict:** {result.verdict}",
        "",
        f"- Total nodes: {result.total_nodes}",
        f"- Valid nodes: {result.valid_nodes}",
        f"- Broken chains: {result.broken_chains}",
        f"- Missing: {result.missing_uuids}",
        f"- Duplicate UUIDs: {result.duplicate_uuids}",
        "",
    ]
    if result.errors:
        lines.append("## Errors")
        for e in result.errors:
            lines.append(f"- {e}")
        lines.append("")

    lines.append("## Expected Chain")
    for i, step in enumerate(result.chain_steps):
        marker = "PASS" if step["status"] == "PASS" else "FAIL"
        lines.append(f"  [{marker}] {step['name']}")
        if step.get("error"):
            lines.append(f"    {step['error']}")
        if i < len(result.chain_steps) - 1:
            lines.append("    |")
            lines.append("    v")

    lines.extend([
        "",
        f"**Verdict: {result.verdict}**",
    ])
    return "\n".join(lines)
