#!/usr/bin/env python3
"""Fix sidebar nav (dedup + add missing pages) and add switch cases."""
import os

p = r"d:\opt\pimes\laws-ops-center\frontend\js\loc.js"
data = open(p, encoding="utf-8").read()

# 1. Dedup nav items with same page
import re
seen_navs = set()
new_lines = []
for line in data.split("\n"):
    m = re.search(r'data-page="([^"]+)"', line)
    if m and "nav-item" in line:
        page = m.group(1)
        if page in seen_navs:
            continue  # skip duplicate
        seen_navs.add(page)
    new_lines.append(line)
data = "\n".join(new_lines)

# 2. Add missing nav items after the Stations line
# Check if timeline/resources/export are in sidebar
if 'data-page="timeline"' not in data:
    data = data.replace(
        'data-page="stations" onclick="LOC.navigate(\'stations\')"',
        'data-page="stations" onclick="LOC.navigate(\'stations\')">\\u25CF Stations</div>\n'
        '          <div class="nav-item" data-page="timeline" onclick="LOC.navigate(\'timeline\')">\\u25AB Timeline</div>'
    )
if 'data-page="resources"' not in data:
    # Add before Analytics section
    data = data.replace(
        '<div class="sidebar-label">Analytics</div>',
        '<div class="sidebar-label">Monitoring</div>\n'
        '          <div class="nav-item" data-page="resources" onclick="LOC.navigate(\'resources\')">\\u25A6 Resources</div>\n'
        '          <div class="nav-item" data-page="export" onclick="LOC.navigate(\'export\')">\\u25C8 Export</div>\n'
        '        </div>\n'
        '        <div class="sidebar-section">\n'
        '          <div class="sidebar-label">Analytics</div>'
    )

# 3. Add switch cases for new pages
switch_cases = {
    'case "stations":': 'case "stations":',
    'case "timeline":': 'case "timeline":',
    'case "resources":': 'case "resources":',
    'case "export":': 'case "export":',
}

if 'case "stations":' not in data:
    data = data.replace(
        'case "analytics":',
        'case "analytics":\n        case "stations":\n        case "timeline":\n        case "resources":\n        case "export":'
    )

# Now fix the switch - each case needs its own render call
# Actually the switch/case with fall-through won't work for individual renders
# Fix by making separate cases
data = data.replace(
    'case "analytics":\n        case "stations":\n        case "timeline":\n        case "resources":\n        case "export":\n          await this.renderAnalytics(main); break;',
    """case "analytics": await this.renderAnalytics(main); break;
        case "stations": await this.renderStations(main); break;
        case "timeline": await this.renderTimeline(main); break;
        case "resources": await this.renderResources(main); break;
        case "export": await this.renderExport(main); break;"""
)

# 4. Add new pages to auto-refresh list
old_refresh = '["executive", "services", "analytics"]'
new_refresh = '["executive", "services", "analytics", "stations", "resources"]'
data = data.replace(old_refresh, new_refresh)

# 5. Fix remaining duplicate lines for nav-items with the same icon
# Dedup any remaining consecutive identical nav items
lines = data.split("\n")
final_lines = []
for i, line in enumerate(lines):
    if "nav-item" in line and "data-page=" in line:
        # Check if next line is same page
        if i + 1 < len(lines) and "nav-item" in lines[i + 1]:
            m1 = re.search(r'data-page="([^"]+)"', line)
            m2 = re.search(r'data-page="([^"]+)"', lines[i + 1])
            if m1 and m2 and m1.group(1) == m2.group(1):
                continue  # skip this line, next one is same
    final_lines.append(line)
data = "\n".join(final_lines)

open(p, "w", encoding="utf-8").write(data)
print("Fixed sidebar + switch cases")
print("Lines:", len(data.splitlines()))

# Quick sanity check
for page in ["stations", "timeline", "resources", "export"]:
    has_nav = f'data-page="{page}"' in data
    has_case = f'case "{page}"' in data
    has_render = f'render{page.title()}' in data
    print(f"  {page}: nav={has_nav} case={has_case} render={has_render}")
