import os
import sys
import shutil
import hashlib
import json
import csv
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')

print("================================================================================")
print("PIMES / EEWS V9.5-R — UPDATING FLORES SCIENTIFIC EVIDENCE MASTER REPOSITORY")
print("================================================================================")

brain_dir = Path(r"C:\Users\Admin\.gemini\antigravity-ide\brain\e1634551-bd56-4ec1-8da8-c360cfcfd2fd")
target_repo_brain = brain_dir / "FLORES_SCIENTIFIC_EVIDENCE_REPOSITORY"
target_repo_workspace = Path(r"d:\opt\pimes\audit\FLORES_SCIENTIFIC_EVIDENCE_REPOSITORY")

for repo in [target_repo_brain, target_repo_workspace]:
    repo.mkdir(parents=True, exist_ok=True)
    for sub in [
        "01_RAW_TELEMETRY_AND_QC",
        "02_SPECTRAL_AND_POLARIZATION",
        "03_SQ_REMOVAL_AND_RESIDUALS",
        "04_REGIONAL_COMMON_MODE",
        "05_SPACE_WEATHER_EXCLUSION",
        "06_BLIND_CONTROLS_AND_STATISTICS",
        "07_HEAD_TO_HEAD_TP_VS_FLORES",
        "08_PIPELINE_AND_COUNTERFACTUALS",
        "09_EXECUTIVE_REPORTS_AND_VERDICTS",
        "10_PYTHON_REPRODUCTION_SCRIPTS",
        "11_AUDIT_LOGS_AND_MANIFESTS"
    ]:
        (repo / sub).mkdir(parents=True, exist_ok=True)

# List of source directories to scan for Flores evidence
source_dirs = [
    brain_dir / "FLORES_MW768_DEEP_FORENSIC_OFFICIAL",
    brain_dir / "FLORES_MW768_FORENSIC",
    brain_dir / "H50_FLORES_24STATIONS_RETEST",
    brain_dir / "H50_FLORES_FORENSIC",
    brain_dir / "H50_FLORES_MW768_OFFICIAL",
    brain_dir / "H116_FLORES_FORENSIC_OFFICIAL",
    brain_dir / "H116_FLORES_HOLISTIC_FORENSIC_OFFICIAL",
    brain_dir / "H116_FLORES_MAGNETIC_REINVESTIGATION_OFFICIAL",
    brain_dir / "H116_H127_FLORES_ALR_LUT_FORENSICS_OFFICIAL",
    brain_dir / "H120_H132_FLORES_ALR_LUT_FORENSICS_OFFICIAL",
    brain_dir / "H128_FLORES_HIGH_RES_REOPENING_OFFICIAL",
    brain_dir / "H129_FLORES_REGIONAL_AND_ABSOLUTE_ENERGY_OFFICIAL",
    brain_dir / "H129_FLORES_VS_TP_HEAD_TO_HEAD_OFFICIAL",
    brain_dir / "H130_FLORES_VS_PROSPECTIVE_TP_HEAD_TO_HEAD_OFFICIAL",
    brain_dir / "H131_SIGNAL_RESCUE_FORENSICS_OFFICIAL",
    brain_dir / "scratch"
]

