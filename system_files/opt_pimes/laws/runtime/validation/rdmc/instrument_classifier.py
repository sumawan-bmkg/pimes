"""Station classification — instrument, capability matrix."""
from config import RDMC_DIR, log, save_json, save_yaml
from collections import defaultdict

def classify(catalog, signatures):
    pimes = ["ALR","AMB","CLP","GTO","KPY","LPS","LUT","LWA","LWK",
             "MLB","PLU","ROT","SBG","SCN","SKB","SMI","SRG","SRO",
             "TNT","TRD","TRT","YOG"]

    bs = defaultdict(lambda: {"files": [], "dirs": [], "years": set(), "depth": 0})
    for e in catalog["entries"]:
        p = e["path"].split("/")
        try:
            idx = [i for i, x in enumerate(p) if x == "DATA"][0]
            station = p[idx+1]
            d = bs[station]
            if e.get("is_dir"): d["dirs"].append(e)
            else: d["files"].append(e)
            d["depth"] = max(d["depth"], e.get("depth", 0))
            for part in p:
                if part.isdigit() and len(part) == 4:
                    d["years"].add(part)
        except: continue

    pimes_matrix, other_matrix = [], []
    all_stations = list(set(list(bs.keys()) + list(signatures.keys())))
    pimes_empty = []
    for st in sorted(all_stations):
        typ = "pimes" if st in pimes else "other"
        d = bs[st]
        sigs = signatures.get(st, [])
        entry = {
            "station": st, "type": typ,
            "dirs": len(d["dirs"]), "files": len(d["files"]),
            "has_data": len(d["files"]) > 0,
            "deepest": max((e.get("depth",0) for e in d["dirs"]), default=0),
            "years": sorted(d["years"]) if d["years"] else [],
            "total_bytes": sum(f["size"] for f in d["files"]),
            "instruments": list(set(s.get("instrument","?") for s in sigs)),
            "formats": list(set(s.get("ext","?") for s in sigs)),
            "max_cols": max((len(s.get("cols",[])) for s in sigs), default=0),
            "has_hdz": any(s.get("cols") and any(c.strip().upper() in "HDZFXY" for c in s["cols"]) for s in sigs),
        }
        if typ == "pimes":
            pimes_matrix.append(entry)
            if not entry["has_data"]:
                pimes_empty.append(st)
        else:
            other_matrix.append(entry)

    matrix = {"pimes": pimes_matrix, "other": other_matrix, "pimes_empty_with_structure": pimes_empty}
    save_json("INSTRUMENT_MATRIX.json", matrix)
    log("Classification: %d PIMES, %d other, %d empty" % (len(pimes_matrix), len(other_matrix), len(pimes_empty)))
    return matrix
