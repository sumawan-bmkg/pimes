from fastapi import APIRouter
import os

router = APIRouter()


@router.get('/infrastructure')
async def infrastructure():
    return {
        'cpu_cores': os.cpu_count(),
        'message': 'Infrastructure data will be collected from production API and SSH',
    }
