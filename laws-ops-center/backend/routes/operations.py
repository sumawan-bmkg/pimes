from fastapi import APIRouter
from db import query, query_scalar

router = APIRouter()


@router.get('/pipeline')
async def pipeline():
    total = await query_scalar('SELECT COUNT(*) FROM pipeline_runs')
    by_status = await query('SELECT status, COUNT(*) as cnt FROM pipeline_runs GROUP BY status ORDER BY cnt DESC')
    recent = await query('SELECT * FROM pipeline_runs ORDER BY created_at DESC LIMIT 20')
    last_hour = await query_scalar("SELECT COUNT(*) FROM pipeline_runs WHERE created_at > NOW() - INTERVAL '1 hour'")
    return {
        'total': total,
        'by_status': by_status,
        'recent': recent,
        'last_hour_count': last_hour,
    }


@router.get('/pipeline/recent')
async def pipeline_recent():
    data = await query('SELECT * FROM pipeline_runs ORDER BY created_at DESC LIMIT 50')
    return {'runs': data}
