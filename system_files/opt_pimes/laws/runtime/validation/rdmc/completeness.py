"""Data completeness — per-station heatmap."""
from config import RDMC_DIR, log, save_json
from collections import defaultdict, Counter

def build(catalog):
    pimes = ["ALR","AMB","CLP","GTO","KPY","LPS","LUT","LWA","LWK",
             "MLB","PLU","ROT","SBG","SCN","SKB","SMI","SRG","SRO",
             "TNT","TRD","TRT","YOG"]
    heatmap = {}
    for st in pimes:
        years = Counter()
        for e in catalog["entries"]:
            if st not in e["path"]: continue
            for part in e["path"].split("/"):
                if part.isdigit() and len(part) == 4:
                    years[part] += 1
        if years:
            heatmap[st] = dict(sorted(years.items()))
    save_json("DATA_COMPLETENESS.json", heatmap)
    log("Data completeness: %d stations" % len(heatmap))
    return heatmap
