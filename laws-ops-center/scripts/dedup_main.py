#!/usr/bin/env python3
"""Fix main.py — deduplicate all lines."""
import sys
p = r"d:\opt\pimes\laws-ops-center\backend\main.py"
lines = open(p, encoding="utf-8").readlines()
seen = set()
new_lines = []
for line in lines:
    stripped = line.strip()
    if stripped in seen and ("import" in stripped or "include_router" in stripped):
        continue
    seen.add(stripped)
    new_lines.append(line)
open(p, "w", encoding="utf-8").writelines(new_lines)

import py_compile
py_compile.compile(p, doraise=True)
print("Fixed, Compile OK")
print("Lines:", len(new_lines))
for i, l in enumerate(new_lines, 1):
    if "import" in l or "include_router" in l:
        print(f"  {i}: {l.rstrip()}")
