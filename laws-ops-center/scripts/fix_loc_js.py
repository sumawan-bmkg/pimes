#!/usr/bin/env python3
"""Fix JS file — remove stray ```, restore renderInfrastructure."""
import sys
p = r"d:\opt\pimes\laws-ops-center\frontend\js\loc.js"
data = open(p, encoding="utf-8").read()

if '```' in data:
    data = data.replace('```javascript\n', '').replace('```\n', '')
    print("Removed stray ```")

if 'async renderInfrastructure' not in data:
    data = data.replace(
        'async renderGovernance(el) {',
        """async renderInfrastructure(el) {
    el.innerHTML = '<div class="card" style="text-align:center;padding:40px;"><p class="text-muted">Infrastructure metrics coming in Sprint 4</p></div>';
  },

  async renderGovernance(el) {"""
    )
    print("Restored renderInfrastructure")

open(p, "w", encoding="utf-8").write(data)
print("Done")
