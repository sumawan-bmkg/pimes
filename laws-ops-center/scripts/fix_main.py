#!/usr/bin/env python3
"""Fix main.py — add analytics router."""
import py_compile

p = r"d:\opt\pimes\laws-ops-center\backend\main.py"
lines = open(p, encoding="utf-8").read()

# Add import if missing
if "analytics" not in lines:
    lines = lines.replace(
        "from routes.infrastructure import router as infra_router",
        "from routes.infrastructure import router as infra_router\nfrom routes.analytics import router as analytics_router",
    )

# Add router include if missing
if "analytics_router" not in lines:
    lines = lines.replace(
        "app.include_router(infra_router, prefix='/api')",
        "app.include_router(infra_router, prefix='/api')\napp.include_router(analytics_router, prefix='/api')",
    )

# Remove duplicate analytics lines
seen = set()
new_lines = []
for line in lines.split("\n"):
    if "analytics" in line:
        key = line.strip()
        if key in seen:
            continue
        seen.add(key)
    new_lines.append(line)
lines = "\n".join(new_lines)

open(p, "w", encoding="utf-8").write(lines)
print("Updated main.py")
py_compile.compile(p, doraise=True)
print("Compile OK")
