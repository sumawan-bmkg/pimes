# PHASE3A V9.5 INPUT AUDIT

```json
[
  {
    "file": "D:\\multi\\scalogramv3\\run_blind_test_2026_v8.py",
    "hits": [
      "raw",
      "H",
      "Z",
      "log"
    ],
    "lines": [
      "8:   1. Load V8 from checkpoints/v3_v8_conv_fpr_best_weights.pth",
      "9:   2. Inferensi semua HDF5 Jan-Apr 2026 dengan threshold yang sama",
      "10:   3. Hitung metrik operasional (CM, Recall, FPR, F2, MAE)",
      "14: import os, sys, re, glob, warnings, logging, time, json",
      "15: from pathlib import Path",
      "16: from datetime import datetime, timezone",
      "20: import torch",
      "21: import torch.nn.functional as F",
      "22: import h5py",
      "29: # \u2500\u2500 Paths \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500",
      "30: ROOT      = Path(__file__).resolve().parent",
      "34: SCALOGRAM_DIR = ROOT / \"2026\" / \"scalogram\""
    ]
  },
  {
    "file": "D:\\multi\\scalogramv3\\Bayesian\\V9_5_Bayesian_Model.py",
    "hits": [
      "v95",
      "v9_5",
      "raw",
      "H",
      "Z",
      "log"
    ],
    "lines": [
      "1: #!/usr/bin/env python3",
      "3: V9_5_Bayesian_Model.py \u2014 V9.5 REVISION: CONDITIONAL STATION-MODULATED PHYSICS (CSMP)",
      "11: from pathlib import Path",
      "12: import torch",
      "13: import torch.nn as nn",
      "14: import torch.nn.functional as F",
      "16: _THIS_DIR  = Path(__file__).parent",
      "17: _ROOT_DIR  = _THIS_DIR.parent",
      "18: _V8_DIR    = _ROOT_DIR / \"ScalogramV3_V8_Repository\" / \"model\"",
      "20: sys.path.insert(0, str(_ROOT_DIR))",
      "21: sys.path.insert(0, str(_V8_DIR))",
      "23: from V3_Model_v8 import MultiTaskScalogramV3_v8"
    ]
  },
  {
    "file": "D:\\multi\\scalogramv3\\laws\\run_blind_test_2026_v8.py",
    "hits": [
      "raw",
      "H",
      "Z",
      "log"
    ],
    "lines": [
      "1: #!/usr/bin/env python3",
      "6: import os, sys, logging, time, math, re, warnings",
      "7: from pathlib import Path",
      "11: import torch",
      "12: import h5py",
      "19: # \u2500\u2500 Paths \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500",
      "20: ROOT = Path(__file__).resolve().parent.parent",
      "21: sys.path.insert(0, str(ROOT))",
      "22: sys.path.insert(0, str(Path(__file__).resolve().parent))",
      "28:     from app.models.ulf2_inference import extract_features_realtime_batch",
      "29:     from app.utils.cwt_generator import generate_cwt_tensor_batch",
      "33:         CHECKPOINTS_DIR, PRIORS_DIR, DETECTION_THRESHOLD,"
    ]
  },
  {
    "file": "D:\\multi\\scalogramv3\\RFC_V1_2026_PRE_REPLICATION\\research_freeze_checkpoint\\source_code\\V9_5_Bayesian_Model.py",
    "hits": [
      "v95",
      "v9_5",
      "raw",
      "H",
      "Z",
      "log"
    ],
    "lines": [
      "1: #!/usr/bin/env python3",
      "3: V9_5_Bayesian_Model.py \u2014 V9.5 REVISION: CONDITIONAL STATION-MODULATED PHYSICS (CSMP)",
      "11: from pathlib import Path",
      "12: import torch",
      "13: import torch.nn as nn",
      "14: import torch.nn.functional as F",
      "16: _THIS_DIR  = Path(__file__).parent",
      "17: _ROOT_DIR  = _THIS_DIR.parent",
      "18: _V8_DIR    = _ROOT_DIR / \"ScalogramV3_V8_Repository\" / \"model\"",
      "20: sys.path.insert(0, str(_ROOT_DIR))",
      "21: sys.path.insert(0, str(_V8_DIR))",
      "23: from V3_Model_v8 import MultiTaskScalogramV3_v8"
    ]
  },
  {
    "file": "D:\\multi\\scalogramv3\\research_freeze_checkpoint\\source_code\\V9_5_Bayesian_Model.py",
    "hits": [
      "v95",
      "v9_5",
      "raw",
      "H",
      "Z",
      "log"
    ],
    "lines": [
      "1: #!/usr/bin/env python3",
      "3: V9_5_Bayesian_Model.py \u2014 V9.5 REVISION: CONDITIONAL STATION-MODULATED PHYSICS (CSMP)",
      "11: from pathlib import Path",
      "12: import torch",
      "13: import torch.nn as nn",
      "14: import torch.nn.functional as F",
      "16: _THIS_DIR  = Path(__file__).parent",
      "17: _ROOT_DIR  = _THIS_DIR.parent",
      "18: _V8_DIR    = _ROOT_DIR / \"ScalogramV3_V8_Repository\" / \"model\"",
      "20: sys.path.insert(0, str(_ROOT_DIR))",
      "21: sys.path.insert(0, str(_V8_DIR))",
      "23: from V3_Model_v8 import MultiTaskScalogramV3_v8"
    ]
  },
  {
    "file": "D:\\multi\\scalogramv3\\laws\\Bayesian\\V9_5_Bayesian_Model.py",
    "hits": [
      "v95",
      "v9_5",
      "raw",
      "H",
      "Z",
      "log"
    ],
    "lines": [
      "1: #!/usr/bin/env python3",
      "3: V9_5_Bayesian_Model.py \u2014 V9.5 REVISION: CONDITIONAL STATION-MODULATED PHYSICS (CSMP)",
      "11: from pathlib import Path",
      "12: import torch",
      "13: import torch.nn as nn",
      "14: import torch.nn.functional as F",
      "16: _THIS_DIR  = Path(__file__).parent",
      "17: _ROOT_DIR  = _THIS_DIR.parent",
      "18: _V8_DIR    = _ROOT_DIR / \"ScalogramV3_V8_Repository\" / \"model\"",
      "20: sys.path.insert(0, str(_ROOT_DIR))",
      "21: sys.path.insert(0, str(_V8_DIR))",
      "23: from V3_Model_v8 import MultiTaskScalogramV3_v8"
    ]
  },
  {
    "file": "D:\\multi\\scalogramv3\\laws\\app\\models\\v95_model.py",
    "hits": [
      "v95",
      "v9_5",
      "H",
      "Z",
      "log"
    ],
    "lines": [
      "1: #!/usr/bin/env python3",
      "3: v95_model.py \u2014 V9.5 PIMES (Physics-Informed Magnitude Estimation System) inference wrapper.",
      "5: Architecture: MultiTaskScalogramV9_5_Bayesian",
      "6:   - V8 backbone (EfficientNet-B1 + BiGRU + GNN + cosmic gating) \u2014 frozen",
      "7:   - BayesianAzimuthHeadV95 with:",
      "9:       * ConditionalTemporalAttention (station-aware physics features)",
      "12:       * Gated fusion \u2192 [sin, cos] azimuth",
      "15:   1. Gatekeeper: Detection + Azimuth + Storm filter",
      "16:   2. Azimuth estimator (station-aware with Bayesian priors)",
      "22: import logging",
      "23: from pathlib import Path",
      "26: import torch"
    ]
  },
  {
    "file": "D:\\multi\\scalogramv3\\DISERTASI_ARCHIVE_MASTER\\V9.5_Champion_Conditional_Physics\\scripts\\V9_5_Bayesian_Model.py",
    "hits": [
      "v95",
      "v9_5",
      "raw",
      "H",
      "Z",
      "log"
    ],
    "lines": [
      "1: #!/usr/bin/env python3",
      "3: V9_5_Bayesian_Model.py \u2014 V9.5 REVISION: CONDITIONAL STATION-MODULATED PHYSICS (CSMP)",
      "11: from pathlib import Path",
      "12: import torch",
      "13: import torch.nn as nn",
      "14: import torch.nn.functional as F",
      "16: _THIS_DIR  = Path(__file__).parent",
      "17: _ROOT_DIR  = _THIS_DIR.parent",
      "18: _V8_DIR    = _ROOT_DIR / \"ScalogramV3_V8_Repository\" / \"model\"",
      "20: sys.path.insert(0, str(_ROOT_DIR))",
      "21: sys.path.insert(0, str(_V8_DIR))",
      "23: from V3_Model_v8 import MultiTaskScalogramV3_v8"
    ]
  },
  {
    "file": "D:\\multi\\scalogramv3\\1scalogram_check\\V9.5_Champion_Conditional_Physics\\scripts\\V9_5_Bayesian_Model.py",
    "hits": [
      "v95",
      "v9_5",
      "raw",
      "H",
      "Z",
      "log"
    ],
    "lines": [
      "1: #!/usr/bin/env python3",
      "3: V9_5_Bayesian_Model.py \u2014 V9.5 REVISION: CONDITIONAL STATION-MODULATED PHYSICS (CSMP)",
      "11: from pathlib import Path",
      "12: import torch",
      "13: import torch.nn as nn",
      "14: import torch.nn.functional as F",
      "16: _THIS_DIR  = Path(__file__).parent",
      "17: _ROOT_DIR  = _THIS_DIR.parent",
      "18: _V8_DIR    = _ROOT_DIR / \"ScalogramV3_V8_Repository\" / \"model\"",
      "20: sys.path.insert(0, str(_ROOT_DIR))",
      "21: sys.path.insert(0, str(_V8_DIR))",
      "23: from V3_Model_v8 import MultiTaskScalogramV3_v8"
    ]
  },
  {
    "file": "D:\\multi\\scalogramv3\\1dep_ready\\laws\\run_blind_test_2026_v8.py",
    "hits": [
      "raw",
      "H",
      "Z",
      "log"
    ],
    "lines": [
      "1: #!/usr/bin/env python3",
      "6: import os, sys, logging, time, math, re, warnings",
      "7: from pathlib import Path",
      "11: import torch",
      "12: import h5py",
      "19: # \u2500\u2500 Paths \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500",
      "20: ROOT = Path(__file__).resolve().parent.parent",
      "21: sys.path.insert(0, str(ROOT))",
      "22: sys.path.insert(0, str(Path(__file__).resolve().parent))",
      "28:     from app.models.ulf2_inference import extract_features_realtime_batch",
      "29:     from app.utils.cwt_generator import generate_cwt_tensor_batch",
      "33:         CHECKPOINTS_DIR, PRIORS_DIR, DETECTION_THRESHOLD,"
    ]
  },
  {
    "file": "D:\\multi\\scalogramv3\\1dep_ready\\laws\\Bayesian\\V9_5_Bayesian_Model.py",
    "hits": [
      "v95",
      "v9_5",
      "raw",
      "H",
      "Z",
      "log"
    ],
    "lines": [
      "1: #!/usr/bin/env python3",
      "3: V9_5_Bayesian_Model.py \u2014 V9.5 REVISION: CONDITIONAL STATION-MODULATED PHYSICS (CSMP)",
      "11: from pathlib import Path",
      "12: import torch",
      "13: import torch.nn as nn",
      "14: import torch.nn.functional as F",
      "16: _THIS_DIR  = Path(__file__).parent",
      "17: _ROOT_DIR  = _THIS_DIR.parent",
      "18: _V8_DIR    = _ROOT_DIR / \"ScalogramV3_V8_Repository\" / \"model\"",
      "20: sys.path.insert(0, str(_ROOT_DIR))",
      "21: sys.path.insert(0, str(_V8_DIR))",
      "23: from V3_Model_v8 import MultiTaskScalogramV3_v8"
    ]
  },
  {
    "file": "D:\\multi\\scalogramv3\\1dep_ready\\laws\\app\\models\\v95_model.py",
    "hits": [
      "v95",
      "v9_5",
      "H",
      "Z",
      "log"
    ],
    "lines": [
      "1: #!/usr/bin/env python3",
      "3: v95_model.py \u2014 V9.5 PIMES (Physics-Informed Magnitude Estimation System) inference wrapper.",
      "5: Architecture: MultiTaskScalogramV9_5_Bayesian",
      "6:   - V8 backbone (EfficientNet-B1 + BiGRU + GNN + cosmic gating) \u2014 frozen",
      "7:   - BayesianAzimuthHeadV95 with:",
      "9:       * ConditionalTemporalAttention (station-aware physics features)",
      "12:       * Gated fusion \u2192 [sin, cos] azimuth",
      "15:   1. Gatekeeper: Detection + Azimuth + Storm filter",
      "16:   2. Azimuth estimator (station-aware with Bayesian priors)",
      "22: import logging",
      "23: from pathlib import Path",
      "26: import torch"
    ]
  },
  {
    "file": "D:\\opt\\pimes\\laws\\run_blind_test_2026_v8.py",
    "hits": [
      "raw",
      "H",
      "Z",
      "log"
    ],
    "lines": [
      "1: #!/usr/bin/env python3",
      "6: import os, sys, logging, time, math, re, warnings",
      "7: from pathlib import Path",
      "11: import torch",
      "12: import h5py",
      "19: # \u2500\u2500 Paths \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500",
      "20: ROOT = Path(__file__).resolve().parent.parent",
      "21: sys.path.insert(0, str(ROOT))",
      "22: sys.path.insert(0, str(Path(__file__).resolve().parent))",
      "28:     from app.models.ulf2_inference import extract_features_realtime_batch",
      "29:     from app.utils.cwt_generator import generate_cwt_tensor_batch",
      "33:         CHECKPOINTS_DIR, PRIORS_DIR, DETECTION_THRESHOLD,"
    ]
  },
  {
    "file": "D:\\opt\\pimes\\laws\\Bayesian\\V9_5_Bayesian_Model.py",
    "hits": [
      "v95",
      "v9_5",
      "raw",
      "H",
      "Z",
      "log"
    ],
    "lines": [
      "1: #!/usr/bin/env python3",
      "3: V9_5_Bayesian_Model.py \u2014 V9.5 REVISION: CONDITIONAL STATION-MODULATED PHYSICS (CSMP)",
      "11: from pathlib import Path",
      "12: import torch",
      "13: import torch.nn as nn",
      "14: import torch.nn.functional as F",
      "16: _THIS_DIR  = Path(__file__).parent",
      "17: _ROOT_DIR  = _THIS_DIR.parent",
      "18: _V8_DIR    = _ROOT_DIR / \"ScalogramV3_V8_Repository\" / \"model\"",
      "20: sys.path.insert(0, str(_ROOT_DIR))",
      "21: sys.path.insert(0, str(_V8_DIR))",
      "23: from V3_Model_v8 import MultiTaskScalogramV3_v8"
    ]
  },
  {
    "file": "D:\\opt\\pimes\\laws\\runtime\\load_model.py",
    "hits": [
      "v95",
      "H"
    ],
    "lines": [
      "1: from pathlib import Path",
      "4: ROOT = Path(\"/opt/pimes\")",
      "6: sys.path.insert(0, str(ROOT / \"laws\"))",
      "8: from app.models.v95_model import V95PimesInference",
      "12:     checkpoint_path,",
      "15:     model = V95PimesInference(",
      "16:         checkpoint_path=checkpoint_path,"
    ]
  },
  {
    "file": "D:\\opt\\pimes\\laws\\runtime_source\\runtime\\load_model.py",
    "hits": [
      "v95",
      "H"
    ],
    "lines": [
      "1: from pathlib import Path",
      "4: ROOT = Path(\"/opt/pimes\")",
      "6: sys.path.insert(0, str(ROOT / \"laws\"))",
      "8: from app.models.v95_model import V95PimesInference",
      "12:     checkpoint_path,",
      "15:     model = V95PimesInference(",
      "16:         checkpoint_path=checkpoint_path,"
    ]
  },
  {
    "file": "D:\\opt\\pimes\\laws\\app\\models\\v8_model.py",
    "hits": [
      "H",
      "Z",
      "log"
    ],
    "lines": [
      "1: #!/usr/bin/env python3",
      "5: Architecture: MultiTaskScalogramV3_v8",
      "10:   - Task heads: detection, magnitude (5 bins), azimuth (sincos), SupCon projection",
      "12: Magnitude head outputs 5 logits \u2192 bin centers [0,1,2,3,4] \u2192 discretized M.",
      "16: import logging",
      "17: from pathlib import Path",
      "20: import torch",
      "21: import torch.nn.functional as F",
      "23: logger = logging.getLogger(__name__)",
      "26: _V8_MODEL_PATH = Path(__file__).resolve().parents[2] / 'ScalogramV3_V8_Repository' / 'model' / 'V3_Model_v8.py'",
      "31:     spec = importlib.util.spec_from_file_location('V3_Model_v8', str(_V8_MODEL_PATH))",
      "34:     return mod.MultiTaskScalogramV3_v8"
    ]
  },
  {
    "file": "D:\\opt\\pimes\\laws\\app\\models\\v95_model.py",
    "hits": [
      "v95",
      "v9_5",
      "H",
      "Z",
      "log"
    ],
    "lines": [
      "1: #!/usr/bin/env python3",
      "3: v95_model.py \u2014 V9.5 PIMES (Physics-Informed Magnitude Estimation System) inference wrapper.",
      "5: Architecture: MultiTaskScalogramV9_5_Bayesian",
      "6:   - V8 backbone (EfficientNet-B1 + BiGRU + GNN + cosmic gating) \u2014 frozen",
      "7:   - BayesianAzimuthHeadV95 with:",
      "9:       * ConditionalTemporalAttention (station-aware physics features)",
      "12:       * Gated fusion \u2192 [sin, cos] azimuth",
      "15:   1. Gatekeeper: Detection + Azimuth + Storm filter",
      "16:   2. Azimuth estimator (station-aware with Bayesian priors)",
      "22: import logging",
      "23: from pathlib import Path",
      "26: import torch"
    ]
  },
  {
    "file": "D:\\opt\\pimes\\audit_eews\\Bayesian\\V9_5_Bayesian_Model.py",
    "hits": [
      "v95",
      "v9_5",
      "raw",
      "H",
      "Z",
      "log"
    ],
    "lines": [
      "1: #!/usr/bin/env python3",
      "3: V9_5_Bayesian_Model.py \u2014 V9.5 REVISION: CONDITIONAL STATION-MODULATED PHYSICS (CSMP)",
      "11: from pathlib import Path",
      "12: import torch",
      "13: import torch.nn as nn",
      "14: import torch.nn.functional as F",
      "16: _THIS_DIR  = Path(__file__).parent",
      "17: _ROOT_DIR  = _THIS_DIR.parent",
      "18: _V8_DIR    = _ROOT_DIR / \"ScalogramV3_V8_Repository\" / \"model\"",
      "20: sys.path.insert(0, str(_ROOT_DIR))",
      "21: sys.path.insert(0, str(_V8_DIR))",
      "23: from V3_Model_v8 import MultiTaskScalogramV3_v8"
    ]
  },
  {
    "file": "D:\\opt\\pimes\\audit_eews\\eews_operational\\Bayesian\\V9_5_Bayesian_Model.py",
    "hits": [
      "v95",
      "v9_5",
      "raw",
      "H",
      "Z",
      "log"
    ],
    "lines": [
      "1: #!/usr/bin/env python3",
      "3: V9_5_Bayesian_Model.py \u2014 V9.5 REVISION: CONDITIONAL STATION-MODULATED PHYSICS (CSMP)",
      "11: from pathlib import Path",
      "12: import torch",
      "13: import torch.nn as nn",
      "14: import torch.nn.functional as F",
      "16: _THIS_DIR  = Path(__file__).parent",
      "17: _ROOT_DIR  = _THIS_DIR.parent",
      "18: _V8_DIR    = _ROOT_DIR / \"ScalogramV3_V8_Repository\" / \"model\"",
      "20: sys.path.insert(0, str(_ROOT_DIR))",
      "21: sys.path.insert(0, str(_V8_DIR))",
      "23: from V3_Model_v8 import MultiTaskScalogramV3_v8"
    ]
  },
  {
    "file": "D:\\opt\\pimes\\audit_eews\\eews_operational\\app\\models\\v8_model.py",
    "hits": [
      "H",
      "Z",
      "log"
    ],
    "lines": [
      "1: #!/usr/bin/env python3",
      "5: Architecture: MultiTaskScalogramV3_v8",
      "10:   - Task heads: detection, magnitude (5 bins), azimuth (sincos), SupCon projection",
      "12: Magnitude head outputs 5 logits \u2192 bin centers [0,1,2,3,4] \u2192 discretized M.",
      "16: import logging",
      "17: from pathlib import Path",
      "20: import torch",
      "21: import torch.nn.functional as F",
      "23: logger = logging.getLogger(__name__)",
      "26: _V8_MODEL_PATH = Path(__file__).resolve().parent / 'v8_repo' / 'model' / 'V3_Model_v8.py'",
      "31:     spec = importlib.util.spec_from_file_location('V3_Model_v8', str(_V8_MODEL_PATH))",
      "34:     return mod.MultiTaskScalogramV3_v8"
    ]
  },
  {
    "file": "D:\\opt\\pimes\\audit_eews\\eews_operational\\app\\models\\v95_model.py",
    "hits": [
      "v95",
      "v9_5",
      "H",
      "Z",
      "log"
    ],
    "lines": [
      "1: #!/usr/bin/env python3",
      "3: v95_model.py \u2014 V9.5 PIMES (Physics-Informed Magnitude Estimation System) inference wrapper.",
      "5: Architecture: MultiTaskScalogramV9_5_Bayesian",
      "6:   - V8 backbone (EfficientNet-B1 + BiGRU + GNN + cosmic gating) \u2014 frozen",
      "7:   - BayesianAzimuthHeadV95 with:",
      "9:       * ConditionalTemporalAttention (station-aware physics features)",
      "12:       * Gated fusion \u2192 [sin, cos] azimuth",
      "15:   1. Gatekeeper: Detection + Azimuth + Storm filter",
      "16:   2. Azimuth estimator (station-aware with Bayesian priors)",
      "22: import logging",
      "23: from pathlib import Path",
      "26: import torch"
    ]
  },
  {
    "file": "D:\\opt\\pimes\\audit_eews\\eews_operational\\app\\models\\bayesian\\V9_5_Bayesian_Model.py",
    "hits": [
      "v95",
      "v9_5",
      "raw",
      "H",
      "Z",
      "log"
    ],
    "lines": [
      "1: #!/usr/bin/env python3",
      "3: V9_5_Bayesian_Model.py \u2014 V9.5 REVISION: CONDITIONAL STATION-MODULATED PHYSICS (CSMP)",
      "11: from pathlib import Path",
      "12: import torch",
      "13: import torch.nn as nn",
      "14: import torch.nn.functional as F",
      "16: _THIS_DIR  = Path(__file__).parent",
      "17: _ROOT_DIR  = _THIS_DIR.parent",
      "18: _V8_DIR    = _ROOT_DIR / \"ScalogramV3_V8_Repository\" / \"model\"",
      "20: sys.path.insert(0, str(_ROOT_DIR))",
      "21: sys.path.insert(0, str(_V8_DIR))",
      "23: from V3_Model_v8 import MultiTaskScalogramV3_v8"
    ]
  },
  {
    "file": "D:\\opt\\pimes\\1dep_ready\\laws\\run_blind_test_2026_v8.py",
    "hits": [
      "raw",
      "H",
      "Z",
      "log"
    ],
    "lines": [
      "1: #!/usr/bin/env python3",
      "6: import os, sys, logging, time, math, re, warnings",
      "7: from pathlib import Path",
      "11: import torch",
      "12: import h5py",
      "19: # \u2500\u2500 Paths \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500",
      "20: ROOT = Path(__file__).resolve().parent.parent",
      "21: sys.path.insert(0, str(ROOT))",
      "22: sys.path.insert(0, str(Path(__file__).resolve().parent))",
      "28:     from app.models.ulf2_inference import extract_features_realtime_batch",
      "29:     from app.utils.cwt_generator import generate_cwt_tensor_batch",
      "33:         CHECKPOINTS_DIR, PRIORS_DIR, DETECTION_THRESHOLD,"
    ]
  },
  {
    "file": "D:\\opt\\pimes\\1dep_ready\\laws\\Bayesian\\V9_5_Bayesian_Model.py",
    "hits": [
      "v95",
      "v9_5",
      "raw",
      "H",
      "Z",
      "log"
    ],
    "lines": [
      "1: #!/usr/bin/env python3",
      "3: V9_5_Bayesian_Model.py \u2014 V9.5 REVISION: CONDITIONAL STATION-MODULATED PHYSICS (CSMP)",
      "11: from pathlib import Path",
      "12: import torch",
      "13: import torch.nn as nn",
      "14: import torch.nn.functional as F",
      "16: _THIS_DIR  = Path(__file__).parent",
      "17: _ROOT_DIR  = _THIS_DIR.parent",
      "18: _V8_DIR    = _ROOT_DIR / \"ScalogramV3_V8_Repository\" / \"model\"",
      "20: sys.path.insert(0, str(_ROOT_DIR))",
      "21: sys.path.insert(0, str(_V8_DIR))",
      "23: from V3_Model_v8 import MultiTaskScalogramV3_v8"
    ]
  },
  {
    "file": "D:\\opt\\pimes\\1dep_ready\\laws\\app\\models\\v95_model.py",
    "hits": [
      "v95",
      "v9_5",
      "H",
      "Z",
      "log"
    ],
    "lines": [
      "1: #!/usr/bin/env python3",
      "3: v95_model.py \u2014 V9.5 PIMES (Physics-Informed Magnitude Estimation System) inference wrapper.",
      "5: Architecture: MultiTaskScalogramV9_5_Bayesian",
      "6:   - V8 backbone (EfficientNet-B1 + BiGRU + GNN + cosmic gating) \u2014 frozen",
      "7:   - BayesianAzimuthHeadV95 with:",
      "9:       * ConditionalTemporalAttention (station-aware physics features)",
      "12:       * Gated fusion \u2192 [sin, cos] azimuth",
      "15:   1. Gatekeeper: Detection + Azimuth + Storm filter",
      "16:   2. Azimuth estimator (station-aware with Bayesian priors)",
      "22: import logging",
      "23: from pathlib import Path",
      "26: import torch"
    ]
  }
]
```

P4 raw provenance: NOT VERIFIED.
