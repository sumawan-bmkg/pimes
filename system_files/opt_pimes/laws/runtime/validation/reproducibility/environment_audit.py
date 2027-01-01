"""
Environment Audit — inspect Python, CUDA, PyTorch, BLAS, seeds.
"""
from __future__ import annotations

import os
import platform
import random
import sys
from datetime import datetime, timezone
from pathlib import Path


def audit(sys_info: dict | None = None) -> dict:
    info = sys_info or {}

    info.update({
        "python_version": sys.version.split()[0],
        "python_full": sys.version,
        "os": platform.system(),
        "os_version": platform.version(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "hostname": platform.node(),
    })

    # Environment variables affecting determinism
    for var in [
        "CUBLAS_WORKSPACE_CONFIG", "CUDA_VISIBLE_DEVICES",
        "OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS",
        "OMP_WAIT_POLICY", "OMP_PROC_BIND", "OMP_PLACES",
        "TF_DETERMINISTIC_OPS", "CUDNN_DETERMINISTIC",
        "HOROVOD_FUSION_THRESHOLD", "NCCL_DEBUG",
        "PYTHONHASHSEED",
    ]:
        info[var] = os.environ.get(var, "(not set)")

    # Seeds
    info["random_seed"] = 0
    info["numpy_seed"] = None
    info["torch_seed"] = None
    info["cuda_seed"] = None

    try:
        import random
        info["random_seed"] = 0  # We manually seed to 0
    except Exception:
        pass

    try:
        import numpy as np
        np_seed = np.random.get_state()[1][0] if hasattr(np.random, 'get_state') else None
        info["numpy_seed"] = int(np_seed) if np_seed else None
    except Exception:
        pass

    try:
        import torch
        info["torch_version"] = torch.__version__
        info["torch_seed"] = torch.initial_seed()
        info["cuda_available"] = torch.cuda.is_available()
        info["cudnn_enabled"] = torch.backends.cudnn.enabled
        info["cudnn_benchmark"] = torch.backends.cudnn.benchmark
        info["cudnn_deterministic"] = torch.backends.cudnn.deterministic
        info["deterministic_algorithms"] = torch.are_deterministic_algorithms_enabled()
        info["num_threads"] = torch.get_num_threads()
        info["num_interop_threads"] = torch.get_num_interop_threads()

        if torch.cuda.is_available():
            info["cuda_version"] = torch.version.cuda
            info["cudnn_version"] = torch.backends.cudnn.version()
            info["cuda_device"] = torch.cuda.get_device_name(0)
            info["cuda_seed"] = torch.cuda.initial_seed()
    except Exception:
        pass

    info["audit_timestamp"] = datetime.now(timezone.utc).isoformat()
    return info


def generate_report(info: dict) -> str:
    lines = [
        "# ENVIRONMENT AUDIT",
        "",
        f"**Generated:** {info.get('audit_timestamp', '')}",
        "",
        "## System",
        "",
        f"- OS: {info.get('os', '')} {info.get('os_version', '')}",
        f"- Machine: {info.get('machine', '')}",
        f"- Processor: {info.get('processor', '')}",
        f"- Python: {info.get('python_version', '')}",
        "",
        "## PyTorch / CUDA",
        "",
        f"- PyTorch: {info.get('torch_version', 'N/A')}",
        f"- CUDA Available: {info.get('cuda_available', False)}",
        f"- CUDA Version: {info.get('cuda_version', 'N/A')}",
        f"- cuDNN Version: {info.get('cudnn_version', 'N/A')}",
        f"- GPU: {info.get('cuda_device', 'N/A')}",
        "",
        "## Determinism Settings",
        "",
        f"- cuDNN Enabled: {info.get('cudnn_enabled', 'N/A')}",
        f"- cuDNN Benchmark: {info.get('cudnn_benchmark', 'N/A')}",
        f"- cuDNN Deterministic: {info.get('cudnn_deterministic', 'N/A')}",
        f"- Deterministic Algorithms: {info.get('deterministic_algorithms', 'N/A')}",
        f"- Threads: {info.get('num_threads', 'N/A')}",
        f"- Interop Threads: {info.get('num_interop_threads', 'N/A')}",
        "",
        "## Seeds",
        "",
        f"- Python Random: {info.get('random_seed', 'N/A')}",
        f"- NumPy: {info.get('numpy_seed', 'N/A')}",
        f"- PyTorch: {info.get('torch_seed', 'N/A')}",
        f"- CUDA: {info.get('cuda_seed', 'N/A')}",
        "",
        "## Environment Variables",
        "",
    ]
    for var in [
        "CUBLAS_WORKSPACE_CONFIG", "OMP_NUM_THREADS", "MKL_NUM_THREADS",
        "PYTHONHASHSEED", "OMP_WAIT_POLICY", "OMP_PROC_BIND",
    ]:
        lines.append(f"- `{var}`: {info.get(var, '(not set)')}")
    lines.append("")
    return "\n".join(lines)
