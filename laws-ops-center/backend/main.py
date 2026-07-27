import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import hashlib
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from db import load_config, get_pool, close_pool
import auth
from routes.executive import router as exec_router
from routes.operations import router as ops_router
from routes.governance import router as gov_router
from routes.infrastructure import router as infra_router
from routes.analytics import router as analytics_router
from routes.sprint5 import router as sprint5_router

FRONTEND_DIR = Path(__file__).resolve().parent.parent / 'frontend'


@asynccontextmanager
async def lifespan(app: FastAPI):
    cfg = load_config()
    print(f'[LOC] Starting on {cfg["server"]["host"]}:{cfg["server"]["port"]}')
    yield
    await close_pool()
    print('[LOC] Shutdown')


app = FastAPI(
    title='LAWS Operations Center',
    version='0.1.0',
    description='Read-only operations monitoring for LAWS V2 Shadow',
    lifespan=lifespan,
)

# --- API routes ---
app.include_router(exec_router, prefix='/api')
app.include_router(ops_router, prefix='/api')
app.include_router(gov_router, prefix='/api')
app.include_router(infra_router, prefix='/api')
app.include_router(analytics_router, prefix='/api')
app.include_router(sprint5_router, prefix='/api')


# --- Auth ---
# --- Auth Middleware ---
AUTH_PUBLIC_PATHS = {
    "/api/auth/login", "/api/auth/verify", "/api/config", "/api/health",
    "/api/export/evidence", "/api/governance", "/api/governance/evidence",
    "/api/governance/summary", "/api/governance/observations",
    "/api/governance/timeline", "/api/governance/decisions",
    "/api/governance/observations",
}

@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    # Public paths pass through
    path = request.url.path
    
    # All /api/ paths except login/config/health need JWT
    if path.startswith("/api/") and path not in AUTH_PUBLIC_PATHS:
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return JSONResponse({"error": "Missing or invalid Authorization header"}, 401)
        token = auth_header[7:]
        user = auth.decode_token(token)
        if not user:
            return JSONResponse({"error": "Invalid or expired token"}, 401)
        # Attach user info to request state
        request.state.user = user
    
    response = await call_next(request)
    return response


@app.post('/api/auth/login')
async def login(request: Request):
    body = await request.json()
    username = body.get('username', '')
    password = body.get('password', '')
    cfg = load_config()
    users = cfg.get('auth', {}).get('users', {})
    if username not in users:
        return JSONResponse({'error': 'Invalid credentials'}, 401)
    expected = users[username].get('password_hash', '')
    if expected:
        if hashlib.sha256(password.encode()).hexdigest() != expected:
            return JSONResponse({'error': 'Invalid credentials'}, 401)
    role = users[username].get('role', 'viewer')
    token = auth.create_token(username, role)
    resp = JSONResponse({'token': token, 'access_token': token, 'user': username, 'role': role})
    resp.set_cookie(key='loc_token', value=token, httponly=True, max_age=86400)
    return resp


@app.get('/api/auth/verify')
async def verify(request: Request):
    user = getattr(request.state, 'user', None)
    if user:
        return {'authenticated': True, 'user': user['sub'], 'role': user['role']}
    return {'authenticated': False}


@app.get('/api/config')
async def get_config():
    cfg = load_config()
    return {
        'shadow_day': cfg['shadow']['start_date'],
        'shadow_days': cfg['shadow']['days'],
        'version': '0.1.0',
    }


@app.get('/api/health')
async def health():
    try:
        pool = await get_pool()
        async with pool.acquire() as conn:
            await conn.fetchval('SELECT 1')
        return {'status': 'ok', 'db': True, 'version': '0.1.0'}
    except Exception as e:
        return {'status': 'error', 'db': False, 'error': str(e)}


# --- Static files ---
app.mount('/static', StaticFiles(directory=str(FRONTEND_DIR)), name='static')


# --- SPA catch-all ---
@app.get('/{full_path:path}')
async def spa(full_path: str):
    if full_path.startswith('api/'):
        return JSONResponse({'error': 'not found'}, 404)
    index = FRONTEND_DIR / 'index.html'
    if not index.exists():
        return HTMLResponse('<h1>Frontend not built</h1>', 500)
    return HTMLResponse(index.read_text(encoding='utf-8'))
