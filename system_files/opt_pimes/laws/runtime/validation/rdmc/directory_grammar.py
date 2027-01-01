"""Directory grammar — infer directory structure rules."""
from config import RDMC_DIR, log, save_json
from collections import defaultdict

def infer(catalog):
    pimes = ["ALR","AMB","CLP","GTO","KPY","LPS","LUT","LWA","LWK",
             "MLB","PLU","ROT","SBG","SCN","SKB","SMI","SRG","SRO",
             "TNT","TRD","TRT","YOG"]

    grammar = {}
    for st in pimes:
        depth_set = set()
        has_file = False
        for e in catalog["entries"]:
            if st in e["path"]:
                parts = e["path"].split(st + "/")
                if len(parts) > 1 and parts[1]:
                    depth = len(parts[1].split("/"))
                    depth_set.add(depth)
                    if not e.get("is_dir"):
                        has_file = True
        if depth_set:
            max_d = max(depth_set)
            labels = []
            for i in range(max_d):
                if i == 0: labels.append("{year}")
                elif i == 1: labels.append("{month}")
                elif i == 2: labels.append("{day}")
                else: labels.append("{level%d}" % i)
            grammar[st] = {"depth": sorted(depth_set), "grammar": "Station/" + "/".join(labels),
                           "has_files": has_file}
        else:
            grammar[st] = {"depth": [], "grammar": "Station/", "has_files": False}

    save_json("DIRECTORY_GRAMMAR.json", grammar)
    log("Directory grammar: %d stations" % len(grammar))
    return grammar