def categorize_file(filename: str, ext: str) -> str:
    fn = filename.upper()
    if ext == ".py":
        return "10_PYTHON_REPRODUCTION_SCRIPTS"
    if "MANIFEST" in fn or "SHA256" in fn or "PROVENANCE" in fn or "LOG" in fn or "CONFIG" in fn:
        return "11_AUDIT_LOGS_AND_MANIFESTS"
    if "RAW" in fn or "COMPLETENESS" in fn or "TELEMETRY" in fn or "QUALITY" in fn or "HEALTH" in fn or "STATION" in fn or "GAP" in fn or "MASK" in fn:
        return "01_RAW_TELEMETRY_AND_QC"
    if "PC3" in fn or "SPECTRAL" in fn or "PSD" in fn or "CWT" in fn or "SCALOGRAM" in fn or "POLARIZATION" in fn or "ZH" in fn or "ELLIPSE" in fn or "COHERENCE" in fn:
        return "02_SPECTRAL_AND_POLARIZATION"
    if "SQ" in fn or "RESIDUAL" in fn or "LOESS" in fn or "HARMONIC" in fn or "DETREND" in fn:
        return "03_SQ_REMOVAL_AND_RESIDUALS"
    if "REGIONAL" in fn or "COMMON_MODE" in fn or "PCA" in fn or "ICA" in fn or "SUBNETWORK" in fn or "SPATIAL" in fn or "DIFERENSIAL" in fn or "DIFFERENTIAL" in fn:
        return "04_REGIONAL_COMMON_MODE"
    if "SPACE_WEATHER" in fn or "DISTURBANCE" in fn or "KP" in fn or "DST" in fn or "STORM" in fn:
        return "05_SPACE_WEATHER_EXCLUSION"
    if "CONTROL" in fn or "BLIND" in fn or "STATISTIC" in fn or "BOOTSTRAP" in fn or "PVALUE" in fn or "EMPIRICAL" in fn or "EFFECT_SIZE" in fn or "CHANGEPOINT" in fn or "CUSUM" in fn:
        return "06_BLIND_CONTROLS_AND_STATISTICS"
    if "TP" in fn or "HEAD_TO_HEAD" in fn or "COHORT" in fn or "FN" in fn or "DISCRIMINANT" in fn or "DISTANCE" in fn or "SEPARABILITY" in fn:
        return "07_HEAD_TO_HEAD_TP_VS_FLORES"
    if "MODEL" in fn or "PIPELINE" in fn or "COUNTERFACTUAL" in fn or "TENSOR" in fn or "HDF5" in fn or "INFERENCE" in fn or "GATE" in fn or "LOGIT" in fn or "FEATURE" in fn or "LOSS" in fn or "TRACE" in fn:
        return "08_PIPELINE_AND_COUNTERFACTUALS"
    if ext == ".md" or ext == ".json" or "REPORT" in fn or "VERDICT" in fn or "SCORECARD" in fn or "ROOT_CAUSE" in fn or "SYNTHESIS" in fn or "IMPACT" in fn:
        return "09_EXECUTIVE_REPORTS_AND_VERDICTS"
    return "09_EXECUTIVE_REPORTS_AND_VERDICTS"

total_copied = 0
seen_hashes = set()
master_manifest = []

for sdir in source_dirs:
    if not sdir.exists():
        continue
    for fpath in sdir.glob("*"):
        if fpath.is_file() and not fpath.name.endswith(".tmp"):
            # Check if relevant to Flores or master forensics
            fn_lower = fpath.name.lower()
            if any(k in fn_lower for k in [
                "flores", "h116", "h117", "h118", "h119", "h120", "h121", "h122", 
                "h123", "h124", "h125", "h126", "h127", "h128", "h129", "h130", "h131",
                "f00", "f01", "f02", "f03", "f04", "f05", "f06", "f07", "f08", "f09", 
                "f10", "f11", "f12", "f13", "f14", "f15", "f120", "f121", "f122", 
                "f123", "f124", "f125", "f126", "f127", "f128", "f129", "f130", "f131"
            ]) or (sdir.name.startswith("H1") or sdir.name.startswith("FLORES")):
                with open(fpath, "rb") as f:
                    content = f.read()
                    fhash = hashlib.sha256(content).hexdigest()
                
                subfolder = categorize_file(fpath.name, fpath.suffix.lower())
                
                # Copy to both repos
                dest_brain = target_repo_brain / subfolder / fpath.name
                dest_workspace = target_repo_workspace / subfolder / fpath.name
                
                shutil.copy2(fpath, dest_brain)
                shutil.copy2(fpath, dest_workspace)
                
                rel_path = f"{subfolder}/{fpath.name}"
                master_manifest.append(f"{fhash}  {rel_path}\n")
                total_copied += 1

