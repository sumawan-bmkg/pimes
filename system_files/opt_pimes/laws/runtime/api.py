"""
PIMES Runtime API V2 — with RuntimeKernel integration.

Preserves all existing endpoints.  Adds /kernel.
"""
from datetime import datetime

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import PlainTextResponse

import service_config as cfg

from api_responses import success, failure
from auth import verify_api_key
from health_check import run_health_check
from repository import RuntimeRepository
from monitor import RuntimeMonitor
from metrics import RuntimeMetrics

from core.runtime_kernel import RuntimeKernel


app = FastAPI(
    title="PIMES Runtime API",
    version=cfg.RUNTIME_VERSION,
)

repo = RuntimeRepository()
monitor = RuntimeMonitor()
metrics = RuntimeMetrics()
kernel = RuntimeKernel()


@app.get("/")
def root():
    return success({
        "service": "PIMES Runtime",
        "version": cfg.RUNTIME_VERSION,
        "model": cfg.MODEL_VERSION,
        "time": datetime.utcnow().isoformat(),
    })


@app.get("/health")
def api_health():
    report = run_health_check(
        checkpoint_path=cfg.CHECKPOINT_PATH,
        stations_csv=cfg.STATIONS_CSV,
        prior_directory=cfg.PRIOR_DIRECTORY,
        output_directory=cfg.OUTPUT_DIRECTORY,
    )
    return success(report)


@app.get(
    "/latest",
    dependencies=[Depends(verify_api_key)],
)
def latest():
    batch = repo.get_latest_batch()
    if batch is None:
        raise HTTPException(status_code=404, detail="No batch available.")
    return success(batch)


@app.get(
    "/statistics",
    dependencies=[Depends(verify_api_key)],
)
def statistics():
    return success(repo.get_statistics())


@app.get(
    "/batches",
    dependencies=[Depends(verify_api_key)],
)
def batches(limit: int = 20):
    return success(repo.get_batches(limit))


@app.get(
    "/predictions",
    dependencies=[Depends(verify_api_key)],
)
def predictions(limit: int = 200):
    return success(repo.get_latest_predictions(limit))


@app.get(
    "/monitor",
    dependencies=[Depends(verify_api_key)],
)
def monitor_endpoint():
    return success(monitor.summary())


@app.get(
    "/prediction/{station}",
    dependencies=[Depends(verify_api_key)],
)
def prediction(station: str):
    item = repo.get_station_prediction(station)
    if item is None:
        raise HTTPException(status_code=404, detail="Station not found.")
    return success(item)


@app.get(
    "/metrics",
    response_class=PlainTextResponse,
)
def metrics_endpoint():
    m = RuntimeMetrics()
    return m.prometheus()


# ── New: RuntimeKernel status ───────────────────────────
@app.get(
    "/kernel",
    dependencies=[Depends(verify_api_key)],
)
def kernel_status():
    """Return kernel status: plugins, stages, service health, uptime."""
    info = {
        "kernel": "accepting",
        "version": cfg.RUNTIME_VERSION,
        "model": cfg.MODEL_VERSION,
        "loaded_stages": list(kernel.stage_registry.names) if hasattr(kernel, 'stage_registry') else [],
        "loaded_plugins": list(kernel.plugin_registry._plugins.keys()) if hasattr(kernel, 'plugin_registry') else [],
        "services": {
            "event_bus": kernel.services.event_bus is not None,
            "cache": kernel.services.cache is not None,
            "metrics": kernel.services.metrics is not None,
        } if hasattr(kernel, 'services') else {},
    }
    return success(info)
