"""
Milestone 1 — Environment Audit for Ubuntu RC1.
"""
from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


def audit() -> dict:
    info: dict[str, Any] = {}
    info["os"] = platform.system()
    info["os_version"] = platform.version()
    info["os_release"] = platform.release()

    # Ubuntu specific
    try:
        with open("/etc/os-release") as f:
            for line in f:
                if "=" in line:
                    k, v = line.strip().split("=", 1)
                    info[f"os_{k.lower()}"] = v.strip('"')
    except Exception:
        info["os_name"] = platform.system()

    info["hostname"] = platform.node()
    info["cpu"] = platform.processor()
    info["machine"] = platform.machine()
    info["cpu_count"] = os.cpu_count()

    # RAM
    try:
        import psutil
        info["ram_total_gb"] = round(psutil.virtual_memory().total / 1024**3, 2)
        info["ram_available_gb"] = round(psutil.virtual_memory().available / 1024**3, 2)
        info["swap_total_gb"] = round(psutil.swap_memory().total / 1024**3, 2) if hasattr(psutil, 'swap_memory') else 0
    except Exception:
        pass

    # Disk
    info["disk"] = {}
    for p in ["/", "/opt", "/mnt", "/home"]:
        try:
            usage = shutil.disk_usage(p)
            info["disk"][p] = {
                "total_gb": round(usage.total / 1024**3, 2),
                "free_gb": round(usage.free / 1024**3, 2),
            }
        except Exception:
            pass

    # GPU / CUDA
    try:
        import torch
        info["torch_version"] = torch.__version__
        info["cuda_available"] = torch.cuda.is_available()
        if torch.cuda.is_available():
            info["cuda_version"] = torch.version.cuda
            info["cudnn_version"] = torch.backends.cudnn.version() if hasattr(torch.backends, 'cudnn') else 0
            info["gpu_name"] = torch.cuda.get_device_name(0)
            info["gpu_memory_gb"] = round(torch.cuda.get_device_properties(0).total_memory / 1024**3, 2)
    except Exception:
        info["torch_version"] = "not installed"

    info["python_version"] = sys.version
    info["python_path"] = sys.executable

    # Conda
    info["conda_env"] = os.environ.get("CONDA_DEFAULT_ENV", "")
    info["conda_prefix"] = os.environ.get("CONDA_PREFIX", "")

    # Network
    info["timezone"] = os.environ.get("TZ", "")
    try:
        import time
        info["timezone_utc_offset"] = time.timezone // 3600
    except Exception:
        pass

    # System limits
    try:
        import resource
        info["file_limit"] = resource.getrlimit(resource.RLIMIT_NOFILE)[0]
    except Exception:
        pass

    info["env_vars"] = {}
    for v in ["PATH", "LD_LIBRARY_PATH", "CUDA_VISIBLE_DEVICES", "OMP_NUM_THREADS", "MKL_NUM_THREADS"]:
        info["env_vars"][v] = os.environ.get(v, "(not set)")

    return info


def generate_report(info: dict) -> str:
    lines = [
        "# ENVIRONMENT AUDIT (Ubuntu)",
        "",
        "## System",
        "",
        f"- OS: {info.get('os_name', info.get('os', '?'))} {info.get('os_version', '')}",
        f"- Hostname: {info.get('hostname', '?')}",
        f"- CPU: {info.get('cpu', '?')} ({info.get('cpu_count', '?')} cores)",
        f"- RAM: {info.get('ram_total_gb', '?')} GB (avail: {info.get('ram_available_gb', '?')} GB)",
        f"- Swap: {info.get('swap_total_gb', '?')} GB",
        f"- Python: {info.get('python_version', '?')[:50]}",
        f"- Conda: {info.get('conda_env', '(none)')}",
        "",
        "## GPU / CUDA",
        "",
        f"- Torch: {info.get('torch_version', 'N/A')}",
        f"- CUDA: {info.get('cuda_version', 'N/A')} (available: {info.get('cuda_available', False)})",
        f"- cuDNN: {info.get('cudnn_version', 'N/A')}",
        f"- GPU: {info.get('gpu_name', 'N/A')} ({info.get('gpu_memory_gb', '?')} GB)",
        "",
        "## Disk",
        "",
        "| Mount | Total (GB) | Free (GB) |",
        "|-------|-----------|----------|",
    ]
    for mount, d in info.get("disk", {}).items():
        lines.append(f"| {mount} | {d['total_gb']} | {d['free_gb']} |")

    lines.extend([
        "",
        "## System Limits",
        "",
        f"- File limit: {info.get('file_limit', '?')}",
        f"- Timezone: {info.get('timezone', '?')} (UTC{info.get('timezone_utc_offset', '?'):+d})",
        "",
        "## Environment",
        "",
    ])
    for k, v in info.get("env_vars", {}).items():
        lines.append(f"- `{k}`: {v}")

    lines.append("")
    return "\n".join(lines)
