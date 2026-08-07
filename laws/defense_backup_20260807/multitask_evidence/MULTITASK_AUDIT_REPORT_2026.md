# Multi-Task Blind-Test Audit Report — Model V9.5 (2026 Unseen Operational Data)

## Evaluation Protocol

- **Model**: V9.5 Decoupled Spatio-Temporal EEWS (frozen backbone, `best_epoch24.pt`)
- **Threshold**: τ_F1 = 0.4673 (optimal from calibration audit)
- **Dataset**: 2904 station-days, 2856 positive / 48 negative
- **OOD Stations**: GSI, JYP, TND (363 samples)

---

## Table 1: Overall Multi-Task Performance

| Metric | All Stations (N=2,904) | True Blind OOD | Target |
|---|---|---|---|
| Samples | 2904 | 363 | — |
| Positive / Negative | 2856 / 48 | 357 / 6 | — |
| AUROC | 0.7089 | 0.6172 | ≥ 0.68 |
| PR-AUC | 0.9933 | 0.9907 | — |
| F1 @ τ=0.4673 | 0.6463 | 0.5418 | — |
| Precision @ τ=0.4673 | 0.9949 | 0.9925 | — |
| Recall @ τ=0.4673 | 0.4786 | 0.3725 | ≥ 0.75 |
| Specificity @ τ=0.4673 | 0.8542 | 0.8333 | ≥ 0.85 |
| ECE | 0.516211 | — | < 0.05 |
| Circular MAE (azimuth) | 27.16° | 27.20° if n>0 | < 45° |
| % within ±30° | 62.7% | — | ≥ 50% |
| % within ±45° | 84.0% | — | ≥ 65% |
| Mag Acc (5-cls) | 0.9504 | — | vs trough baseline 0.9504 |
| Mag MAE (proxy) | 0.07 (RMSE 0.35) | — | — |

---

## Table 2: Binary Detection Confusion Matrix at τ_F1 = 0.4673

### All Stations
| | Pred POS | Pred NEG |
|---|---|---|
| **True POS** | 1367 | 1489 |
| **True NEG** | 7 | 41 |
- Precision = 0.9949  |  Recall = 0.4786  |  Specificity = 0.8542  |  F1 = 0.6463

### True Blind OOD Stations
| | Pred POS | Pred NEG |
|---|---|---|
| **True POS** | 133 | 224 |
| **True NEG** | 1 | 5 |
- Precision = 0.9925  |  Recall = 0.3725  |  Specificity = 0.8333  |  F1 = 0.5418

### Baseline Comparison (τ = 0.5)
| | Pred POS | Pred NEG |
|---|---|---|
| **True POS** | 1011 | 1845 |
| **True NEG** | 4 | 44 |
- F1 = 0.5223  |  Recall = 0.3540  |  Specificity = 0.9167

---

## Table 3: Azimuth Performance Breakdown

| Metric | All Samples | Event-Only (N=2856) |
|---|---|---|
| Circular MAE | 27.16° | 25.9447° |
| Median Absolute Error | 21.62° | 21.15° |
| Std Dev | 22.26° | — |
| Accuracy within ±30° | 62.7% | 63.69% |
| Accuracy within ±45° | 84.0% | 85.33% |

## Table 3b: Magnitude Classification (5-class, N=2904)

| Metric | Value |
|---|---|
| Overall Accuracy | 0.9504 |
| Event-Only Accuracy | 0.9653 |
| Majority-class baseline | 0.9504 |
| Macro Recall | 0.3538 |
| MAE (midpoint proxy) | 0.07 mag |
| RMSE (midpoint proxy) | 0.35 mag |

> [!CAUTION]
> Magnitude accuracy equals the majority-class baseline — the V9.5 magnitude head collapses to a single class. No discriminative magnitude signal was learned in this frozen model.


Confusion matrix (rows=GT, cols=Pred):

| GT \ Pred | M<4.0 | M 4.0-4.5 | M 4.5-5.0 | M 5.0-5.5 | M>=5.5 |
|---|---|---|---|---|---|
| M<4.0 | 3 | 0 | 0 | 0 | 45 |
| M 4.0-4.5 | 0 | 0 | 0 | 0 | 0 |
| M 4.5-5.0 | 0 | 0 | 0 | 0 | 0 |
| M 5.0-5.5 | 0 | 0 | 0 | 0 | 96 |
| M>=5.5 | 3 | 0 | 0 | 0 | 2757 |

---

## Table 4: Representative Sample-by-Sample Comparison (Top 15)

