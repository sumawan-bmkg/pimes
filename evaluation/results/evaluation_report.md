# LAWS V9.5 Evaluation Report

**Generated:** 2026-07-24 10:18:11
**Samples:** 5
**Model:** V9.5 PIMES Champion (v95_pimes_champion.pth)
**Device:** CPU

## Per-Sample Results

| # | Sample | Label | P(event) | Pred | Confidence | Azimuth | Gate | Storm | Latency |
|---|--------|-------|----------|------|------------|---------|------|-------|---------|
| 1 | EQ001 | EQ | 0.1729 | no-event | 0.83 | 40.5 | 0.9989 | clear | 202.0ms |
| 2 | EQ002 | EQ | 0.0875 | no-event | 0.91 | 103.3 | 0.9953 | STORM | 152.2ms |
| 3 | NE001 | NE | 0.0000 | no-event | 1.00 | 0.4 | 0.9976 | clear | 148.4ms |
| 4 | NE002 | NE | 0.0000 | no-event | 1.00 | 0.4 | 0.9976 | clear | 146.4ms |
| 5 | NE003 | NE | 0.0000 | no-event | 1.00 | 0.3 | 0.9977 | clear | 145.8ms |

## Confusion Matrix

| | Predicted Event | Predicted Non-Event |
|---|---|---|
| **Actual Event** | TP=0 | FN=2 |
| **Actual Non-Event** | FP=0 | TN=3 |

## Metrics

- **Accuracy:** 60.0%
- **Precision:** 0.0%
- **Recall:** 0.0%
- **F1 Score:** 0.0000
- **Threshold:** 0.5

## Multitask Output (Event Samples Only)

| Sample | True Mag | Predicted Azimuth | True Azimuth | Az Error |
|--------|----------|-------------------|--------------|----------|
| EQ001 | M4 | 40.5 | 87.1 | 46.5 |
| EQ002 | M4 | 103.3 | 96.1 | 7.3 |

## Architecture Summary

```
Input: (1, 3, 128, 1440) scalogram tensor
  |
  v
V8 Backbone: EfficientNet-B1 -> BiGRU -> SpatialGNN
  |
  v
Cosmic Gate: Kp/Dst normalization -> storm filter
  |
  v
V9.5 BayesianAzimuthHead:
  Station Embedding (23x32)
  ConditionalTemporalAttention (physics + station)
  Prior Projection (360 -> 160)
  Gated Fusion -> Detection + Azimuth
  |
  v
Output: event_prob, magnitude, azimuth, gate_value
```