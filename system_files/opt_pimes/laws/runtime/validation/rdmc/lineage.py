"""Remote data lineage — full chain from server to prediction."""
from config import RDMC_DIR, log, save_json

def generate(matrix, signatures, contracts):
    lineage = {
        "server": "202.90.198.224:4343",
        "root": "/home/precursor/SEISMO/DATA",
        "chains": [],
    }
    for entry in matrix["pimes"] + matrix["other"]:
        st = entry["station"]
        chain = {
            "station": st,
            "status": "DATA_FOUND" if entry["has_data"] else "NO_DATA",
        }
        if entry["has_data"]:
            contract = contracts.get(st, {})
            chain.update({
                "server_path": contract.get("resolver", {}).get("grammar", "?"),
                "instrument": entry.get("instruments", ["?"])[0] if entry.get("instruments") else "?",
                "format": ", ".join(entry.get("formats", ["?"])),
                "file_format": entry.get("formats", ["?"])[0] if entry.get("formats") else "?",
                "parser_suggested": {
                    "Indigo": "IndigoParser",
                    "LEMI": "LEMIParser",
                    "TextLogger": "TextCSVParser",
                    "UnknownBinary": "ByteStreamParser",
                }.get(entry.get("instruments", ["?"])[0], "CustomParser"),
                "total_files": entry.get("files", 0),
                "depth": entry.get("deepest", 0),
                "col_count": entry.get("max_cols", 0),
            })
        lineage["chains"].append(chain)

    save_json("REMOTE_DATA_LINEAGE.json", lineage)
    log("Data lineage: %d chains" % len(lineage["chains"]))
    return lineage