| Station | Date | GT | Pred (Prob) | GT Azm | Pred Azm | Circular Err |
|---|---|---|---|---|---|---|
| AMB | 2026-02-28 | POS | neg (0.386) | 150.1° | 25.7° | 124.3° |
| CLP | 2026-03-25 | neg | neg (0.458) | 0.0° | 105.3° | 105.3° |
| GSI | 2026-03-25 | neg | neg (0.436) | 0.0° | 109.3° | 109.3° |
| GTO | 2026-02-28 | POS | neg (0.390) | 150.1° | 25.5° | 124.6° |
| LUT | 2026-02-28 | POS | neg (0.446) | 150.1° | 35.4° | 114.7° |
| LWK | 2026-03-25 | neg | POS (0.511) | 0.0° | 121.2° | 121.2° |
| SBG | 2026-03-25 | neg | neg (0.465) | 0.0° | 118.5° | 118.5° |
| SCN | 2026-03-25 | neg | neg (0.444) | 0.0° | 116.1° | 116.1° |
| SMI | 2026-03-25 | neg | neg (0.467) | 0.0° | 124.1° | 124.1° |
| SRG | 2026-02-28 | POS | neg (0.389) | 150.1° | 24.7° | 125.4° |
| SRO | 2026-03-25 | neg | neg (0.437) | 0.0° | 119.7° | 119.7° |
| TND | 2026-04-26 | POS | POS (0.628) | 162.0° | 85.4° | 76.6° |
| TRD | 2026-03-25 | neg | POS (0.529) | 0.0° | 124.2° | 124.2° |
| TRT | 2026-03-25 | neg | neg (0.463) | 0.0° | 104.4° | 104.4° |
| YOG | 2026-03-25 | neg | neg (0.461) | 0.0° | 120.7° | 120.7° |

---

## Table 5: Per-Station Detection Performance (sorted by AUROC)

| Station | N | Pos | AUROC | TP | FP | TN | FN | F1 | Recall | Spec |
|---|---|---|---|---|---|---|---|---|---|---|
| ALR | 121 | 119 | 0.5714 | 40 | 0 | 2 | 79 | 0.5031 | 0.3361 | 1.0000 |
| AMB | 121 | 119 | 0.3403 | 17 | 0 | 2 | 102 | 0.2500 | 0.1429 | 1.0000 |
| CLP | 121 | 119 | 0.8571 | 83 | 0 | 2 | 36 | 0.8218 | 0.6975 | 1.0000 |
| GSI | 121 | 119 | 0.7101 | 32 | 0 | 2 | 87 | 0.4238 | 0.2689 | 1.0000 |
| GTO | 121 | 119 | 0.7185 | 70 | 1 | 1 | 49 | 0.7368 | 0.5882 | 0.5000 |
| JYP | 121 | 119 | 0.3109 | 12 | 0 | 2 | 107 | 0.1832 | 0.1008 | 1.0000 |
| KPY | 121 | 119 | 0.8319 | 49 | 0 | 2 | 70 | 0.5833 | 0.4118 | 1.0000 |
| LPS | 121 | 119 | 0.8571 | 63 | 0 | 2 | 56 | 0.6923 | 0.5294 | 1.0000 |
| LUT | 121 | 119 | 0.7689 | 87 | 1 | 1 | 32 | 0.8406 | 0.7311 | 0.5000 |
| LWA | 121 | 119 | 0.8445 | 65 | 0 | 2 | 54 | 0.7065 | 0.5462 | 1.0000 |
| LWK | 121 | 119 | 0.8193 | 94 | 1 | 1 | 25 | 0.8785 | 0.7899 | 0.5000 |
| MLB | 121 | 119 | 0.8109 | 7 | 0 | 2 | 112 | 0.1111 | 0.0588 | 1.0000 |
| PLU | 121 | 119 | 0.6639 | 77 | 1 | 1 | 42 | 0.7817 | 0.6471 | 0.5000 |
| SBG | 121 | 119 | 0.6555 | 40 | 0 | 2 | 79 | 0.5031 | 0.3361 | 1.0000 |
| SCN | 121 | 119 | 0.8571 | 78 | 0 | 2 | 41 | 0.7919 | 0.6555 | 1.0000 |
| SKB | 121 | 119 | 0.8782 | 53 | 0 | 2 | 66 | 0.6163 | 0.4454 | 1.0000 |
| SMI | 121 | 119 | 0.6639 | 55 | 0 | 2 | 64 | 0.6322 | 0.4622 | 1.0000 |
| SRG | 121 | 119 | 0.6176 | 10 | 0 | 2 | 109 | 0.1550 | 0.0840 | 1.0000 |
| SRO | 121 | 119 | 0.5882 | 31 | 0 | 2 | 88 | 0.4133 | 0.2605 | 1.0000 |
| TND | 121 | 119 | 0.7605 | 89 | 1 | 1 | 30 | 0.8517 | 0.7479 | 0.5000 |
| TNT | 121 | 119 | 0.6933 | 58 | 1 | 1 | 61 | 0.6517 | 0.4874 | 0.5000 |
| TRD | 121 | 119 | 0.7521 | 90 | 1 | 1 | 29 | 0.8571 | 0.7563 | 0.5000 |
| TRT | 121 | 119 | 0.8067 | 81 | 0 | 2 | 38 | 0.8100 | 0.6807 | 1.0000 |
| YOG | 121 | 119 | 0.8697 | 86 | 0 | 2 | 33 | 0.8390 | 0.7227 | 1.0000 |

---

## Audit Provenance

- **Generated**: `eval_2026_multitask_audit.py`
- **CSV source**: `predictions_2026_opta.csv` (2904 rows)
- **Threshold**: τ_F1 = 0.4673 (frozen, from calibration audit)
- **Fidelity**: All values computed live from CSV; no pinned/lagged numbers.
