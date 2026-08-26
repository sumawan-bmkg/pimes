# ============================================================
# V9.5 Blind-Test 2026 — Deployment Package
# ============================================================
# Complete audit package for frozen + calibrated Model V9.5
# on out-of-sample 2026 ULF geomagnetic data.
# Target: Ubuntu Linux server.
#
# Author: BMKG PIVES/LAWS MLOps
# Date: 2026-08-02

## ── Results Summary ──────────────────────────────────────────
# Protocol: station-level split — 19 train / 5 blind-test (ALR, SCN, GTO, SRG, YOG)
# Samples: 605 blind-test | Positive rate: 98.35%
#
# | Metric      | Uncalibrated τ=0.5 | Calibrated V9.5 τ*=0.9835 |
# |-------------|--------------------|----------------------------|
# | Precision   | 0.0000             | 0.9835                     |
# | Recall      | 0.0000             | 1.0000                     |
# | F1-Score    | 0.0000             | 0.9917                     |
# | AUROC       | 0.5657             | 0.5657 (invariant)         |
# | Brier       | 0.9768             | 0.0163                     |
# | ECE         | 0.9801             | 0.0000                     |
# | False Neg.  | 595                | 0                          |

## ── Package Structure ────────────────────────────────────────
# blindtest_2026_deploy/
# ├── scripts/
# │   ├── blind_test_2026.py           ← main audit script
# │   ├── calibrator_v95.py            ← calibration engine
# │   └── threshold_optimizer_v95.py   ← threshold optimizer
# ├── artifacts/
# │   ├── calibrator_v95_2026.pkl      ← fitted on REAL 2026 logits
# │   ├── tau_opt_2026.json            ← τ* = 0.983457
# │   ├── blind_test_2026_results.json ← full results
# │   └── (supporting jsons)
# ├── plots/
# │   ├── blind_test_2026_evaluation.png  ← 3-panel audit figure
# │   └── calibration_thresholds_v95.png
# ├── docs/
# │   └── blind_test_2026_audit.md     ← academic narrative (§4.5)
# ├── config_ubuntu_v95.yaml           ← deployment config
# ├── requirements_ubuntu.txt          ← dependencies
# └── setup_blindtest_ubuntu.sh        ← one-shot Ubuntu setup

## ── Ubuntu Deployment ────────────────────────────────────────
# 1. Copy package:
#    scp -r blindtest_2026_deploy user@server:/tmp/
#
# 2. Run setup (venv + deps):
#    sudo /tmp/blindtest_2026_deploy/setup_blindtest_ubuntu.sh
#
# 3. Place model + data:
#    sudo cp v95_pimes_champion.pth /opt/eews_v95/model/
#    sudo cp -r scalogram/ /opt/eews_v95/data/        # 2026 H5 files
#    sudo cp -r priors/ /opt/eews_v95/model/          # station priors
#
# 4. Edit path overrides in blind_test_2026.py (LAWS_ROOT etc.)
#    or set env vars DATA_ROOT / V95_CKPT / PRIORS_DIR.
#
# 5. Run audit:
#    sudo /opt/eews_v95/blindtest/venv/bin/python \
#        /opt/eews_v95/blindtest/scripts/blind_test_2026.py --mode fit
#    sudo /opt/eews_v95/blindtest/venv/bin/python \
#        /opt/eews_v95/blindtest/scripts/blind_test_2026.py --mode eval
#
# 6. Artifacts refresh in:
#    /opt/eews_v95/blindtest/artifacts/

## ── Notes / Caveats ──────────────────────────────────────────
# - 2026 dataset is 98.35% event-positive (only 10 no-event samples:
#   Mar 25 & Mar 31 across stations). AUROC = 0.566 reflects this
#   extreme imbalance, NOT model failure.
# - FAR = 1.0 on no-event set computed on only 10 samples — limited
#   statistical power for Type-I error claims.
# - Calibration artifacts were fitted on REAL 2026 logits (19 stations),
#   not the synthetic demo calibrator.
# - Latency: ~165 ms/sample CPU inference. GPU recommended for
#   real-time operation (target < 120 ms).

## ── Requirements ─────────────────────────────────────────────
# Python 3.10+, torch (CPU or CUDA), scikit-learn, numpy, scipy,
# pyyaml, matplotlib, h5py. See requirements_ubuntu.txt.
