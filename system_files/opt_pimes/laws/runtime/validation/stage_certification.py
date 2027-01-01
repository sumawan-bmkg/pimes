"""
Stage Certification — run certification for all stages after a pipeline run.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from core.stage_certificate import StageCertificate


def certify_stages(
    stage_results: dict[str, Any],
    pipeline_uuid: str = "",
    context: Any = None,
) -> list[StageCertificate]:
    """Generate a StageCertificate for every stage in the pipeline.

    Reads stage results and context to build certificates.
    """
    certs: list[StageCertificate] = []

    for stage_name, sr in stage_results.items():
        # Determine input/output data from context
        input_data = None
        output_data = None

        if context is not None:
            # Map stage → context attribute
            attr_map = {
                "RawDataRead": ("raw_data", None),
                "Validation": ("raw_data", "validated_data"),
                "Preprocessor": ("validated_data", "preprocessed_signals"),
                "Tensor": ("preprocessed_signals", "tensor_data"),
                "InferenceInput": ("tensor_data", "prediction_inputs"),
                "Inference": ("tensor_data", "predictions"),
                "PredictionValidator": ("predictions", "validated_predictions"),
                "Evidence": ("validated_predictions", "evidence_list"),
                "Fusion": ("evidence_list", "fusion_result"),
            }
            if stage_name in attr_map:
                in_attr, out_attr = attr_map[stage_name]
                input_data = getattr(context, in_attr, None)
                if out_attr:
                    output_data = getattr(context, out_attr, None)

        cert = StageCertificate.build(
            stage_name=stage_name,
            stage_result=sr,
            input_data=input_data,
            output_data=output_data,
            pipeline_uuid=pipeline_uuid,
        )
        certs.append(cert)

    return certs


def save_certificates(
    certs: list[StageCertificate],
    output_dir: Path,
) -> Path:
    """Save certificates as JSON."""
    output_dir.mkdir(parents=True, exist_ok=True)
    data = [c.to_dict() for c in certs]
    path = output_dir / "stage_certificates.json"
    path.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")
    return path


def generate_certification_report(certs: list[StageCertificate]) -> str:
    """Generate human-readable certification report."""
    lines = [
        "# STAGE CERTIFICATION REPORT",
        "",
        "| Stage | Status | Score | Hash | Time (ms) | Input | Output |",
        "|-------|--------|-------|------|-----------|-------|--------|",
    ]
    for c in certs:
        lines.append(
            f"| {c.stage_name} | {c.status} | {c.scientific_score:.1f}% "
            f"| `{c.scientific_hash[:12]}` | {c.execution_time_ms:.0f} "
            f"| {c.input_count} | {c.output_count} |"
        )

    pass_count = sum(1 for c in certs if c.status == "PASS")
    total = len(certs)
    verdict = "PASS" if pass_count == total else "FAIL"
    lines.extend(["", f"**{pass_count}/{total} stages PASS — Verdict: {verdict}**", ""])
    return "\n".join(lines)
