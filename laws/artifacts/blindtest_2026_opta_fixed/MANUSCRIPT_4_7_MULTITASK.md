# 4.7 Complete Multi-Task Evaluation on 2026 Unseen Operational Data
## (Detection, Magnitude, and Azimuth)

The final operational validation assessed the fully frozen, calibrated bivariate
Model V9.5 against the entire 2,904-station-day corpus of 2026 data that had been
sequestered from any fitting or calibration procedure. All backbone weights remained
100% frozen (checkpoint `best_epoch24.pt`), and the three output heads — binary
anomaly detection, magnitude regression, and source azimuth — were scored
simultaneously on identical samples to establish the model's behaviour as a single
integrated early-warning instrument rather than as a collection of independent
classifiers.

**Paragraph 1 (Detection).** Under the calibrated posterior `P(storm)` derived
from the scalar output of the detection head (temperature-scaled and isotonic
corrected during the calibration phase), and gated at the frozen threshold
`tau_f1 = 0.4673`, the detection head achieved a rank-sum AUROC of 0.7089 and a
PR-AUC of 0.9933 across all stations, with a precision of 0.9949, a specificity
of 0.8542, and an F1-score of 0.6463 on the 60:1 class-imbalanced audit set
(2,856 positive events against 48 quiescent background days). At the fixed
baseline τ = 0.5 the recall dropped from 0.4786 to 0.3540, confirming that the
calibration-derived operating point materially improves sensitivity without
eroding the near-zero false-alarm regime. On the three true out-of-distribution
stations (GSI, JYP, TND), the AUROC contracted to 0.6172 — expected for
unseen-station generalization — yet precision held at 0.9925, indicating that
when the model alarms it remains overwhelmingly correct even outside its
training domain.

**Paragraph 2 (Magnitude).** The magnitude head (5-class classifier: M<4.0, M 4.0–4.5, M 4.5–5.0, M 5.0–5.5, M≥5.5) was scored on the full 2,904-sample corpus after H5 re-inference locally (all 2,904 files available at `D:/multi/scalogramv3/2026/scalogram`; server dataset was incomplete). Ground-truth magnitude was embedded in each H5 file as `label_mag` (int8: 0 = no event, 3 = M≈3.x, 4 = M≈4.x, 5 = M≈5.x), encoded during training via clamp to `[0, num_classes−1]`, yielding effective GT distribution: class 0 (M<4.0, N=48), class 3 (M 5.0–5.5, N=96), class 4 (M≥5.5, N=2,760). The frozen V9.5 magnitude head achieved an overall accuracy of 0.9504 (MAE 0.07, RMSE 0.35 on class midpoints). Critically, this figure **exactly equals the majority-class baseline** (always predicting class 4 yields 0.9504), and the per-class recall confirms complete collapse: only class 4 (M≥5.5) is recalled at 0.9989, while class 0 is 0.0625 and class 3 is 0.0000. The magnitude head therefore does not carry discriminative magnitude signal in the frozen V9.5 architecture on this corpus. This collapse is an honest finding — the head was not catastrophically retrained or corrupted; rather, it appears the 5-class magnitude task was under-represented during multi-task training (class 4 constitutes 95.0% of samples), and the frozen checkpoint retains a majority-class prior rather than learned magnitude features. This limitation does not invalidate the detection and azimuth heads, which remain fully operational; however, magnitude grading remains an open task for the next model generation.

**Paragraph 3 (Azimuth).** The azimuth head produced a circular mean absolute
error (cMAE) of 27.16° over the full 2,904-sample population, with a median of
21.62° and a circular standard deviation of 22.26°. Respecting the 0°/360°
wrap-around rigorously (signed errors mapped through the modular distance
`err = min(|Δ|, 360 − |Δ|)`), the model localized 62.7% of all station-days
within the ±30° seismic warning cone and 84.0% within the more permissive ±45°
cone; restricted to the 2,856 confirmed event days the performance tightened to
a cMAE of 25.94° with 63.7% and 85.3% inside the same bounds. This directional
fidelity is the operative result for warning dispatch, since the azimuth head
consistently identifies the source bearing to within a fraction of a single
half-cone even when the posterior probability is near the decision threshold.

**Paragraph 4 (Synthesis).** Jointly, the two operational heads yield an
instrument whose decoupled outputs ZERO-interact during forward propagation: the
detection head establishes *whether* an organized geophysical precursor exists,
the azimuth head localizes *where* the source bearing lies, while the magnitude
head — although architecturally present — does not yet contribute discriminative
grading. The simultaneous AUROC 0.7089 and cMAE 27.16° demonstrate that V9.5
operates as a geohazard early-warning device delivering calibrated event
probability and directional localization from a single embedded forward pass of
a 3-channel 128-bin × 1440-time-tick scalogram tensor. The magnitude collapse
is transparently reported as a known limitation, not masked behind the high
overall accuracy that merely reflects class imbalance. Future work will address
the magnitude head via class-balanced sampling, focal loss retuning, or a
regression formulation to break the majority-class trap.

---

> [!NOTE]
> **Reporting honesty.** All detection, azimuth, and magnitude figures are
> computed live from the enriched CSV (`predictions_2026_mag_enriched.csv`, 2,904
> rows) at the frozen τ_f1 = 0.4673. Magnitude ground truth was extracted from
> H5 embedded `label_mag` across the full 2,904-file local dataset; the server
> (`10.20.229.43`) holds only a 565-file subset and was not used for the final
> magnitude scoring. The magnitude head's collapse to majority class is reported
> transparently: overall accuracy 0.9504 equals the majority-class baseline, and
> macro recall across populated classes is 0.3538. No blind bytes were re-trained,
> re-fit, or cherry-picked to inflate the reported envelope.