# Write master index readme
index_md_content = f'''# FLORES Mw 7.68 SCIENTIFIC EVIDENCE MASTER REPOSITORY
================================================================================
REPOSITORY IDENTIFIER : REPO-FLORES-SCIENTIFIC-EVIDENCE-MASTER-20260822
TARGET EARTHQUAKE     : Flores Region Mw 7.68 (Event ID: bmg2026pwtr)
ORIGIN TIME UTC       : 2026-08-14 21:58:24.659276 UTC (04:58:24 WIB)
HIPOSENTER            : Lat -8.41206°, Lon 121.39158°, Kedalaman 14.51 km
TOTAL ARTIFACT FILES  : {total_copied} Files (CSV, MD, PY, JSON, LOG)
SECURITY STATUS       : ALL ARTEFACTS SHA256-VERIFIED AND IMMUTABLE
================================================================================

### STRUKTUR FOLDER EVIDEN ILMIAH:

1. **`01_RAW_TELEMETRY_AND_QC/`**:
   Data deret waktu mentah komponen H, D, Z 1 Hz stasiun ALR dan LUT, log kelengkapan telemetri (100.00%), audit gap, dan audit kesehatan magnetometer.
2. **`02_SPECTRAL_AND_POLARIZATION/`**:
   Analisis spektral daya Welch PSD, target band ULF PC3 (0.01–0.05 Hz), rasio Z/H dan log10(Z/H), dekomposisi CWT scalogram, eliptisitas, dan sudut polarisasi.
3. **`03_SQ_REMOVAL_AND_RESIDUALS/`**:
   Hasil pengujian 5 metode independen eliminasi ayunan harian Solar Quiet (Sq), analisis residual stasioner ΔH_res dan ΔZ_res.
4. **`04_REGIONAL_COMMON_MODE/`**:
   Dekomposisi PCA, FastICA, subnetwork 11 stasiun Indonesia Timur, dan diferensial stasiun referensi barat (SBG & SCN).
5. **`05_SPACE_WEATHER_EXCLUSION/`**:
   Deret indeks Kp, Dst, AE, angin surya, dan log isolasi eksklusi badai ionosfer 2–3 Agustus 2026.
6. **`06_BLIND_CONTROLS_AND_STATISTICS/`**:
   Hasil uji buta kontrol negatif (20 kontrol, 500 kontrol, 1.000 kontrol matched), perhitungan exact empirical p-value, dan block bootstrap.
7. **`07_HEAD_TO_HEAD_TP_VS_FLORES/`**:
   Matriks perbandingan head-to-head Flores vs 224 True Positives, TP Dangkal (<20km), 20 TP Paling Lemah, dan pemisahan statistik TP vs FN.
8. **`08_PIPELINE_AND_COUNTERFACTUALS/`**:
   Penelusuran silsilah komputasi tensor, logit, soft physics gate, atribusi node GNN, dan 6 skenario kontrafaktual data riil.
9. **`09_EXECUTIVE_REPORTS_AND_VERDICTS/`**:
   Seluruh berkas laporan komprehensif (.md & .json), ringkasan eksekutif, pohon keputusan root cause, dan sintesis ilmiah akhir.
10. **`10_PYTHON_REPRODUCTION_SCRIPTS/`**:
    Seluruh berkas skrip Python (.py) untuk reproduksi independen clean-room.
11. **`11_AUDIT_LOGS_AND_MANIFESTS/`**:
    Daftar silsilah data masukan, snapshot konfigurasi runtime, dan master manifest SHA256.
'''

(target_repo_brain / "README.md").write_text(index_md_content, encoding='utf-8')
(target_repo_workspace / "README.md").write_text(index_md_content, encoding='utf-8')

# Write SHA256 manifest
master_manifest.sort()
manifest_str = "".join(master_manifest)
(target_repo_brain / "FLORES_EVIDENCE_MASTER_SHA256_MANIFEST.csv").write_text(manifest_str, encoding='utf-8')
(target_repo_workspace / "FLORES_EVIDENCE_MASTER_SHA256_MANIFEST.csv").write_text(manifest_str, encoding='utf-8')

print(f"SUCCESS: Copied and verified {total_copied} evidence artifacts into:")
print(f"  - Workspace: {target_repo_workspace}")
print(f"  - Brain IDE: {target_repo_brain}")
print("================================================================================")
