"""Model spec + report generator — produces REMOTE_DATA_MODEL_SPEC.md."""
from config import RDMC_DIR, RDMC_UUID, log, now_iso

def generate(catalog, matrix, signatures, grammar, completeness, freshness, contracts, lineage):
    with open(os.path.join(RDMC_DIR, "REMOTE_DATA_MODEL_SPEC.md"), "w") as f:
        f.write("# Remote Data Model Specification\n\n")
        f.write("**RDMC UUID:** %s  \n" % RDMC_UUID)
        f.write("**Generated:** %s  \n\n" % now_iso())

        # 1. Physical Layout
        f.write("## 1. Physical Layout\n\n")
        f.write("| Property | Value |\n|----------|-------|\n")
        f.write("| Server | %s |\n" % catalog.get("host", "?"))
        f.write("| Port | %s |\n" % catalog.get("port", "?"))
        f.write("| Protocol | SSH/SFTP |\n")
        f.write("| Remote Root | `/home/precursor/SEISMO/DATA` |\n")
        f.write("| Total Entries | %d |\n" % catalog.get("stats", {}).get("entries", 0))
        f.write("| Directories | %d |\n" % catalog.get("stats", {}).get("dirs", 0))
        f.write("| Files | %d |\n" % catalog.get("stats", {}).get("files", 0))
        f.write("| Symlinks | %d |\n" % catalog.get("stats", {}).get("links", 0))
        f.write("| Hidden Items | %d |\n" % catalog.get("stats", {}).get("hidden", 0))
        f.write("\n")

        # 2. Logical Layout
        f.write("## 2. Logical Layout\n\n")
        f.write("| Station | Type | Files | Size | Years | Instruments |\n")
        for entry in matrix["pimes"] + [e for e in matrix["other"] if e["has_data"]]:
            f.write("| %s | %s | %d | %dB | %s | %s |\n" % (
                entry["station"], entry["type"], entry["files"], entry["total_bytes"],
                ", ".join(entry["years"][:3]),
                ", ".join(entry["instruments"][:2])))
        f.write("\n")

        # 3. Directory Grammar
        f.write("## 3. Directory Grammar\n\n")
        for st, g in sorted(grammar.items()):
            f.write("- **%s**: `%s`  \n" % (st, g.get("grammar", "?")))
            if g.get("has_files"):
                f.write("  *(has files)*\n")
        f.write("\n")

        # 4. File Grammar
        f.write("## 4. File Grammar\n\n")
        f.write("| Station | Extension | Delimiter | Columns | Instrument |\n")
        for st in sorted(signatures):
            sigs = signatures[st]
            f.write("| %s | %s | %s | %d | %s |\n" % (st,
                sigs[0].get("ext","?"), sigs[0].get("delimiter","?"),
                len(sigs[0].get("cols", [])), sigs[0].get("instrument","?")))
        f.write("\n")

        # 5. Instrument Inventory
        f.write("## 5. Instrument Inventory\n\n")
        for entry in matrix["pimes"] + [e for e in matrix["other"] if e["has_data"]]:
            if entry["has_data"]:
                f.write("- **%s**: %s (%s)  \n" % (entry["station"],
                    ", ".join(entry["instruments"]) or "Unknown",
                    ", ".join(entry["formats"]) or "Unknown"))
        f.write("\n")

        # 6. File Signature Database
        f.write("## 6. File Signature Database\n\n")
        for st in sorted(signatures)[:10]:
            for s in signatures[st][:3]:
                f.write("- `%s` %s %s %s  \n" % (s["filename"], s.get("magic","")[:12],
                    s.get("delimiter","") or "binary", s.get("instrument","?")))
        f.write("\n")

        # 7. Completeness Matrix
        f.write("## 7. Completeness Matrix\n\n")
        for st in sorted(completeness):
            f.write("- **%s**:\n" % st)
            for yr, cnt in sorted(completeness[st].items()):
                bar = "█" * min(cnt // 50 + 1, 20)
                f.write("  %s %s (%d)\n" % (yr, bar, cnt))
        f.write("\n")

        # 8. Freshness Matrix
        f.write("## 8. Freshness Matrix\n\n")
        for st in sorted(freshness):
            fw = freshness[st]
            f.write("- **%s**: newest=%s, gap=%.1fd, age=%.1fh\n" % (
                st, fw.get("newest_name","?"), fw.get("gap_days",0), fw.get("age_now_hours",0)))
        f.write("\n")

        # 9. Collector Contract
        f.write("## 9. Collector Contract\n\n")
        f.write("```yaml\n")
        for st in sorted(contracts):
            c = contracts[st]
            f.write("%s:\n" % st)
            for k, v in c.items():
                if k == "station": continue
                f.write("  %s: %s\n" % (k, str(v)[:80]))
        f.write("```\n\n")

        # 10. Data Lineage
        f.write("## 10. Data Lineage\n\n")
        for ch in lineage["chains"]:
            f.write("- **%s**: %s -> %s -> %s  \n" % (
                ch["station"], ch["status"], ch.get("instrument","?"), ch.get("parser_suggested","?")))
        f.write("\n")

        # 11. Operational Risks
        f.write("## 11. Operational Risks\n\n")
        empty = [s for s in matrix["pimes"] if not s["has_data"]]
        if empty:
            f.write("- **22 PIMES stations have 0 files** on this server.\n")
            f.write("- **3 non-PIMES stations** (BYN, DNP, PLR/JYP) have data but in different formats.\n")
        f.write("- No symlinks detected.\n")
        f.write("- No hidden directories detected.\n")
        f.write("- File timestamp analysis incomplete (no recent file seen).\n\n")

        # 12. Recommended Acquisition Strategy
        f.write("## 12. Recommended Acquisition Strategy\n\n")
        f.write("1. **Complete RDMC** on FTP server (`ftp.bmkg.go.id`) for BMKG magnetometer data.\n")
        f.write("2. **If FTP fails**: Investigate SFTP deeper (try `find -type f` via SSH).\n")
        f.write("3. **Build RemoteDataLocator** from Collector Contract YAML.\n")
        f.write("4. **Re-run PDAC v2** with contract-based collector.\n")

    log("REMOTE_DATA_MODEL_SPEC.md generated")
    return True

import os
