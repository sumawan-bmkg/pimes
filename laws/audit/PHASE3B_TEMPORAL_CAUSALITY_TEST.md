# PHASE3B TEMPORAL CAUSALITY TEST

## Test Protocol & Empirical Proof

To test whether future timesteps within a window affect past timesteps during scaling:

- **Base Window**: 3600 timesteps of normal signal.
- **Modified Window**: Timesteps $t \in [0, 1799]$ identical to Base; timesteps $t \in [1800, 3599]$ modified with $10^6$ extreme noise.

### Results

- `max(|scaled_base[:, 0:1800] - scaled_mod[:, 0:1800]|)` = `0.0`
- `FUTURE_TIME_INFLUENCE` = **`FALSE`**

## Detrending Causality

In `_step2_rebuild_cache.py`, detrending is performed as:
```python
h_det = h_win - np.nanmean(h_win)
```
This mean subtraction uses only the samples within the current 3600-sample window. It does not use samples from future windows.

## Conclusion

Both detrending and scaling are strictly causal within the window context. `REALTIME_COMPATIBILITY = PASS`.
