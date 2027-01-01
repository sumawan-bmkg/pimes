"""Collector contract generator — produces YAML contracts per station."""
from config import RDMC_DIR, log, save_json, save_yaml

def generate(matrix, signatures, grammar):
    contracts = {}
    for entry in matrix["pimes"] + matrix["other"]:
        st = entry["station"]
        sigs = signatures.get(st, [])
        gr = grammar.get(st, {})
        patterns = list(set(s["filename"] for s in sigs)) if sigs else []
        regexes = []
        for p in patterns:
            base = os.path.splitext(p)[0] if "." in p else p
            ext = os.path.splitext(p)[1] if "." in p else ""
            # Build regex
            r = "^" + re.escape(base).replace(re.escape("?"), ".").replace(re.escape("*"), ".*") + re.escape(ext) + "$"
            regexes.append(r)
        if not regexes and patterns:
            regexes = ["^" + re.escape(patterns[0]).replace("\\?", ".").replace("\\*", ".*") + "$"]

        contract = {
            "station": st,
            "status": "DATA_FOUND" if entry["has_data"] else "NO_DATA",
            "resolver": {
                "root": "/home/precursor/SEISMO/DATA",
                "station": st,
                "grammar": gr.get("grammar", "Station/"),
            },
            "formats": entry.get("formats", []),
            "instruments": entry.get("instruments", []),
            "file_patterns": regexes[:5] if regexes else [],
            "total_files": entry.get("files", 0),
            "has_hdz": entry.get("has_hdz", False),
        }
        contracts[st] = contract

    save_json("COLLECTOR_CONTRACT.json", contracts)
    save_yaml("collector_contract.yaml", contracts)
    log("Collector contracts: %d stations" % len(contracts))
    return contracts

# Fix: these imports are needed for regex handling
import os, re
