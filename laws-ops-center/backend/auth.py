import jwt
import hashlib
from datetime import datetime, timedelta
from pathlib import Path
from fastapi import Request, HTTPException
import yaml

CONFIG_PATH = Path(__file__).parent.parent / 'loc.yaml'

def _load_config():
    with open(CONFIG_PATH) as f:
        return yaml.safe_load(f)

def create_token(user_id: str, role: str) -> str:
    cfg = _load_config()
    payload = {
        'sub': user_id,
        'role': role,
        'exp': datetime.utcnow() + timedelta(hours=24),
        'iat': datetime.utcnow(),
    }
    return jwt.encode(payload, cfg['auth']['secret'], algorithm='HS256')

def decode_token(token: str) -> dict | None:
    try:
        cfg = _load_config()
        return jwt.decode(token, cfg['auth']['secret'], algorithms=['HS256'])
    except jwt.InvalidTokenError:
        return None

ROLE_HIERARCHY = {'viewer': 0, 'operator': 1, 'auditor': 2}

def has_role(user_role: str, required_role: str) -> bool:
    return ROLE_HIERARCHY.get(user_role, -1) >= ROLE_HIERARCHY.get(required_role, 999)

def get_current_user(request: Request) -> dict | None:
    token = request.cookies.get('loc_token')
    if not token:
        auth = request.headers.get('Authorization', '')
        if auth.startswith('Bearer '):
            token = auth[7:]
    return decode_token(token) if token else None

def require_auth(request: Request) -> dict:
    user = get_current_user(request)
    if not user:
        raise HTTPException(401, 'Not authenticated')
    return user

def require_role(request: Request, role: str) -> dict:
    user = require_auth(request)
    if not has_role(user['role'], role):
        raise HTTPException(403, f"Role '{role}' required")
    return user
