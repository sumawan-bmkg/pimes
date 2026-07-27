#!/usr/bin/env python3
"""Fix auth — add middleware + correct token field."""
import os

p = r"d:\opt\pimes\laws-ops-center\backend\main.py"
data = open(p, encoding="utf-8").read()

# Add auth middleware import at top
old_imports = "from fastapi import FastAPI, Request"
new_imports = "from fastapi import FastAPI, Request, HTTPException"
data = data.replace(old_imports, new_imports)

# Add middleware + public paths list after include_routers
marker = "# --- Auth ---"
middleware_code = """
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

"""

data = data.replace(marker, marker + middleware_code)

# Fix login to return both token and access_token for backward compat
old_login = "resp = JSONResponse({'token': token, 'user': username, 'role': role})"
new_login = "resp = JSONResponse({'token': token, 'access_token': token, 'user': username, 'role': role})"
data = data.replace(old_login, new_login)

# Fix verify endpoint to use request.state.user
old_verify = """@app.get('/api/auth/verify')
async def verify(request: Request):
    user = auth.get_current_user(request)
    if user:
        return {'authenticated': True, 'user': user['sub'], 'role': user['role']}
    return {'authenticated': False}"""
new_verify = """@app.get('/api/auth/verify')
async def verify(request: Request):
    user = getattr(request.state, 'user', None)
    if user:
        return {'authenticated': True, 'user': user['sub'], 'role': user['role']}
    return {'authenticated': False}"""
data = data.replace(old_verify, new_verify)

open(p, "w", encoding="utf-8").write(data)

import py_compile
py_compile.compile(p, doraise=True)
print("Fixed main.py — auth middleware installed")
print("Login returns both token and access_token")
