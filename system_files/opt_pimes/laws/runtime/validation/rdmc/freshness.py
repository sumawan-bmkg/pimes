"""Data freshness — per-station newest/oldest/gap analysis."""
from config import RDMC_DIR, log, save_json
from collections import defaultdict

def analyze(catalog):
    pimes = ["ALR","AMB","CLP","GTO","KPY","LPS","LUT","LWA","LWK",
             "MLB","PLU","ROT","SBG","SCN","SKB","SMI","SRG","SRO",
             "TNT","TRD","TRT","YOG"]
    by_station = defaultdict(list)
    for e in catalog["entries"]:
        if e.get("is_dir") or e.get("is_link"): continue
        p = e["path"].split("/")
        try:
            idx = [i for i, x in enumerate(p) if x == "DATA"][0]
            station = p[idx+1]
            if station in pimes:
                by_station[station].append(e)
        except: continue

    freshness = {}
    now = time.time()
    for st, files in by_station.items():
        if not files: continue
        mt = [f["mtime"] for f in files if f.get("mtime")]
        if not mt: continue
        freshest = max(mt)
        oldest = min(mt)
        gap = (freshest - oldest) / 86400 if mt else 0
        freshness[st] = {
            "files": len(files),
            "newest_mtime": datetime.fromtimestamp(freshest, tz=timezone.utc).isoformat() if freshest else None,
            "oldest_mtime": datetime.fromtimestamp(oldest, tz=timezone.utc).isoformat() if oldest else None,
            "newest_name": max((f["name"] for f in files if f.get("mtime",0) == freshest), default="?") if freshest else "?",
            "gap_days": round(gap, 1),
            "age_now_hours": round((time.time() - freshest) / 3600, 1) if freshest else None,
        }
    import time
    save_json("DATA_FRESHNESS.json", freshness)
    log("Data freshness: %d stations" % len(freshness))
    return freshness
