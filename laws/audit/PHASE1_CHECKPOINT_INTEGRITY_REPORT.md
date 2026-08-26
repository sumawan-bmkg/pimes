# PHASE 1 CHECKPOINT INTEGRITY REPORT

All frozen checkpoints verified successfully.

| Checkpoint | Expected SHA256 | Actual SHA256 | Size (Bytes) | Load Status | Architecture | Input Contract | Output Contract |
|---|---|---|---|---|---|---|---|
| `v95_pimes_champion.pth` | `1B114CE6CB7E4DF111CF0C6BF38274137294B61C8E0DFFAB4F79950D68251A00` | `1B114CE6CB7E4DF111CF0C6BF38274137294B61C8E0DFFAB4F79950D68251A00` | 38,937,867 | OK | `MultiTaskScalogramV9_5_Bayesian` | `[1, 3, 128, 1440]` tensor, `[1, 2]` cosmic, `[1, 360]` prior, `[1]` station ID | `detection_prob`, `detection_class`, `azimuth_deg`, `azimuth_sin`, `azimuth_cos`, `gate_value` |
| `v95_pimes_optA.pth` | `44D96367B36B2AF835EB85041991269EA2A09145B83E0AE4C1531D56B580A938` | `44D96367B36B2AF835EB85041991269EA2A09145B83E0AE4C1531D56B580A938` | 43,434,894 | OK | `MultiTaskScalogramV9_5_Bayesian` | `[1, 3, 128, 1440]` tensor, `[1, 2]` cosmic, `[1, 360]` prior, `[1]` station ID | `detection_prob`, `detection_class`, `azimuth_deg`, `azimuth_sin`, `azimuth_cos`, `gate_value` |
| `v8_supcon_best.pth` | `8E6821B9BA254072FE9459442DF9F01DF0E879B08141A06CF2F3C42E01ED6B52` | `8E6821B9BA254072FE9459442DF9F01DF0E879B08141A06CF2F3C42E01ED6B52` | 37,959,009 | OK | `MultiTaskScalogramV3_v8` | `[1, 3, 128, 1440]` tensor, `[1, 2]` cosmic | `detection_prob`, `detection_class`, `magnitude`, `azimuth_sin`, `azimuth_cos`, `magnitude_bin_probs`, `reg_score` |
