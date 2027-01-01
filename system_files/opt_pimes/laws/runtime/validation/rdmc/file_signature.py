"""File signature analysis — read headers, detect formats."""
import os, sys, time
from config import RUNTIME, RDMC_DIR, log, save_json, save_yaml

def analyze(catalog):
    import paramiko, yaml
    ssh = yaml.safe_load(open("/opt/pimes/config/collector.yaml")).get("ssh", {})
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(hostname=ssh["host"], port=int(ssh.get("port", 4343)),
              username=ssh["username"], password=ssh["password"], timeout=15)
    sftp = c.open_sftp()

    from collections import defaultdict
    files = [e for e in catalog["entries"] if not e.get("is_dir") and not e.get("is_link") and e["size"] > 0]
    by_station = defaultdict(list)
    for f in files:
        p = f["path"].split("/")
        try:
            idx = [i for i, x in enumerate(p) if x == "DATA"][0]
            station = p[idx+1]
            by_station[station].append(f)
        except: continue

    db = {}
    for station in sorted(by_station):
        sigs = []
        for f in by_station[station][:20]:
            sig = {"filename": f["name"], "size": f["size"],
                   "ext": os.path.splitext(f["name"])[1] or "no_ext"}
            try:
                fh = sftp.open(f["path"], "rb")
                raw = fh.read(512)
                fh.close()
            except:
                raw = b""
            sig["magic"] = raw[:16].hex()
            sig["preview"] = repr(raw[:80])
            try:
                txt = raw.decode("utf-8", errors="replace")
                sig["text"] = True
                first = txt.split("\n")[0]
                for d in [",", ";", "\t", " "]:
                    if d in first and first.count(d) >= 2:
                        sig["delimiter"] = d.replace("\t", "\\t")
                        sig["cols"] = [x.strip() for x in first.split(d)][:8]
                        break
                if "columns" not in sig and " " in first:
                    sig["delimiter"] = "space"
                    sig["cols"] = first.split()[:8]
            except:
                sig["text"] = False
                sig["delimiter"] = None

            # Instrument detection
            name = f["name"].lower()
            if "indigo" in name:
                sig["instrument"] = "Indigo"
                sig["confidence"] = 0.8
            elif "lemi" in name or name.endswith(".lem"):
                sig["instrument"] = "LEMI"
                sig["confidence"] = 0.9
            elif name.endswith(".txt") and "_" in name:
                sig["instrument"] = "TextLogger"
                sig["confidence"] = 0.5
            elif name.endswith(".dat"):
                sig["instrument"] = "UnknownBinary"
                sig["confidence"] = 0.3
            else:
                sig["instrument"] = "Unknown"
                sig["confidence"] = 0.0

            sigs.append(sig)
        if sigs:
            db[station] = sigs

    sftp.close(); c.close()
    save_json("FILE_SIGNATURES.json", db)
    log("File signatures: %d stations" % len(db))

    # Per-station signatures
    for st, sigs in db.items():
        save_json("station_%s_signature.json" % st, sigs)
    return db
