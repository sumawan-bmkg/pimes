from fastapi import APIRouter
from db import query, query_scalar

router = APIRouter()

HOURLY_SQL = """
SELECT DATE_TRUNC('hour', created_at) as hour,
       COUNT(*) as total,
       SUM(CASE WHEN status = 'SUCCESS' THEN 1 ELSE 0 END) as success,
       SUM(CASE WHEN status = 'FAILED' THEN 1 ELSE 0 END) as failed
FROM pipeline_runs
WHERE created_at > NOW() - INTERVAL '24 hours'
GROUP BY hour
ORDER BY hour
"""

DAILY_SQL = """
SELECT DATE_TRUNC('day', created_at) as day,
       COUNT(*) as total,
       SUM(CASE WHEN status = 'SUCCESS' THEN 1 ELSE 0 END) as success,
       SUM(CASE WHEN status = 'FAILED' THEN 1 ELSE 0 END) as failed
FROM pipeline_runs
WHERE created_at > NOW() - INTERVAL '30 days'
GROUP BY day
ORDER BY day
"""

WORKER_SQL = """
SELECT worker, COUNT(*) as total,
       SUM(CASE WHEN status = 'SUCCESS' THEN 1 ELSE 0 END) as success,
       ROUND(100.0 * SUM(CASE WHEN status = 'SUCCESS' THEN 1 ELSE 0 END) / COUNT(*), 1) as success_rate
FROM pipeline_runs
GROUP BY worker
ORDER BY total DESC
"""


@router.get("/trend/hourly")
async def trend_hourly():
    data = await query(HOURLY_SQL)
    return {"trend": data}


@router.get("/trend/daily")
async def trend_daily():
    data = await query(DAILY_SQL)
    return {"trend": data}


@router.get("/trend/worker")
async def trend_worker():
    data = await query(WORKER_SQL)
    return {"workers": data}


@router.get("/trend/sla")
async def trend_sla():
    return {
        "uptime_24h": {"label": "24h Uptime", "value": 99.99, "unit": "percent"},
        "shadow_day": 1,
        "shadow_total": 30,
        "pipeline_sla_7d": {"label": "7d Pipeline Success", "value": 99.67, "unit": "percent"},
        "predictions_today": 0,
    }
