#!/usr/bin/env python3
"""
Add GZipMiddleware to FastAPI app.py — surgical fix.
Run ON THE SERVER.
"""
import sys

APP = "/opt/pimes/web/app.py"

with open(APP, "r") as f:
    code = f.read()

original = len(code)

# Fix 1: Add GZipMiddleware import
old_import = "from fastapi.staticfiles import StaticFiles"
new_import = "from fastapi.middleware.gzip import GZipMiddleware\nfrom fastapi.staticfiles import StaticFiles"

if "GZipMiddleware" in code:
    print("[SKIP] GZipMiddleware import already present")
elif old_import in code:
    code = code.replace(old_import, new_import, 1)
    print("[OK] GZipMiddleware import added")
else:
    print("[FAIL] Cannot find import anchor")
    sys.exit(1)

# Fix 2: Add middleware to app
old_app = 'app = FastAPI('
new_app = 'app = FastAPI('

if "app.add_middleware(GZipMiddleware" in code:
    print("[SKIP] GZipMiddleware already added")
elif old_app in code:
    # Find app = FastAPI(...) block end and add middleware after it
    # Strategy: find "app = FastAPI(" and insert middleware after the closing paren+comma pattern
    idx = code.find(old_app)
    # Find the end of the FastAPI() constructor
    paren_depth = 0
    end_idx = idx
    started = False
    for i in range(idx, len(code)):
        if code[i] == '(':
            paren_depth += 1
            started = True
        elif code[i] == ')':
            paren_depth -= 1
            if started and paren_depth == 0:
                end_idx = i + 1
                break
    
    # Check what follows: could be \n, comma, etc
    rest = code[end_idx:end_idx+10]
    print("After FastAPI(): %r" % rest)
    
    # Insert middleware after app = FastAPI(...)
    middleware_line = "\napp.add_middleware(GZipMiddleware, minimum_size=1000)\n"
    code = code[:end_idx] + middleware_line + code[end_idx:]
    print("[OK] GZipMiddleware added (minimum_size=1000)")
else:
    print("[FAIL] Cannot find app = FastAPI(")
    sys.exit(1)

with open(APP, "w") as f:
    f.write(code)

print("File: %d -> %d chars (+%d)" % (original, len(code), len(code) - original))
print("[DONE]")
