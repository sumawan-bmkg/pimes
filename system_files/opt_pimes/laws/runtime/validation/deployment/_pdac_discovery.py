"""PDAC Phase 1-2: Collector Discovery + Remote Inventory"""
import paramiko, json, os, sys, time, hashlib

def run():
    discovery = {
        "collectors": [],
        "connections": {},
        "remote_inventory": {},
        "errors": []
    }

    # Collector 1: bmkg_sftp.yaml
    try:
        import yaml
        with open("/opt/pimes/config/bmkg_sftp.yaml") as f:
            cfg1 = yaml.safe_load(f)
        discovery["collectors"].append({"name": "bmkg_sftp.yaml", "type": "SFTP", "config": cfg1, "status": "unknown"})
        try:
            c = paramiko.SSHClient()
            c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            t0 = time.time()
            c.connect(hostname=cfg1["host"], port=cfg1.get("port", 22), username=cfg1["username"],
                      password=cfg1["password"], timeout=10)
            lat = time.time() - t0
            sftp = c.open_sftp()
            try: root_contents = sftp.listdir(cfg1.get("remote_root", "/home/precursor/SEISMO/DATA"))
            except: root_contents = []
            sftp.close(); c.close()
            discovery["connections"]["bmkg_sftp"] = {"status": "OK", "latency_s": round(lat, 3), "root_contents": root_contents[:20]}
            discovery["collectors"][-1]["status"] = "CONNECTED"
        except Exception as e:
            discovery["connections"]["bmkg_sftp"] = {"status": "FAIL", "error": str(e)[:80]}
            discovery["collectors"][-1]["status"] = "FAIL"
    except Exception as e:
        discovery["errors"].append("bmkg_sftp: %s" % str(e)[:80])

    # Collector 2: collector.yaml (SSH on 4343)
    try:
        import yaml
        with open("/opt/pimes/config/collector.yaml") as f:
            cfg2 = yaml.safe_load(f)
        ssh_cfg = cfg2.get("ssh", {}) or cfg2
        discovery["collectors"].append({"name": "collector.yaml", "type": "SSH/SFTP", "config": cfg2, "status": "unknown"})
        try:
            c = paramiko.SSHClient()
            c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            t0 = time.time()
            c.connect(hostname=ssh_cfg["host"], port=int(ssh_cfg.get("port", 4343)),
                      username=ssh_cfg["username"], password=ssh_cfg["password"], timeout=10)
            lat = time.time() - t0
            sftp = c.open_sftp()
            try: root_contents = sftp.listdir("/home/precursor/SEISMO/DATA")
            except: root_contents = []
            sftp.close(); c.close()
            discovery["connections"]["collector_ssh"] = {"status": "OK", "latency_s": round(lat, 3), "root_contents": root_contents[:20]}
            discovery["collectors"][-1]["status"] = "CONNECTED"
        except Exception as e:
            discovery["connections"]["collector_ssh"] = {"status": "FAIL", "error": str(e)[:80]}
            discovery["collectors"][-1]["status"] = "FAIL"
    except Exception as e:
        discovery["errors"].append("collector.yaml: %s" % str(e)[:80])

    # Collector 3: FTP collector (stations via ftp.bmkg.go.id)
    discovery["collectors"].append({"name": "ftp_collector.py", "type": "FTP", 
                                     "host": "ftp.bmkg.go.id", "path": "/mdata", "status": "not_tested"})

    # Remote Inventory
    for conn_name, conn_data in discovery["connections"].items():
        if conn_data.get("status") == "OK":
            discovery["remote_inventory"][conn_name] = conn_data

    # Dump
    with open("/opt/pimes/laws/runtime/validation/pdac/COLLECTOR_DISCOVERY.json", "w") as f:
        json.dump(discovery, f, indent=2, default=str)
    print("[PDAC] Discovery complete. Connections: %d OK / %d FAIL" % (
        sum(1 for v in discovery["connections"].values() if v["status"] == "OK"),
        sum(1 for v in discovery["connections"].values() if v["status"] == "FAIL")))
    return discovery

if __name__ == "__main__":
    run()
