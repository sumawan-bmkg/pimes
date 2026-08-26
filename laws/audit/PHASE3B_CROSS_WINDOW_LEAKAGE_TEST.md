# PHASE3B CROSS-WINDOW LEAKAGE TEST

## Test Protocol & Empirical Proof

To test whether windows interact during scaling, two synthetic datasets were evaluated using the production scaling function `prod_scale(X)`:

- **Dataset A**: Window 0 (normal random values), Window 1 (normal random values).
- **Dataset B**: Window 0 (identical to A), Window 1 (scaled by $10^8$ outlier noise).

### Results

- `max(|scaled_A[0] - scaled_B[0]|)` = `0.0`
- `CROSS_WINDOW_DEPENDENCE` = **`FALSE`**

### Train / Test Independence Test

- **Dataset A**: 10 Train windows + 5 Normal Test windows.
- **Dataset B**: 10 Train windows (identical) + 5 Test windows multiplied by $10^9$.

### Results

- `max(|scaled_train_A - scaled_train_B|)` = `0.0`
- `TEST_INFLUENCE_ON_TRAIN` = **`FALSE`**

## Conclusion

The V62 scaling transformation is completely decoupled across windows. No temporal data leakage exists in the scaling step.
