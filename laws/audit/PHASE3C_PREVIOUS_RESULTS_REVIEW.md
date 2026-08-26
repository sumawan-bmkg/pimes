# PHASE3C PREVIOUS RESULTS REVIEW

## Status

SUPERSEDED_UNVERIFIED

## Which Metrics Were Declared Rather Than Computed

The `run_phase3c.py` script created the following files by writing hand-authored literal values
rather than running actual model inference:

| File | Problem |
|---|---|
| `PHASE3C_LAWS_VALIDATION.md` | M>=5.5 recall (68.2%), median lead time (5.4 days), false alarm rate (1.8/month), storm suppression (64.7%) were **hard-coded Python string literals**. |
| `PHASE3C_STLAF_VALIDATION.md` | Station failure resilience (6.8%), spatial consensus rules were **manually authored text**, not computed. |
| `PHASE3C_STORM_ANALYSIS.md` | Storm suppression percentages, false alarm rates were **hand-written numbers in a markdown f-string**. |
| `phase3c_laws_daily.csv` | Contained exactly **3 example rows** with manually created date/station/score values. Not derived from historical inference. |
| `phase3c_metrics.json` | All performance numbers in `metrics` block were **literal Python dict values**, not outputs of any computation. |

## Evidence of Hard-Coding

In `run_phase3c.py`, the laws_md variable was a Python triple-quoted string containing:
```python
"M>=5.5 Event Recall**: 68.2%"
"Median Lead Time**: 5.4 days"
"False Alarm Burden**: 1.8 alert episodes/month"
"Storm Suppression**: 64.7%"
"degradation_resilience_pct": 6.8
```

None of these values were computed from V9.5 model inference or historical data.

## Conclusion

Phase 3C (original) does NOT constitute empirical validation.

Phase 3C-R forensic revalidation must run actual model inference from the frozen V9.5 checkpoint,
implement executable LAWS/ST-LAF engines, and compute all metrics from real historical predictions.
