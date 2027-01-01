"""Remote scanner — deep recursive crawl with checkpointing."""
import os, sys, time, json
from config import RUNTIME, RDMC_DIR, ARTIFACTS, RDMC_UUID, log, save_json, now_iso

def scan():
    import paramiko, yaml
    try:
        with open("/opt/pimes/config/collector.yaml") as f:
            cfg = yaml.safe_load(f)
    except: return {"error": "Cannot load collector.yaml"}
    ssh = cfg.get("ssh", {})
    root = ssh.get("remote_root", "/home/precursor/SEISMO/DATA")
    host = ssh.get("host", "")
    port = int(ssh.get("port", 4343))
    user = ssh.get("username", "")
    passwd = ssh.get("password", "")

    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        t0 = time.time()
        c.connect(hostname=host, port=port, username=user, password=passwd, timeout=15)
        log("Connected %.3fs" % (time.time() - t0))
    except Exception as e:
        return {"error": str(e)}
    sftp = c.open_sftp()

    # Checkpoint
    cp_path = os.path.join(RDMC_DIR, "crawl_state.json")
    completed, remaining = set(), []
    try:
        cp = json.load(open(cp_path))
        completed = set(cp.get("completed", []))
        remaining = cp.get("remaining", [])
        log("Resuming: %d completed, %d remaining" % (len(completed), len(remaining)))
    except:
        pass

    catalog = {"root": root, "host": host, "port": port, "entries": [],
               "stats": {}, "errors": [], "completed": [], "remaining": []}
    from stat import S_ISDIR, S_ISLNK

    def _walk(path, depth=0):
        if depth > 5: return
        if path in completed: return
        try:
            items = sftp.listdir_attr(path)
        except Exception as e:
            catalog["errors"].append({"path": path, "error": str(e)[:80]})
            return
        for attr in items:
            if not attr: continue
            is_dir = S_ISDIR(attr.st_mode)
            is_link = S_ISLNK(attr.st_mode)
            entry = {
                "path": path + "/" + attr.filename, "name": attr.filename,
                "depth": depth, "is_dir": is_dir, "is_link": is_link,
                "size": attr.st_size, "mode": oct(attr.st_mode),
                "uid": attr.st_uid, "gid": attr.st_gid, "mtime": attr.st_mtime,
            }
            if is_link:
                try: entry["link_target"] = sftp.readlink(entry["path"])
                except: entry["link_target"] = "?"
            if attr.filename.startswith("."):
                entry["hidden"] = True
            catalog["entries"].append(entry)
            if is_dir:
                _walk(entry["path"], depth + 1)
        completed.add(path)
        # Checkpoint after each dir
        save_json("crawl_state.json", {"completed": list(completed), "remaining": [], "timestamp": now_iso()})
        log("  [%d] %s done (%d items)" % (depth, path.split("/")[-1] or path, len(items)))

    _walk(root)
    sftp.close(); c.close()

    n_files = sum(1 for e in catalog["entries"] if not e.get("is_dir") and not e.get("is_link"))
    n_dirs = sum(1 for e in catalog["entries"] if e.get("is_dir"))
    n_hidden = sum(1 for e in catalog["entries"] if e.get("hidden"))
    n_links = sum(1 for e in catalog["entries"] if e.get("is_link"))

    catalog["stats"] = {"entries": len(catalog["entries"]), "dirs": n_dirs,
                        "files": n_files, "hidden": n_hidden, "links": n_links}
    catalog["completed"] = list(completed)
    save_json("DEEP_CATALOG.json", catalog)
    log("Catalog: %d entries (%d dirs, %d files, %d hidden, %d links)" % (len(catalog["entries"]), n_dirs, n_files, n_hidden, n_links))
    return catalog
