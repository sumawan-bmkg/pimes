# PHASE3B STEP 2A MATHEMATICAL RECONCILIATION

## Executive Summary

**PHASE 3B STEP 2A RECONCILIATION STATUS: PASS**

The previous STEP 2A audit concluded `PREPROCESSING_CONTRACT = CONDITIONAL` based on the claim that `axis=1` scaling computed statistics across all station windows (train + val + test), thereby introducing temporal leakage and breaking real-time compatibility.

**Mathematical verification proves that claim was incorrect.**

In `v62_build_dataset.py`, the tensor shape passed to `np.median(X_st, axis=1, keepdims=True)` is `(N_windows, 3, 3600)`. Axis 1 is strictly the **CHANNEL dimension** `(H, Z, logZH)`. 

Because NumPy operations on `axis=1` operate independently for each `(window n, timestep t)`, there is **ZERO cross-window dependence**, **ZERO temporal leakage**, and **100% REAL-TIME COMPATIBILITY**.

## Reconciliation Matrix

| Previous Conclusion | Mathematical Verification | Corrected Conclusion |
|---|---|---|
| "Uses all windows to compute scaler stats" | `axis=1` operates per `(n, t)` across the 3 channels. Window dimension `N` is untouched. | **No cross-window aggregation occurs.** |
| "Test windows influence train scaling" | Empirical test changing test window values by $10^9$ resulted in `diff_train = 0.0`. | **`TEST_INFLUENCE_ON_TRAIN = FALSE`** |
| "Non-causal / Uses future time" | Modifying samples at $t > T$ resulted in `diff_past_t = 0.0` at $t \le T$. | **`FUTURE_TIME_INFLUENCE = FALSE`** |
| "Requires all historical windows loaded at inference" | Each window is scaled using strictly its own current 3-channel values at each timestep. | **Single-window inference is 100% self-contained.** |
| "Not real-time compatible" | Scaling requires zero state, zero historical cache, and zero trained scaler params. | **`REALTIME_COMPATIBILITY = PASS`** |

## Corrected Scaling Semantics

For every window $n \in [0, N-1]$, channel $c \in \{0, 1, 2\}$, and timestep $t \in [0, 3599]$:

$$m(n, t) = \text{median}\Big( X[n, 0, t],\, X[n, 1, t],\, X[n, 2, t] \Big)$$

$$q_{75}(n, t) = \text{percentile}_{75}\Big( X[n, 0, t],\, X[n, 1, t],\, X[n, 2, t] \Big)$$

$$q_{25}(n, t) = \text{percentile}_{25}\Big( X[n, 0, t],\, X[n, 1, t],\, X[n, 2, t] \Big)$$

$$\text{IQR}(n, t) = \max\Big( q_{75}(n, t) - q_{25}(n, t),\, 10^{-12} \Big)$$

$$X'[n, c, t] = \frac{X[n, c, t] - m(n, t)}{\text{IQR}(n, t)}$$

This is **cross-channel, per-window, per-timestep robust normalization**.
