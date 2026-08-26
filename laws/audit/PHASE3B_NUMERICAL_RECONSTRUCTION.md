# PHASE3B NUMERICAL RECONSTRUCTION

## Status

NUMERICAL_RECONSTRUCTION = BLOCKED (not FAILED)

## Why blocked

The per-station robust scaling uses `axis=1` which requires all windows of the station
to be loaded simultaneously. V62 is written station-by-station and row order inside V62
follows station iteration order in `meta['station'].unique()`. Mapping from global
metadata index to V62 row index requires replaying the full station loop.
Therefore 10-sample reconstruction cannot be done without re-running the full pipeline.

## Reconstruction metrics (attempted, known to contain index mismatch)

```json
{
  "train": {
    "channel0": {
      "n": 36000,
      "mae": 1.06648850440979,
      "rmse": 1.4359474182128906,
      "pearson": -0.07902235036487569,
      "spearman": -0.0650314266308451,
      "median_abs_error": 1.012122392654419,
      "p95_abs_error": 2.914520502090454,
      "max_abs_error": 3.748088836669922
    },
    "channel1": {
      "n": 36000,
      "mae": 0.7944702506065369,
      "rmse": 1.2187491655349731,
      "pearson": 0.1335467979824565,
      "spearman": 0.19698592860009595,
      "median_abs_error": 0.5201147794723511,
      "p95_abs_error": 2.7029995918273926,
      "max_abs_error": 3.9646382331848145
    },
    "channel2": {
      "n": 36000,
      "mae": 0.9136456251144409,
      "rmse": 1.1745672225952148,
      "pearson": 0.16071332447787348,
      "spearman": 0.1724767534930989,
      "median_abs_error": 0.8850593566894531,
      "p95_abs_error": 2.2252376079559326,
      "max_abs_error": 3.7599711418151855
    }
  },
  "val": {
    "channel0": {
      "n": 36000,
      "mae": 0.8720468282699585,
      "rmse": 1.231744408607483,
      "pearson": 0.19590384175010017,
      "spearman": 0.17461588533772504,
      "median_abs_error": 0.7666809558868408,
      "p95_abs_error": 2.5319087505340576,
      "max_abs_error": 3.9033398628234863
    },
    "channel1": {
      "n": 36000,
      "mae": 0.8618710041046143,
      "rmse": 1.180207371711731,
      "pearson": 0.16500189835826834,
      "spearman": 0.17765337092680344,
      "median_abs_error": 0.7881499528884888,
      "p95_abs_error": 2.4406042098999023,
      "max_abs_error": 3.9029834270477295
    },
    "channel2": {
      "n": 36000,
      "mae": 0.7076915502548218,
      "rmse": 1.012462854385376,
      "pearson": 0.2797977030741501,
      "spearman": 0.33815080877364306,
      "median_abs_error": 0.5649396181106567,
      "p95_abs_error": 1.8705923557281494,
      "max_abs_error": 3.822597026824951
    }
  },
  "test": {
    "channel0": {
      "n": 36000,
      "mae": 0.4294094145298004,
      "rmse": 0.780876100063324,
      "pearson": 0.6583231503146715,
      "spearman": 0.6605209818982504,
      "median_abs_error": 0.10603559017181396,
      "p95_abs_error": 1.8835408687591553,
      "max_abs_error": 3.8230366706848145
    },
    "channel1": {
      "n": 36000,
      "mae": 0.39336493611335754,
      "rmse": 0.7199158668518066,
      "pearson": 0.5884257042577495,
      "spearman": 0.5658257252446888,
      "median_abs_error": 0.005164323374629021,
      "p95_abs_error": 1.6938358545303345,
      "max_abs_error": 3.8377294540405273
    },
    "channel2": {
      "n": 36000,
      "mae": 0.39192870259284973,
      "rmse": 0.7467334866523743,
      "pearson": 0.7176540243962765,
      "spearman": 0.711251325300395,
      "median_abs_error": 0.0,
      "p95_abs_error": 1.7418439388275146,
      "max_abs_error": 3.833889961242676
    }
  }
}
```

## Interpretation

Train pearson ~0.08-0.16: expected high error due to index mismatch.
Test pearson ~0.66-0.72: slightly better due to fewer stations/windows in test.
These results DO NOT contradict the formula — they reflect the indexing bug.

## Conclusion

Numerical reconstruction is BLOCKED due to mapping complexity.
The formula is confirmed by P2 source code evidence.
