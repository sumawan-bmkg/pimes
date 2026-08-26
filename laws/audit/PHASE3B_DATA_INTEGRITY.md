# PHASE3B DATA INTEGRITY

## Scope

STEP 1 only. No replay. No training. No deployment. No checkpoint modification.

## Dataset

`D:\multi\scalogramv3\debug\mag_v2b_swa\v62\V62_DATASET.h5`

## Status

**FAIL**

## Raw provenance limitation

V62 is derived data. P4 raw BMKG H/D/Z provenance remains unverified.

## HDF5 keys

```json
[
  "X_test",
  "X_train",
  "X_val",
  "dates_test",
  "dates_train",
  "dates_val",
  "event_labels55_test",
  "event_labels55_train",
  "event_labels55_val",
  "event_labels60_test",
  "event_labels60_train",
  "event_labels60_val",
  "event_labels_test",
  "event_labels_train",
  "event_labels_val",
  "stations_test",
  "stations_train",
  "stations_val"
]
```

## Split audit summary

```json
{
  "train": {
    "x_stats_sampled": {
      "shape": [
        1024,
        3,
        3600
      ],
      "dtype": "float32",
      "nan_count": 0,
      "inf_count": 0,
      "min": -1.9999990463256836,
      "max": 1.9999990463256836,
      "mean": 0.019647443667054176,
      "std": 0.9186604022979736
    },
    "channel_stats_sampled": {
      "ch0": {
        "shape": [
          3686400
        ],
        "dtype": "float32",
        "nan_count": 0,
        "inf_count": 0,
        "min": -1.9999878406524658,
        "max": 1.9999990463256836,
        "mean": 0.008027932606637478,
        "std": 1.001825213432312
      },
      "ch1": {
        "shape": [
          3686400
        ],
        "dtype": "float32",
        "nan_count": 0,
        "inf_count": 0,
        "min": -1.9999990463256836,
        "max": 1.999997854232788,
        "mean": 0.1903734803199768,
        "std": 0.8453369736671448
      },
      "ch2": {
        "shape": [
          3686400
        ],
        "dtype": "float32",
        "nan_count": 0,
        "inf_count": 0,
        "min": -1.9999784231185913,
        "max": 1.999985694885254,
        "mean": -0.13945908844470978,
        "std": 0.8711861371994019
      }
    },
    "channel_relationship": {
      "formula": "channel2_minus_log10_absZ_over_absH_eps1e-6",
      "n": 3686400,
      "mae": 3.602794647216797,
      "median_abs_error": 4.43025016784668,
      "p95_abs_error": 7.144540786743164,
      "corr": 0.23549475805148318
    },
    "labels": {
      "event_labels_train": {
        "shape": [
          88111
        ],
        "dtype": "int8",
        "positive": 32749,
        "negative": 55362,
        "unique": [
          0,
          1
        ]
      },
      "event_labels55_train": {
        "shape": [
          88111
        ],
        "dtype": "int8",
        "positive": 2964,
        "negative": 85147,
        "unique": [
          0,
          1
        ]
      },
      "event_labels60_train": {
        "shape": [
          88111
        ],
        "dtype": "int8",
        "positive": 1107,
        "negative": 87004,
        "unique": [
          0,
          1
        ]
      }
    },
    "dates": {
      "shape": [
        88111
      ],
      "dtype": "int32",
      "min": 20180101,
      "max": 20211218,
      "duplicate_count": 87221,
      "monotonic_non_decreasing": false
    },
    "stations": {
      "shape": [
        88111
      ],
      "dtype": "object",
      "sample_unique_count": 1,
      "sample_unique": [
        "MLB"
      ]
    }
  },
  "val": {
    "x_stats_sampled": {
      "shape": [
        695,
        3,
        3600
      ],
      "dtype": "float32",
      "nan_count": 0,
      "inf_count": 0,
      "min": -1.999999761581421,
      "max": 1.9999977350234985,
      "mean": 0.0064489953219890594,
      "std": 0.9045220613479614
    },
    "channel_stats_sampled": {
      "ch0": {
        "shape": [
          2502000
        ],
        "dtype": "float32",
        "nan_count": 0,
        "inf_count": 0,
        "min": -1.999999761581421,
        "max": 1.9999977350234985,
        "mean": -0.01897447369992733,
        "std": 1.010879397392273
      },
      "ch1": {
        "shape": [
          2502000
        ],
        "dtype": "float32",
        "nan_count": 0,
        "inf_count": 0,
        "min": -1.9999980926513672,
        "max": 1.9999868869781494,
        "mean": 0.07799243181943893,
        "std": 0.9545667171478271
      },
      "ch2": {
        "shape": [
          2502000
        ],
        "dtype": "float32",
        "nan_count": 0,
        "inf_count": 0,
        "min": -1.999906301498413,
        "max": 1.9999749660491943,
        "mean": -0.03967097029089928,
        "std": 0.7165987491607666
      }
    },
    "channel_relationship": {
      "formula": "channel2_minus_log10_absZ_over_absH_eps1e-6",
      "n": 2502000,
      "mae": 2.646121025085449,
      "median_abs_error": 0.8157470226287842,
      "p95_abs_error": 7.074567794799805,
      "corr": 0.22406749129914671
    },
    "labels": {
      "event_labels_val": {
        "shape": [
          695
        ],
        "dtype": "int8",
        "positive": 0,
        "negative": 695,
        "unique": [
          0
        ]
      },
      "event_labels55_val": {
        "shape": [
          695
        ],
        "dtype": "int8",
        "positive": 0,
        "negative": 695,
        "unique": [
          0
        ]
      },
      "event_labels60_val": {
        "shape": [
          695
        ],
        "dtype": "int8",
        "positive": 0,
        "negative": 695,
        "unique": [
          0
        ]
      }
    },
    "dates": {
      "shape": [
        695
      ],
      "dtype": "int32",
      "min": 20220219,
      "max": 20221203,
      "duplicate_count": 679,
      "monotonic_non_decreasing": false
    },
    "stations": {
      "shape": [
        695
      ],
      "dtype": "object",
      "sample_unique_count": 3,
      "sample_unique": [
        "LUT",
        "MLB",
        "TRT"
      ]
    }
  },
  "test": {
    "x_stats_sampled": {
      "shape": [
        1024,
        3,
        3600
      ],
      "dtype": "float32",
      "nan_count": 0,
      "inf_count": 0,
      "min": -1.9999984502792358,
      "max": 1.9999994039535522,
      "mean": 0.01425619050860405,
      "std": 0.9081832766532898
    },
    "channel_stats_sampled": {
      "ch0": {
        "shape": [
          3686400
        ],
        "dtype": "float32",
        "nan_count": 0,
        "inf_count": 0,
        "min": -1.999997854232788,
        "max": 1.9999948740005493,
        "mean": -0.006707844324409962,
        "std": 1.0208184719085693
      },
      "ch1": {
        "shape": [
          3686400
        ],
        "dtype": "float32",
        "nan_count": 0,
        "inf_count": 0,
        "min": -1.9999984502792358,
        "max": 1.9999994039535522,
        "mean": 0.1127624362707138,
        "std": 0.8200114369392395
      },
      "ch2": {
        "shape": [
          3686400
        ],
        "dtype": "float32",
        "nan_count": 0,
        "inf_count": 0,
        "min": -1.9999943971633911,
        "max": 1.9999955892562866,
        "mean": -0.06328602135181427,
        "std": 0.8624069690704346
      }
    },
    "channel_relationship": {
      "formula": "channel2_minus_log10_absZ_over_absH_eps1e-6",
      "n": 3686400,
      "mae": 3.3487346172332764,
      "median_abs_error": 4.143888473510742,
      "p95_abs_error": 7.145934581756592,
      "corr": 0.21405224685244728
    },
    "labels": {
      "event_labels_test": {
        "shape": [
          1076
        ],
        "dtype": "int8",
        "positive": 214,
        "negative": 862,
        "unique": [
          0,
          1
        ]
      },
      "event_labels55_test": {
        "shape": [
          1076
        ],
        "dtype": "int8",
        "positive": 184,
        "negative": 892,
        "unique": [
          0,
          1
        ]
      },
      "event_labels60_test": {
        "shape": [
          1076
        ],
        "dtype": "int8",
        "positive": 184,
        "negative": 892,
        "unique": [
          0,
          1
        ]
      }
    },
    "dates": {
      "shape": [
        1076
      ],
      "dtype": "int32",
      "min": 20230101,
      "max": 20231231,
      "duplicate_count": 1063,
      "monotonic_non_decreasing": false
    },
    "stations": {
      "shape": [
        1076
      ],
      "dtype": "object",
      "sample_unique_count": 8,
      "sample_unique": [
        "ALR",
        "CLP",
        "GTO",
        "KPY",
        "LUT",
        "LWA",
        "SBG",
        "SCN"
      ]
    }
  }
}
```

## Limitations

```json
[
  "train: channel2 log relationship not verified; CHANNEL_PROVENANCE=UNKNOWN",
  "val: channel2 log relationship not verified; CHANNEL_PROVENANCE=UNKNOWN",
  "test: channel2 log relationship not verified; CHANNEL_PROVENANCE=UNKNOWN"
]
```

## Gate decision

STEP 1 DATA INTEGRITY: **FAIL**

Do not proceed to STEP 2 unless human approves continuation.
