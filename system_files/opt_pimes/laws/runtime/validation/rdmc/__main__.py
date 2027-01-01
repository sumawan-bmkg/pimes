"""RDMC v2.1 main orchestrator."""
import os, sys, time
sys.path.insert(0, os.path.dirname(__file__))

from config import RDMC_DIR, ARTIFACTS, RDMC_UUID, T0, log, save_json, LOG_BUF, now_iso

def main():
    log("=" * 60)
    log("RDMC v2.1 — REMOTE DATA MODEL CERTIFICATION")
    log("UUID: %s" % RDMC_UUID)

    # Phase 2a: Deep crawl
    log("\n[2a] Remote Scanner...")
    from remote_scanner import scan
    catalog = scan()
    if catalog.get("error"):
        log("FATAL: %s" % catalog["error"])
        return

    # Phase 2b: File signatures
    log("\n[2b] File Signatures...")
    from file_signature import analyze
    signatures = analyze(catalog)

    # Phase 2c: Station classification
    log("\n[2c] Classification...")
    from instrument_classifier import classify
    matrix = classify(catalog, signatures)

    # Phase 2d: Directory grammar
    log("\n[2d] Directory Grammar...")
    from directory_grammar import infer
    grammar = infer(catalog)

    # Phase 2e: Completeness heatmap
    log("\n[2e] Data Completeness...")
    from completeness import build
    completeness = build(catalog)

    # Phase 2f: Freshness
    log("\n[2f] Data Freshness...")
    from freshness import analyze as freshness_analyze
    freshness = freshness_analyze(catalog)

    # Phase 2g: Collector contract
    log("\n[2g] Collector Contract...")
    from collector_contract import generate as gen_contract
    contracts = gen_contract(matrix, signatures, grammar)

    # Phase 2h: Data lineage
    log("\n[2h] Data Lineage...")
    from lineage import generate as gen_lineage
    lineage = gen_lineage(matrix, signatures, contracts)

    # Phase 2i: Model spec
    log("\n[2i] Model Spec...")
    from model_spec import generate as gen_spec
    gen_spec(catalog, matrix, signatures, grammar, completeness, freshness, contracts, lineage)

    # Summary
    log("\n" + "=" * 60)
    log("RDMC v2.1 COMPLETE")
    log("Duration: %.1fs" % (time.time() - T0))
    log("Outputs: %s" % RDMC_DIR)
    log("=" * 60)

    # Save log
    save_json("rdmc_log.json", {"uuid": RDMC_UUID, "log": LOG_BUF, "completed_at": now_iso()})

if __name__ == "__main__":
    main()
