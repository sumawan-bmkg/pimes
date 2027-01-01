#!/usr/bin/env python3
"""Analyze RDMC v2.1 outputs and print summary."""
import json, os, sys

RDMC = "/opt/pimes/laws/runtime/validation/rdmc"

def load(name):
    with open(os.path.join(RDMC, name)) as f: return json.load(f)

# Catalog stats
dc = load("DEEP_CATALOG.json")
print("=" * 60)
print("RDMC v2.1 — DEEP CATALOG")
print("=" * 60)
print("Entries: %d" % dc["stats"]["entries"])
print("Dirs:    %d" % dc["stats"]["dirs"])
print("Files:   %d" % dc["stats"]["files"])
print("Hidden:  %d" % dc["stats"]["hidden"])
print("Links:   %d" % dc["stats"]["links"])
print("Errors:  %d" % len(dc.get("errors", [])))
if dc.get("errors"):
    print("First 3 errors:")
    for e in dc["errors"][:3]: print("  %s" % list(e.values())[0] if isinstance(e, dict) else e)

# File signatures
fm = load("FILE_SIGNATURES.json")
print("\n--- FILE SIGNATURES ---")
for k, v in list(fm.items())[:5]:
    if v:
        print("%s: %d files, first=%s" % (k, len(v), v[0].get("filename","?")))

# Instrument matrix
im = load("INSTRUMENT_MATRIX.json")
p_data = [x for x in im["pimes"] if x["has_data"]]
p_empty = [x for x in im["pimes"] if not x["has_data"]]
print("\n--- PIMES CLASSIFICATION ---")
print("With data: %d -> %s" % (len(p_data), [x["station"] for x in p_data]))
print("Empty:     %d -> %s" % (len(p_empty), [x["station"] for x in p_empty[:5]]))
print("Other:     %d -> %s" % (len(im["other"]), [x["station"] for x in im["other"][:5]]))

# Directory grammar
dg = load("DIRECTORY_GRAMMAR.json")
print("\n--- DIRECTORY GRAMMAR (sample) ---")
for k, v in list(dg.items())[:5]:
    print("%s: %s" % (k, v.get("grammar","?")))

# Data completeness
cmp = load("DATA_COMPLETENESS.json")
print("\n--- DATA COMPLETENESS ---")
for k, v in list(cmp.items())[:5]:
    years = sorted(v.keys())
    print("%s: %s years (%s -> %s)" % (k, len(years), years[0], years[-1]))

# Summary
print("\n" + "=" * 60)
print("SUMMARY")
print("=" * 60)
print("  22 PIMES stations: %d with data, %d empty" % (len(p_data), len(p_empty)))
print("  18 other stations")
print("  Catalog: %d entries, %d errors" % (dc["stats"]["entries"], len(dc.get("errors", []))))
print("  %d stations have file signatures" % len(fm))
print("  %d dirs, %d files, %d symlinks" % (dc["stats"]["dirs"], dc["stats"]["files"], dc["stats"]["links"]))
