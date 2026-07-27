#!/usr/bin/env python3
"""Update executive.py — add service health port probes + /api/services."""
import os

base = r"d:\opt\pimes\laws-ops-center\backend\routes"

code = """from fastapi import APIRouter
from db import query, query_scalar
import socket

router = APIRouter()


SERVICES = [
    {"name": "PostgreSQL", "port": 5432, "desc": "port 5432"},
    {"name": "Inference", "port": 8000, "desc": "port 8000"},
    {"name": "Backend", "port": 8500, "desc": "port 8500"},
    {"name": "Redis", "port": 6379, "desc": "port 6379"},
    {"name": "LOC", "port": 9000, "desc": "port 9000"},
]


def _check_port(host, port, timeout=1.0):
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(timeout)
        s.connect((host, port))
        s.close()
        return True
    except Exception:
        return False


@router.get("/services")
async def services():
    result = []
    for svc in SERVICES:
        ok = _check_port("127.0.0.1", svc["port"])
        result.append({"name": svc["name"], "port": svc["port"], "desc": svc["desc"], "status": "up" if ok else "down"})
    return {"services": result, "all_healthy": all(s["status"] == "up" for s in result)}


@router.get("/executive")
async def executive():
    total = await query_scalar("SELECT COUNT(*) FROM pipeline_runs")
    success = await query_scalar("SELECT COUNT(*) FROM pipeline_runs WHERE status = 'SUCCESS'")
    failed = await query_scalar("SELECT COUNT(*) FROM pipeline_runs WHERE status = 'FAILED'")
    last = await query("SELECT status, created_at, error FROM pipeline_runs ORDER BY created_at DESC LIMIT 5")
    predictions = await query_scalar("SELECT COUNT(*) FROM predictions")
    svc_up = sum(1 for s in SERVICES if _check_port("127.0.0.1", s["port"]))
    return {
        "total_runs": total,
        "success_runs": success,
        "failed_runs": failed,
        "success_rate": round(success / total * 100, 2) if total else 0,
        "last_runs": last,
        "total_predictions": predictions,
        "services_up": svc_up,
        "services_total": len(SERVICES),
    }


@router.get("/executive/mini")
async def executive_mini():
    total = await query_scalar("SELECT COUNT(*) FROM pipeline_runs")
    last = await query("SELECT status, created_at FROM pipeline_runs ORDER BY created_at DESC LIMIT 1")
    success = await query_scalar("SELECT COUNT(*) FROM pipeline_runs WHERE status = 'SUCCESS'")
    svc_up = sum(1 for s in SERVICES if _check_port("127.0.0.1", s["port"]))
    return {
        "total": total,
        "success": success,
        "rate": round(success / total * 100, 1) if total else 0,
        "last_status": last[0]["status"] if last else None,
        "last_time": last[0]["created_at"].isoformat() if last and last[0].get("created_at") else None,
        "services_up": svc_up,
        "services_total": len(SERVICES),
    }
"""

path = os.path.join(base, "executive.py")
with open(path, "w", encoding="utf-8") as f:
    f.write(code)
print("Wrote executive.py")

import py_compile
py_compile.compile(path, doraise=True)
print("Compile OK")
