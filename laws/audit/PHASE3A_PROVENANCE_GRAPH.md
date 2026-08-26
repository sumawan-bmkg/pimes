# PHASE3A PROVENANCE GRAPH

## `D:\multi\scalogramv3\run_blind_test_2026_v8.py`

Hits: `raw, H, Z, log`

```text
8:   1. Load V8 from checkpoints/v3_v8_conv_fpr_best_weights.pth
9:   2. Inferensi semua HDF5 Jan-Apr 2026 dengan threshold yang sama
10:   3. Hitung metrik operasional (CM, Recall, FPR, F2, MAE)
14: import os, sys, re, glob, warnings, logging, time, json
15: from pathlib import Path
16: from datetime import datetime, timezone
20: import torch
21: import torch.nn.functional as F
22: import h5py
29: # ── Paths ──────────────────────────────────────────────────────────────────
30: ROOT      = Path(__file__).resolve().parent
34: SCALOGRAM_DIR = ROOT / "2026" / "scalogram"
```

## `D:\multi\scalogramv3\ulf2_feature_extractor.py`

Hits: `raw, H, Z, log`

```text
1: #!/usr/bin/env python3
4: ULF2A PHYSICS-FIRST FEATURE EXTRACTION
6: Extract 53 ULF features from 1 Hz magnetometer windows.
9:   1. Energy (12)       — H/D/Z rms, energy, power, peak freq
13:   5. Polarization (6)  — H/D cross-spectrum, ellipticity, planarity
15:   7. Coherence (8)     — pairwise R, PLV, growth rates
18:   - ulf1_windows.h5       (H_raw, D_raw, Z_raw, H_det, D_det, Z_det)
25: Hard constraints:
34: from pathlib import Path
37: import h5py
43: BASE = Path('D:/multi/scalogramv3')
49: FS = 1.0  # 1 Hz sampling rate
```

## `D:\multi\scalogramv3\ulf2_feature_extractor_historical.py`

Hits: `ulf2_feature_extractor, raw, H, Z, log`

```text
1: #!/usr/bin/env python3
4: ULF2A FEATURE EXTRACTION (HISTORICAL)
6: Same 53-feature physics-first extraction as ulf2_feature_extractor.py,
7: but reads from the HISTORICAL ULF1 cache.
10:   - ulf1_windows_historical.h5
11:   - ulf1_window_meta_historical.csv
14:   - ulf2_features_window_historical.csv
15:   - ulf2_feature_metadata_historical.json
21: from pathlib import Path
24: import h5py
30: BASE = Path('D:/multi/scalogramv3')
32: OUT = BASE / 'debug' / 'mag_v2b_swa' / 'ulf2_historical'
```

## `D:\multi\scalogramv3\Bayesian\V9_5_Bayesian_Model.py`

Hits: `v95, v9_5, raw, H, Z, log`

```text
1: #!/usr/bin/env python3
3: V9_5_Bayesian_Model.py — V9.5 REVISION: CONDITIONAL STATION-MODULATED PHYSICS (CSMP)
11: from pathlib import Path
12: import torch
13: import torch.nn as nn
14: import torch.nn.functional as F
16: _THIS_DIR  = Path(__file__).parent
17: _ROOT_DIR  = _THIS_DIR.parent
18: _V8_DIR    = _ROOT_DIR / "ScalogramV3_V8_Repository" / "model"
20: sys.path.insert(0, str(_ROOT_DIR))
21: sys.path.insert(0, str(_V8_DIR))
23: from V3_Model_v8 import MultiTaskScalogramV3_v8
```

## `D:\multi\scalogramv3\intial\geomagnetic_fetcher.py`

Hits: `raw, H, Z, log`

```text
2: Geomagnetic Data Fetcher - Enhanced with Dual Format Support
3: Mengambil data dari server geomagnetik via SSH dengan dukungan untuk:
5: 2. Format .gz (compressed binary) - 0.40MB per file (3.6x smaller)
7: Automatically detects and uses the best available format for maximum data availability.
15: import logging
16: import math
17: import gzip
18: from pathlib import Path
19: logger = logging.getLogger(__name__)
22: sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
23: from read_mdata import read_604rcsv_new_python
25: # SSH Configuration
```

## `D:\multi\scalogramv3\intial\geomagnetic_fetcher_dual_format.py`

Hits: `raw, H, Z, log`

```text
2: Geomagnetic Data Fetcher - Dual Format Support
3: Mengambil data dari server geomagnetik via SSH dengan dukungan untuk:
5: 2. Format .gz (compressed binary)
7: Automatically detects and uses the best available format.
15: import logging
16: import math
17: import gzip
19: logger = logging.getLogger(__name__)
21: # SSH Configuration
22: SSH_CONFIG = {
23:     'host': '202.90.198.224',
29: class GeomagneticDataFetcherDual:
```

## `D:\multi\scalogramv3\intial\read_mdata.py`

Hits: `raw, H, Z`

```text
1: ﻿#!/usr/bin/env python3
5: Python implementation of MATLAB `read_604rcsv_new.m` binary reader for FRG604RC 1-sec data.
7: Now computes X and Y components from H & D:
9:     X = H * cos(D_rad)
10:     Y = H * sin(D_rad)
13:     python read_mdata.py --year 2023 --month 1 --day 1 --stn ALR --path mdata
21: def read_604rcsv_new_python(year, month, day, stn, path):
22:     # follow MATLAB behavior for two-digit year
27:     # Try both compressed and uncompressed files
28:     filename = os.path.join(path, stn, f"S{yy:02d}{month:02d}{day:02d}.{stn}")
29:     filename_gz = filename + '.gz'
31:     # Check which file exists
```

## `D:\multi\scalogramv3\intial\signal_processing.py`

Hits: `raw, H, Z, log`

```text
3: Bandpass filter PC3 dan analisis rasio Z/H untuk data geomagnetik.
9: import logging
11: logger = logging.getLogger(__name__)
15:     """Process geomagnetic signals with PC3 bandpass filter."""
19:         Initialize processor.
22:             sampling_rate: Sampling rate in Hz (default: 1.0 for 1-second data)
26:         # PC3 pulsation frequency range: 22-100 mHz (0.022-0.1 Hz)
28:         self.pc3_low = 0.022  # Hz
29:         self.pc3_high = 0.1   # Hz
31:     def handle_gaps(self, data):
33:         New Hybrid Gap Strategy for Dissertation Audit:
35:         - Gap > 5s: Zero-Padding + Binary Mask.
```

## `D:\multi\scalogramv3\laws\run_blind_test_2026_v8.py`

Hits: `raw, H, Z, log`

```text
1: #!/usr/bin/env python3
6: import os, sys, logging, time, math, re, warnings
7: from pathlib import Path
11: import torch
12: import h5py
19: # ── Paths ────────────────────────────────────────────────────────────────
20: ROOT = Path(__file__).resolve().parent.parent
21: sys.path.insert(0, str(ROOT))
22: sys.path.insert(0, str(Path(__file__).resolve().parent))
28:     from app.models.ulf2_inference import extract_features_realtime_batch
29:     from app.utils.cwt_generator import generate_cwt_tensor_batch
33:         CHECKPOINTS_DIR, PRIORS_DIR, DETECTION_THRESHOLD,
```

## `D:\multi\scalogramv3\laws\ulf2_feature_extractor.py`

Hits: `raw, H, Z, log`

```text
1: #!/usr/bin/env python3
4: ULF2A PHYSICS-FIRST FEATURE EXTRACTION
6: Extract 53 ULF features from 1 Hz magnetometer windows.
9:   1. Energy (12)       — H/D/Z rms, energy, power, peak freq
13:   5. Polarization (6)  — H/D cross-spectrum, ellipticity, planarity
15:   7. Coherence (8)     — pairwise R, PLV, growth rates
18:   - ulf1_windows.h5       (H_raw, D_raw, Z_raw, H_det, D_det, Z_det)
25: Hard constraints:
34: from pathlib import Path
37: import h5py
42: BASE = Path('D:/multi/scalogramv3')
48: FS = 1.0  # 1 Hz sampling rate
```

## `D:\multi\scalogramv3\RFC_V1_2026_PRE_REPLICATION\research_freeze_checkpoint\source_code\V9_5_Bayesian_Model.py`

Hits: `v95, v9_5, raw, H, Z, log`

```text
1: #!/usr/bin/env python3
3: V9_5_Bayesian_Model.py — V9.5 REVISION: CONDITIONAL STATION-MODULATED PHYSICS (CSMP)
11: from pathlib import Path
12: import torch
13: import torch.nn as nn
14: import torch.nn.functional as F
16: _THIS_DIR  = Path(__file__).parent
17: _ROOT_DIR  = _THIS_DIR.parent
18: _V8_DIR    = _ROOT_DIR / "ScalogramV3_V8_Repository" / "model"
20: sys.path.insert(0, str(_ROOT_DIR))
21: sys.path.insert(0, str(_V8_DIR))
23: from V3_Model_v8 import MultiTaskScalogramV3_v8
```

## `D:\multi\scalogramv3\research_freeze_checkpoint\source_code\V9_5_Bayesian_Model.py`

Hits: `v95, v9_5, raw, H, Z, log`

```text
1: #!/usr/bin/env python3
3: V9_5_Bayesian_Model.py — V9.5 REVISION: CONDITIONAL STATION-MODULATED PHYSICS (CSMP)
11: from pathlib import Path
12: import torch
13: import torch.nn as nn
14: import torch.nn.functional as F
16: _THIS_DIR  = Path(__file__).parent
17: _ROOT_DIR  = _THIS_DIR.parent
18: _V8_DIR    = _ROOT_DIR / "ScalogramV3_V8_Repository" / "model"
20: sys.path.insert(0, str(_ROOT_DIR))
21: sys.path.insert(0, str(_V8_DIR))
23: from V3_Model_v8 import MultiTaskScalogramV3_v8
```

## `D:\multi\scalogramv3\preprocessing_bundle\core\signal_processing.py`

Hits: `raw, H, Z, log`

```text
3: Bandpass filter PC3 dan analisis rasio Z/H untuk data geomagnetik.
9: import logging
11: logger = logging.getLogger(__name__)
15:     """Process geomagnetic signals with PC3 bandpass filter."""
19:         Initialize processor.
22:             sampling_rate: Sampling rate in Hz (default: 1.0 for 1-second data)
26:         # PC3 pulsation frequency range: 22-100 mHz (0.022-0.1 Hz)
28:         self.pc3_low = 0.022  # Hz
29:         self.pc3_high = 0.1   # Hz
31:     def handle_gaps(self, data):
33:         New Hybrid Gap Strategy for Dissertation Audit:
35:         - Gap > 5s: Zero-Padding + Binary Mask.
```

## `D:\multi\scalogramv3\preprocessing_bundle\data_fetching\geomagnetic_fetcher.py`

Hits: `raw, H, Z, log`

```text
2: Geomagnetic Data Fetcher - Enhanced with Dual Format Support
3: Mengambil data dari server geomagnetik via SSH dengan dukungan untuk:
5: 2. Format .gz (compressed binary) - 0.40MB per file (3.6x smaller)
7: Automatically detects and uses the best available format for maximum data availability.
15: import logging
16: import math
17: import gzip
18: from pathlib import Path
19: logger = logging.getLogger(__name__)
22: sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
23: from read_mdata import read_604rcsv_new_python
25: # SSH Configuration
```

## `D:\multi\scalogramv3\preprocessing_bundle\data_fetching\read_mdata.py`

Hits: `raw, H, Z`

```text
1: ﻿#!/usr/bin/env python3
5: Python implementation of MATLAB `read_604rcsv_new.m` binary reader for FRG604RC 1-sec data.
7: Now computes X and Y components from H & D:
9:     X = H * cos(D_rad)
10:     Y = H * sin(D_rad)
13:     python read_mdata.py --year 2023 --month 1 --day 1 --stn ALR --path mdata
21: def read_604rcsv_new_python(year, month, day, stn, path):
22:     # follow MATLAB behavior for two-digit year
27:     # Try both compressed and uncompressed files
28:     filename = os.path.join(path, stn, f"S{yy:02d}{month:02d}{day:02d}.{stn}")
29:     filename_gz = filename + '.gz'
31:     # Check which file exists
```

## `D:\multi\scalogramv3\preprocessing_bundle\data_loading\v3_dataloader.py`

Hits: `H, Z, log`

```text
1: import torch
2: import math
3: from torch.utils.data import Dataset, DataLoader
4: import h5py
6: from pathlib import Path
10:     ScalogramV3 Dataset: Tensors + [Kp, Dst] Cosmic Features.
11:     Dioptimalkan: Membuka HDF5 sekali di __init__ untuk mencegah I/O Bottleneck.
13:     def __init__(self, h5_file_path, group_name='train', transform=None, use_polarization=True, use_mad_norm=True, quantile=0.995):
14:         self.h5_file_path = str(h5_file_path)
17:         self.use_polarization = use_polarization
23:             with h5py.File(self.h5_file_path, 'r') as hf:
24:                 if self.group_name not in hf:
```

## `D:\multi\scalogramv3\preprocessing_bundle\tensor_generation\v2_tensor_generator.py`

Hits: `raw, H, Z, log`

```text
4: Original: d:\multi\scalogramv2\V2_Generate_Raw_Tensors.py
5: Purpose: Generate CWT scalograms from filtered geomagnetic signals
8: - CWT with cmor1.5-1.0 wavelet
9: - 128 frequency bins (0.0005 - 0.1 Hz)
11: - Z-score normalization per channel
21:     Generates CWT scalogram tensors from processed geomagnetic signals.
23:     This class implements the core tensor generation pipeline:
27:     4. Optional Z-score normalization
32:         Initialize the tensor generator.
37:             Sampling frequency in Hz (default: 1.0 Hz)
41:             Custom CWT scales. If None, generates 128 logarithmic scales
42:             from 0.0005 Hz to 0.1 Hz (Pc5 to Pc3 bands)
```

## `D:\multi\scalogramv3\laws\Bayesian\V9_5_Bayesian_Model.py`

Hits: `v95, v9_5, raw, H, Z, log`

```text
1: #!/usr/bin/env python3
3: V9_5_Bayesian_Model.py — V9.5 REVISION: CONDITIONAL STATION-MODULATED PHYSICS (CSMP)
11: from pathlib import Path
12: import torch
13: import torch.nn as nn
14: import torch.nn.functional as F
16: _THIS_DIR  = Path(__file__).parent
17: _ROOT_DIR  = _THIS_DIR.parent
18: _V8_DIR    = _ROOT_DIR / "ScalogramV3_V8_Repository" / "model"
20: sys.path.insert(0, str(_ROOT_DIR))
21: sys.path.insert(0, str(_V8_DIR))
23: from V3_Model_v8 import MultiTaskScalogramV3_v8
```

## `D:\multi\scalogramv3\laws\validation_suite\inspect_geomagnetic_fetcher.py`

Hits: `H`

```text
4: sys.path.insert(0, "/opt/pimes/laws/preprocessing_bundle")
5: sys.path.insert(0, "/opt/pimes/laws/preprocessing_bundle/intial")
7: from geomagnetic_fetcher import GeomagneticDataFetcher
10: print("GeomagneticDataFetcher")
13: print(inspect.getsource(GeomagneticDataFetcher))
```

## `D:\multi\scalogramv3\laws\releases\LAWS_PREPROCESSING_V1\core\signal_processing.py`

Hits: `raw, H, Z, log`

```text
3: Bandpass filter PC3 dan analisis rasio Z/H untuk data geomagnetik.
9: import logging
11: logger = logging.getLogger(__name__)
15:     """Process geomagnetic signals with PC3 bandpass filter."""
19:         Initialize processor.
22:             sampling_rate: Sampling rate in Hz (default: 1.0 for 1-second data)
26:         # PC3 pulsation frequency range: 22-100 mHz (0.022-0.1 Hz)
28:         self.pc3_low = 0.022  # Hz
29:         self.pc3_high = 0.1   # Hz
31:     def handle_gaps(self, data):
33:         New Hybrid Gap Strategy for Dissertation Audit:
35:         - Gap > 5s: Zero-Padding + Binary Mask.
```

## `D:\multi\scalogramv3\laws\releases\LAWS_PREPROCESSING_V1\data_fetching\geomagnetic_fetcher.py`

Hits: `raw, H, Z, log`

```text
2: Geomagnetic Data Fetcher - Enhanced with Dual Format Support
3: Mengambil data dari server geomagnetik via SSH dengan dukungan untuk:
5: 2. Format .gz (compressed binary) - 0.40MB per file (3.6x smaller)
7: Automatically detects and uses the best available format for maximum data availability.
15: import logging
16: import math
17: import gzip
18: from pathlib import Path
19: logger = logging.getLogger(__name__)
22: sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
23: from read_mdata import read_604rcsv_new_python
25: # SSH Configuration
```

## `D:\multi\scalogramv3\laws\releases\LAWS_PREPROCESSING_V1\data_fetching\read_mdata.py`

Hits: `raw, H, Z`

```text
1: ﻿#!/usr/bin/env python3
5: Python implementation of MATLAB `read_604rcsv_new.m` binary reader for FRG604RC 1-sec data.
7: Now computes X and Y components from H & D:
9:     X = H * cos(D_rad)
10:     Y = H * sin(D_rad)
13:     python read_mdata.py --year 2023 --month 1 --day 1 --stn ALR --path mdata
21: def read_604rcsv_new_python(year, month, day, stn, path):
22:     # follow MATLAB behavior for two-digit year
27:     # Try both compressed and uncompressed files
28:     filename = os.path.join(path, stn, f"S{yy:02d}{month:02d}{day:02d}.{stn}")
29:     filename_gz = filename + '.gz'
31:     # Check which file exists
```

## `D:\multi\scalogramv3\laws\releases\LAWS_PREPROCESSING_V1\data_loading\v3_dataloader.py`

Hits: `H, Z, log`

```text
1: import torch
2: import math
3: from torch.utils.data import Dataset, DataLoader
4: import h5py
6: from pathlib import Path
10:     ScalogramV3 Dataset: Tensors + [Kp, Dst] Cosmic Features.
11:     Dioptimalkan: Membuka HDF5 sekali di __init__ untuk mencegah I/O Bottleneck.
13:     def __init__(self, h5_file_path, group_name='train', transform=None, use_polarization=True, use_mad_norm=True, quantile=0.995):
14:         self.h5_file_path = str(h5_file_path)
17:         self.use_polarization = use_polarization
23:             with h5py.File(self.h5_file_path, 'r') as hf:
24:                 if self.group_name not in hf:
```

## `D:\multi\scalogramv3\laws\preprocessing_bundle\core\signal_processing.py`

Hits: `raw, H, Z, log`

```text
3: Bandpass filter PC3 dan analisis rasio Z/H untuk data geomagnetik.
9: import logging
11: logger = logging.getLogger(__name__)
15:     """Process geomagnetic signals with PC3 bandpass filter."""
19:         Initialize processor.
22:             sampling_rate: Sampling rate in Hz (default: 1.0 for 1-second data)
26:         # PC3 pulsation frequency range: 22-100 mHz (0.022-0.1 Hz)
28:         self.pc3_low = 0.022  # Hz
29:         self.pc3_high = 0.1   # Hz
31:     def handle_gaps(self, data):
33:         New Hybrid Gap Strategy for Dissertation Audit:
35:         - Gap > 5s: Zero-Padding + Binary Mask.
```

## `D:\multi\scalogramv3\laws\preprocessing_bundle\data_fetching\geomagnetic_fetcher.py`

Hits: `raw, H, Z, log`

```text
2: Geomagnetic Data Fetcher - Enhanced with Dual Format Support
3: Mengambil data dari server geomagnetik via SSH dengan dukungan untuk:
5: 2. Format .gz (compressed binary) - 0.40MB per file (3.6x smaller)
7: Automatically detects and uses the best available format for maximum data availability.
15: import logging
16: import math
17: import gzip
18: from pathlib import Path
19: logger = logging.getLogger(__name__)
22: sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
23: from read_mdata import read_604rcsv_new_python
25: # SSH Configuration
```

## `D:\multi\scalogramv3\laws\preprocessing_bundle\data_fetching\read_mdata.py`

Hits: `raw, H, Z`

```text
1: ﻿#!/usr/bin/env python3
5: Python implementation of MATLAB `read_604rcsv_new.m` binary reader for FRG604RC 1-sec data.
7: Now computes X and Y components from H & D:
9:     X = H * cos(D_rad)
10:     Y = H * sin(D_rad)
13:     python read_mdata.py --year 2023 --month 1 --day 1 --stn ALR --path mdata
21: def read_604rcsv_new_python(year, month, day, stn, path):
22:     # follow MATLAB behavior for two-digit year
27:     # Try both compressed and uncompressed files
28:     filename = os.path.join(path, stn, f"S{yy:02d}{month:02d}{day:02d}.{stn}")
29:     filename_gz = filename + '.gz'
31:     # Check which file exists
```

## `D:\multi\scalogramv3\laws\preprocessing_bundle\data_loading\v3_dataloader.py`

Hits: `H, Z, log`

```text
1: import torch
2: import math
3: from torch.utils.data import Dataset, DataLoader
4: import h5py
6: from pathlib import Path
10:     ScalogramV3 Dataset: Tensors + [Kp, Dst] Cosmic Features.
11:     Dioptimalkan: Membuka HDF5 sekali di __init__ untuk mencegah I/O Bottleneck.
13:     def __init__(self, h5_file_path, group_name='train', transform=None, use_polarization=True, use_mad_norm=True, quantile=0.995):
14:         self.h5_file_path = str(h5_file_path)
17:         self.use_polarization = use_polarization
23:             with h5py.File(self.h5_file_path, 'r') as hf:
24:                 if self.group_name not in hf:
```

## `D:\multi\scalogramv3\laws\preprocessing_bundle\tensor_generation\v2_tensor_generator.py`

Hits: `raw, H, Z, log`

```text
4: Original: d:\multi\scalogramv2\V2_Generate_Raw_Tensors.py
5: Purpose: Generate CWT scalograms from filtered geomagnetic signals
8: - CWT with cmor1.5-1.0 wavelet
9: - 128 frequency bins (0.0005 - 0.1 Hz)
11: - Z-score normalization per channel
21:     Generates CWT scalogram tensors from processed geomagnetic signals.
23:     This class implements the core tensor generation pipeline:
27:     4. Optional Z-score normalization
32:         Initialize the tensor generator.
37:             Sampling frequency in Hz (default: 1.0 Hz)
41:             Custom CWT scales. If None, generates 128 logarithmic scales
42:             from 0.0005 Hz to 0.1 Hz (Pc5 to Pc3 bands)
```

## `D:\multi\scalogramv3\laws\app\models\v95_model.py`

Hits: `v95, v9_5, H, Z, log`

```text
1: #!/usr/bin/env python3
3: v95_model.py — V9.5 PIMES (Physics-Informed Magnitude Estimation System) inference wrapper.
5: Architecture: MultiTaskScalogramV9_5_Bayesian
6:   - V8 backbone (EfficientNet-B1 + BiGRU + GNN + cosmic gating) — frozen
7:   - BayesianAzimuthHeadV95 with:
9:       * ConditionalTemporalAttention (station-aware physics features)
12:       * Gated fusion → [sin, cos] azimuth
15:   1. Gatekeeper: Detection + Azimuth + Storm filter
16:   2. Azimuth estimator (station-aware with Bayesian priors)
22: import logging
23: from pathlib import Path
26: import torch
```

## `D:\multi\scalogramv3\DISERTASI_ARCHIVE_MASTER\V9.5_Champion_Conditional_Physics\scripts\V9_5_Bayesian_Model.py`

Hits: `v95, v9_5, raw, H, Z, log`

```text
1: #!/usr/bin/env python3
3: V9_5_Bayesian_Model.py — V9.5 REVISION: CONDITIONAL STATION-MODULATED PHYSICS (CSMP)
11: from pathlib import Path
12: import torch
13: import torch.nn as nn
14: import torch.nn.functional as F
16: _THIS_DIR  = Path(__file__).parent
17: _ROOT_DIR  = _THIS_DIR.parent
18: _V8_DIR    = _ROOT_DIR / "ScalogramV3_V8_Repository" / "model"
20: sys.path.insert(0, str(_ROOT_DIR))
21: sys.path.insert(0, str(_V8_DIR))
23: from V3_Model_v8 import MultiTaskScalogramV3_v8
```

## `D:\multi\scalogramv3\DEPLOYMENT_EXTRACTION\deploy\scripts\preprocessing\signal_processing.py`

Hits: `raw, H, Z, log`

```text
3: Bandpass filter PC3 dan analisis rasio Z/H untuk data geomagnetik.
9: import logging
11: logger = logging.getLogger(__name__)
15:     """Process geomagnetic signals with PC3 bandpass filter."""
19:         Initialize processor.
22:             sampling_rate: Sampling rate in Hz (default: 1.0 for 1-second data)
26:         # PC3 pulsation frequency range: 22-100 mHz (0.022-0.1 Hz)
28:         self.pc3_low = 0.022  # Hz
29:         self.pc3_high = 0.1   # Hz
31:     def handle_gaps(self, data):
33:         New Hybrid Gap Strategy for Dissertation Audit:
35:         - Gap > 5s: Zero-Padding + Binary Mask.
```

## `D:\multi\scalogramv3\1scalogram_check\V9.5_Champion_Conditional_Physics\scripts\V9_5_Bayesian_Model.py`

Hits: `v95, v9_5, raw, H, Z, log`

```text
1: #!/usr/bin/env python3
3: V9_5_Bayesian_Model.py — V9.5 REVISION: CONDITIONAL STATION-MODULATED PHYSICS (CSMP)
11: from pathlib import Path
12: import torch
13: import torch.nn as nn
14: import torch.nn.functional as F
16: _THIS_DIR  = Path(__file__).parent
17: _ROOT_DIR  = _THIS_DIR.parent
18: _V8_DIR    = _ROOT_DIR / "ScalogramV3_V8_Repository" / "model"
20: sys.path.insert(0, str(_ROOT_DIR))
21: sys.path.insert(0, str(_V8_DIR))
23: from V3_Model_v8 import MultiTaskScalogramV3_v8
```

## `D:\multi\scalogramv3\1dep_ready\laws\run_blind_test_2026_v8.py`

Hits: `raw, H, Z, log`

```text
1: #!/usr/bin/env python3
6: import os, sys, logging, time, math, re, warnings
7: from pathlib import Path
11: import torch
12: import h5py
19: # ── Paths ────────────────────────────────────────────────────────────────
20: ROOT = Path(__file__).resolve().parent.parent
21: sys.path.insert(0, str(ROOT))
22: sys.path.insert(0, str(Path(__file__).resolve().parent))
28:     from app.models.ulf2_inference import extract_features_realtime_batch
29:     from app.utils.cwt_generator import generate_cwt_tensor_batch
33:         CHECKPOINTS_DIR, PRIORS_DIR, DETECTION_THRESHOLD,
```

## `D:\multi\scalogramv3\1dep_ready\laws\ulf2_feature_extractor.py`

Hits: `raw, H, Z, log`

```text
1: #!/usr/bin/env python3
4: ULF2A PHYSICS-FIRST FEATURE EXTRACTION
6: Extract 53 ULF features from 1 Hz magnetometer windows.
9:   1. Energy (12)       — H/D/Z rms, energy, power, peak freq
13:   5. Polarization (6)  — H/D cross-spectrum, ellipticity, planarity
15:   7. Coherence (8)     — pairwise R, PLV, growth rates
18:   - ulf1_windows.h5       (H_raw, D_raw, Z_raw, H_det, D_det, Z_det)
25: Hard constraints:
34: from pathlib import Path
37: import h5py
42: BASE = Path('D:/multi/scalogramv3')
48: FS = 1.0  # 1 Hz sampling rate
```

## `D:\multi\scalogramv3\1dep_ready\laws\Bayesian\V9_5_Bayesian_Model.py`

Hits: `v95, v9_5, raw, H, Z, log`

```text
1: #!/usr/bin/env python3
3: V9_5_Bayesian_Model.py — V9.5 REVISION: CONDITIONAL STATION-MODULATED PHYSICS (CSMP)
11: from pathlib import Path
12: import torch
13: import torch.nn as nn
14: import torch.nn.functional as F
16: _THIS_DIR  = Path(__file__).parent
17: _ROOT_DIR  = _THIS_DIR.parent
18: _V8_DIR    = _ROOT_DIR / "ScalogramV3_V8_Repository" / "model"
20: sys.path.insert(0, str(_ROOT_DIR))
21: sys.path.insert(0, str(_V8_DIR))
23: from V3_Model_v8 import MultiTaskScalogramV3_v8
```

## `D:\multi\scalogramv3\1dep_ready\laws\preprocessing_bundle\core\signal_processing.py`

Hits: `raw, H, Z, log`

```text
3: Bandpass filter PC3 dan analisis rasio Z/H untuk data geomagnetik.
9: import logging
11: logger = logging.getLogger(__name__)
15:     """Process geomagnetic signals with PC3 bandpass filter."""
19:         Initialize processor.
22:             sampling_rate: Sampling rate in Hz (default: 1.0 for 1-second data)
26:         # PC3 pulsation frequency range: 22-100 mHz (0.022-0.1 Hz)
28:         self.pc3_low = 0.022  # Hz
29:         self.pc3_high = 0.1   # Hz
31:     def handle_gaps(self, data):
33:         New Hybrid Gap Strategy for Dissertation Audit:
35:         - Gap > 5s: Zero-Padding + Binary Mask.
```

## `D:\multi\scalogramv3\1dep_ready\laws\preprocessing_bundle\data_fetching\geomagnetic_fetcher.py`

Hits: `raw, H, Z, log`

```text
2: Geomagnetic Data Fetcher - Enhanced with Dual Format Support
3: Mengambil data dari server geomagnetik via SSH dengan dukungan untuk:
5: 2. Format .gz (compressed binary) - 0.40MB per file (3.6x smaller)
7: Automatically detects and uses the best available format for maximum data availability.
15: import logging
16: import math
17: import gzip
18: from pathlib import Path
19: logger = logging.getLogger(__name__)
22: sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
23: from read_mdata import read_604rcsv_new_python
25: # SSH Configuration
```

## `D:\multi\scalogramv3\1dep_ready\laws\preprocessing_bundle\data_fetching\read_mdata.py`

Hits: `raw, H, Z`

```text
1: ﻿#!/usr/bin/env python3
5: Python implementation of MATLAB `read_604rcsv_new.m` binary reader for FRG604RC 1-sec data.
7: Now computes X and Y components from H & D:
9:     X = H * cos(D_rad)
10:     Y = H * sin(D_rad)
13:     python read_mdata.py --year 2023 --month 1 --day 1 --stn ALR --path mdata
21: def read_604rcsv_new_python(year, month, day, stn, path):
22:     # follow MATLAB behavior for two-digit year
27:     # Try both compressed and uncompressed files
28:     filename = os.path.join(path, stn, f"S{yy:02d}{month:02d}{day:02d}.{stn}")
29:     filename_gz = filename + '.gz'
31:     # Check which file exists
```

## `D:\multi\scalogramv3\1dep_ready\laws\preprocessing_bundle\data_loading\v3_dataloader.py`

Hits: `H, Z, log`

```text
1: import torch
2: import math
3: from torch.utils.data import Dataset, DataLoader
4: import h5py
6: from pathlib import Path
10:     ScalogramV3 Dataset: Tensors + [Kp, Dst] Cosmic Features.
11:     Dioptimalkan: Membuka HDF5 sekali di __init__ untuk mencegah I/O Bottleneck.
13:     def __init__(self, h5_file_path, group_name='train', transform=None, use_polarization=True, use_mad_norm=True, quantile=0.995):
14:         self.h5_file_path = str(h5_file_path)
17:         self.use_polarization = use_polarization
23:             with h5py.File(self.h5_file_path, 'r') as hf:
24:                 if self.group_name not in hf:
```

## `D:\multi\scalogramv3\1dep_ready\laws\preprocessing_bundle\tensor_generation\v2_tensor_generator.py`

Hits: `raw, H, Z, log`

```text
4: Original: d:\multi\scalogramv2\V2_Generate_Raw_Tensors.py
5: Purpose: Generate CWT scalograms from filtered geomagnetic signals
8: - CWT with cmor1.5-1.0 wavelet
9: - 128 frequency bins (0.0005 - 0.1 Hz)
11: - Z-score normalization per channel
21:     Generates CWT scalogram tensors from processed geomagnetic signals.
23:     This class implements the core tensor generation pipeline:
27:     4. Optional Z-score normalization
32:         Initialize the tensor generator.
37:             Sampling frequency in Hz (default: 1.0 Hz)
41:             Custom CWT scales. If None, generates 128 logarithmic scales
42:             from 0.0005 Hz to 0.1 Hz (Pc5 to Pc3 bands)
```

## `D:\multi\scalogramv3\1dep_ready\laws\app\models\v95_model.py`

Hits: `v95, v9_5, H, Z, log`

```text
1: #!/usr/bin/env python3
3: v95_model.py — V9.5 PIMES (Physics-Informed Magnitude Estimation System) inference wrapper.
5: Architecture: MultiTaskScalogramV9_5_Bayesian
6:   - V8 backbone (EfficientNet-B1 + BiGRU + GNN + cosmic gating) — frozen
7:   - BayesianAzimuthHeadV95 with:
9:       * ConditionalTemporalAttention (station-aware physics features)
12:       * Gated fusion → [sin, cos] azimuth
15:   1. Gatekeeper: Detection + Azimuth + Storm filter
16:   2. Azimuth estimator (station-aware with Bayesian priors)
22: import logging
23: from pathlib import Path
26: import torch
```

## `D:\opt\pimes\audit_eews\ulf2_feature_extractor.py`

Hits: `raw, H, Z, log`

```text
1: #!/usr/bin/env python3
4: ULF2A PHYSICS-FIRST FEATURE EXTRACTION
6: Extract 53 ULF features from 1 Hz magnetometer windows.
9:   1. Energy (12)       — H/D/Z rms, energy, power, peak freq
13:   5. Polarization (6)  — H/D cross-spectrum, ellipticity, planarity
15:   7. Coherence (8)     — pairwise R, PLV, growth rates
18:   - ulf1_windows.h5       (H_raw, D_raw, Z_raw, H_det, D_det, Z_det)
25: Hard constraints:
34: from pathlib import Path
37: import h5py
42: BASE = Path('D:/multi/scalogramv3')
48: FS = 1.0  # 1 Hz sampling rate
```

## `D:\opt\pimes\initial\geomagnetic_fetcher.py`

Hits: `raw, H, Z, log`

```text
2: Geomagnetic Data Fetcher - Enhanced with Dual Format Support
3: Mengambil data dari server geomagnetik via SSH dengan dukungan untuk:
5: 2. Format .gz (compressed binary) - 0.40MB per file (3.6x smaller)
7: Automatically detects and uses the best available format for maximum data availability.
15: import logging
16: import math
17: import gzip
19: logger = logging.getLogger(__name__)
22: sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
23: from read_mdata import read_604rcsv_new_python
25: # SSH Configuration
26: SSH_CONFIG = {
```

## `D:\opt\pimes\initial\geomagnetic_fetcher_dual_format.py`

Hits: `raw, H, Z, log`

```text
2: Geomagnetic Data Fetcher - Dual Format Support
3: Mengambil data dari server geomagnetik via SSH dengan dukungan untuk:
5: 2. Format .gz (compressed binary)
7: Automatically detects and uses the best available format.
15: import logging
16: import math
17: import gzip
19: logger = logging.getLogger(__name__)
21: # SSH Configuration
22: SSH_CONFIG = {
23:     'host': '202.90.198.224',
29: class GeomagneticDataFetcherDual:
```

## `D:\opt\pimes\initial\read_mdata.py`

Hits: `raw, H, Z`

```text
1: ﻿#!/usr/bin/env python3
5: Python implementation of MATLAB `read_604rcsv_new.m` binary reader for FRG604RC 1-sec data.
7: Now computes X and Y components from H & D:
9:     X = H * cos(D_rad)
10:     Y = H * sin(D_rad)
13:     python read_mdata.py --year 2023 --month 1 --day 1 --stn ALR --path mdata
21: def read_604rcsv_new_python(year, month, day, stn, path):
22:     # follow MATLAB behavior for two-digit year
27:     # Try both compressed and uncompressed files
28:     filename = os.path.join(path, stn, f"S{yy:02d}{month:02d}{day:02d}.{stn}")
29:     filename_gz = filename + '.gz'
31:     # Check which file exists
```

## `D:\opt\pimes\initial\signal_processing.py`

Hits: `raw, H, Z, log`

```text
3: Bandpass filter PC3 dan analisis rasio Z/H untuk data geomagnetik.
9: import logging
11: logger = logging.getLogger(__name__)
15:     """Process geomagnetic signals with PC3 bandpass filter."""
19:         Initialize processor.
22:             sampling_rate: Sampling rate in Hz (default: 1.0 for 1-second data)
26:         # PC3 pulsation frequency range: 22-100 mHz (0.022-0.1 Hz)
28:         self.pc3_low = 0.022  # Hz
29:         self.pc3_high = 0.1   # Hz
31:     def handle_gaps(self, data):
33:         New Hybrid Gap Strategy for Dissertation Audit:
35:         - Gap > 5s: Zero-Padding + Binary Mask.
```

## `D:\opt\pimes\intial\geomagnetic_fetcher.py`

Hits: `raw, H, Z, log`

```text
2: Geomagnetic Data Fetcher - Enhanced with Dual Format Support
3: Mengambil data dari server geomagnetik via SSH dengan dukungan untuk:
5: 2. Format .gz (compressed binary) - 0.40MB per file (3.6x smaller)
7: Automatically detects and uses the best available format for maximum data availability.
15: import logging
16: import math
17: import gzip
19: logger = logging.getLogger(__name__)
22: sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
23: from read_mdata import read_604rcsv_new_python
25: # SSH Configuration
26: SSH_CONFIG = {
```

## `D:\opt\pimes\intial\geomagnetic_fetcher_dual_format.py`

Hits: `raw, H, Z, log`

```text
2: Geomagnetic Data Fetcher - Dual Format Support
3: Mengambil data dari server geomagnetik via SSH dengan dukungan untuk:
5: 2. Format .gz (compressed binary)
7: Automatically detects and uses the best available format.
15: import logging
16: import math
17: import gzip
19: logger = logging.getLogger(__name__)
21: # SSH Configuration
22: SSH_CONFIG = {
23:     'host': '202.90.198.224',
29: class GeomagneticDataFetcherDual:
```

## `D:\opt\pimes\intial\read_mdata.py`

Hits: `raw, H, Z`

```text
1: ﻿#!/usr/bin/env python3
5: Python implementation of MATLAB `read_604rcsv_new.m` binary reader for FRG604RC 1-sec data.
7: Now computes X and Y components from H & D:
9:     X = H * cos(D_rad)
10:     Y = H * sin(D_rad)
13:     python read_mdata.py --year 2023 --month 1 --day 1 --stn ALR --path mdata
21: def read_604rcsv_new_python(year, month, day, stn, path):
22:     # follow MATLAB behavior for two-digit year
27:     # Try both compressed and uncompressed files
28:     filename = os.path.join(path, stn, f"S{yy:02d}{month:02d}{day:02d}.{stn}")
29:     filename_gz = filename + '.gz'
31:     # Check which file exists
```

## `D:\opt\pimes\intial\signal_processing.py`

Hits: `raw, H, Z, log`

```text
3: Bandpass filter PC3 dan analisis rasio Z/H untuk data geomagnetik.
9: import logging
11: logger = logging.getLogger(__name__)
15:     """Process geomagnetic signals with PC3 bandpass filter."""
19:         Initialize processor.
22:             sampling_rate: Sampling rate in Hz (default: 1.0 for 1-second data)
26:         # PC3 pulsation frequency range: 22-100 mHz (0.022-0.1 Hz)
28:         self.pc3_low = 0.022  # Hz
29:         self.pc3_high = 0.1   # Hz
31:     def handle_gaps(self, data):
33:         New Hybrid Gap Strategy for Dissertation Audit:
35:         - Gap > 5s: Zero-Padding + Binary Mask.
```

## `D:\opt\pimes\laws\run_blind_test_2026_v8.py`

Hits: `raw, H, Z, log`

```text
1: #!/usr/bin/env python3
6: import os, sys, logging, time, math, re, warnings
7: from pathlib import Path
11: import torch
12: import h5py
19: # ── Paths ────────────────────────────────────────────────────────────────
20: ROOT = Path(__file__).resolve().parent.parent
21: sys.path.insert(0, str(ROOT))
22: sys.path.insert(0, str(Path(__file__).resolve().parent))
28:     from app.models.ulf2_inference import extract_features_realtime_batch
29:     from app.utils.cwt_generator import generate_cwt_tensor_batch
33:         CHECKPOINTS_DIR, PRIORS_DIR, DETECTION_THRESHOLD,
```

## `D:\opt\pimes\laws\ulf2_feature_extractor.py`

Hits: `raw, H, Z, log`

```text
1: #!/usr/bin/env python3
4: ULF2A PHYSICS-FIRST FEATURE EXTRACTION
6: Extract 53 ULF features from 1 Hz magnetometer windows.
9:   1. Energy (12)       — H/D/Z rms, energy, power, peak freq
13:   5. Polarization (6)  — H/D cross-spectrum, ellipticity, planarity
15:   7. Coherence (8)     — pairwise R, PLV, growth rates
18:   - ulf1_windows.h5       (H_raw, D_raw, Z_raw, H_det, D_det, Z_det)
25: Hard constraints:
34: from pathlib import Path
37: import h5py
42: BASE = Path('D:/multi/scalogramv3')
48: FS = 1.0  # 1 Hz sampling rate
```

## `D:\opt\pimes\v8_operational\preprocessing\signal_processing.py`

Hits: `raw, H, Z, log`

```text
3: Bandpass filter PC3 dan analisis rasio Z/H untuk data geomagnetik.
9: import logging
11: logger = logging.getLogger(__name__)
15:     """Process geomagnetic signals with PC3 bandpass filter."""
19:         Initialize processor.
22:             sampling_rate: Sampling rate in Hz (default: 1.0 for 1-second data)
26:         # PC3 pulsation frequency range: 22-100 mHz (0.022-0.1 Hz)
28:         self.pc3_low = 0.022  # Hz
29:         self.pc3_high = 0.1   # Hz
31:     def handle_gaps(self, data):
33:         New Hybrid Gap Strategy for Dissertation Audit:
35:         - Gap > 5s: Zero-Padding + Binary Mask.
```

## `D:\opt\pimes\repository\staging\deploy\scripts\preprocessing\signal_processing.py`

Hits: `raw, H, Z, log`

```text
3: Bandpass filter PC3 dan analisis rasio Z/H untuk data geomagnetik.
9: import logging
11: logger = logging.getLogger(__name__)
15:     """Process geomagnetic signals with PC3 bandpass filter."""
19:         Initialize processor.
22:             sampling_rate: Sampling rate in Hz (default: 1.0 for 1-second data)
26:         # PC3 pulsation frequency range: 22-100 mHz (0.022-0.1 Hz)
28:         self.pc3_low = 0.022  # Hz
29:         self.pc3_high = 0.1   # Hz
31:     def handle_gaps(self, data):
33:         New Hybrid Gap Strategy for Dissertation Audit:
35:         - Gap > 5s: Zero-Padding + Binary Mask.
```

## `D:\opt\pimes\laws\Bayesian\V9_5_Bayesian_Model.py`

Hits: `v95, v9_5, raw, H, Z, log`

```text
1: #!/usr/bin/env python3
3: V9_5_Bayesian_Model.py — V9.5 REVISION: CONDITIONAL STATION-MODULATED PHYSICS (CSMP)
11: from pathlib import Path
12: import torch
13: import torch.nn as nn
14: import torch.nn.functional as F
16: _THIS_DIR  = Path(__file__).parent
17: _ROOT_DIR  = _THIS_DIR.parent
18: _V8_DIR    = _ROOT_DIR / "ScalogramV3_V8_Repository" / "model"
20: sys.path.insert(0, str(_ROOT_DIR))
21: sys.path.insert(0, str(_V8_DIR))
23: from V3_Model_v8 import MultiTaskScalogramV3_v8
```

## `D:\opt\pimes\laws\runtime\load_model.py`

Hits: `v95, H`

```text
1: from pathlib import Path
4: ROOT = Path("/opt/pimes")
6: sys.path.insert(0, str(ROOT / "laws"))
8: from app.models.v95_model import V95PimesInference
12:     checkpoint_path,
15:     model = V95PimesInference(
16:         checkpoint_path=checkpoint_path,
```

## `D:\opt\pimes\laws\validation_suite\inspect_geomagnetic_fetcher.py`

Hits: `H`

```text
4: sys.path.insert(0, "/opt/pimes/laws/preprocessing_bundle")
5: sys.path.insert(0, "/opt/pimes/laws/preprocessing_bundle/intial")
7: from geomagnetic_fetcher import GeomagneticDataFetcher
10: print("GeomagneticDataFetcher")
13: print(inspect.getsource(GeomagneticDataFetcher))
```

## `D:\opt\pimes\laws\runtime_source\runtime\load_model.py`

Hits: `v95, H`

```text
1: from pathlib import Path
4: ROOT = Path("/opt/pimes")
6: sys.path.insert(0, str(ROOT / "laws"))
8: from app.models.v95_model import V95PimesInference
12:     checkpoint_path,
15:     model = V95PimesInference(
16:         checkpoint_path=checkpoint_path,
```

## `D:\opt\pimes\laws\runtime_source\runtime\tests\test_load_model_import.py`

Hits: `H`

```text
1: from pathlib import Path
4: ROOT = Path(__file__).resolve().parent.parent
6: sys.path.insert(0, str(ROOT))
```

## `D:\opt\pimes\laws\runtime\tests\test_load_model_import.py`

Hits: `H`

```text
1: from pathlib import Path
4: ROOT = Path(__file__).resolve().parent.parent
6: sys.path.insert(0, str(ROOT))
```

## `D:\opt\pimes\laws\releases\LAWS_PREPROCESSING_V1\core\signal_processing.py`

Hits: `raw, H, Z, log`

```text
3: Bandpass filter PC3 dan analisis rasio Z/H untuk data geomagnetik.
9: import logging
11: logger = logging.getLogger(__name__)
15:     """Process geomagnetic signals with PC3 bandpass filter."""
19:         Initialize processor.
22:             sampling_rate: Sampling rate in Hz (default: 1.0 for 1-second data)
26:         # PC3 pulsation frequency range: 22-100 mHz (0.022-0.1 Hz)
28:         self.pc3_low = 0.022  # Hz
29:         self.pc3_high = 0.1   # Hz
31:     def handle_gaps(self, data):
33:         New Hybrid Gap Strategy for Dissertation Audit:
35:         - Gap > 5s: Zero-Padding + Binary Mask.
```

## `D:\opt\pimes\laws\releases\LAWS_PREPROCESSING_V1\data_fetching\geomagnetic_fetcher.py`

Hits: `raw, H, Z, log`

```text
2: Geomagnetic Data Fetcher - Enhanced with Dual Format Support
3: Mengambil data dari server geomagnetik via SSH dengan dukungan untuk:
5: 2. Format .gz (compressed binary) - 0.40MB per file (3.6x smaller)
7: Automatically detects and uses the best available format for maximum data availability.
15: import logging
16: import math
17: import gzip
18: from pathlib import Path
19: logger = logging.getLogger(__name__)
22: sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
23: from read_mdata import read_604rcsv_new_python
25: # SSH Configuration
```

## `D:\opt\pimes\laws\releases\LAWS_PREPROCESSING_V1\data_fetching\read_mdata.py`

Hits: `raw, H, Z`

```text
1: ﻿#!/usr/bin/env python3
5: Python implementation of MATLAB `read_604rcsv_new.m` binary reader for FRG604RC 1-sec data.
7: Now computes X and Y components from H & D:
9:     X = H * cos(D_rad)
10:     Y = H * sin(D_rad)
13:     python read_mdata.py --year 2023 --month 1 --day 1 --stn ALR --path mdata
21: def read_604rcsv_new_python(year, month, day, stn, path):
22:     # follow MATLAB behavior for two-digit year
27:     # Try both compressed and uncompressed files
28:     filename = os.path.join(path, stn, f"S{yy:02d}{month:02d}{day:02d}.{stn}")
29:     filename_gz = filename + '.gz'
31:     # Check which file exists
```

## `D:\opt\pimes\laws\releases\LAWS_PREPROCESSING_V1\data_loading\v3_dataloader.py`

Hits: `H, Z, log`

```text
1: import torch
2: import math
3: from torch.utils.data import Dataset, DataLoader
4: import h5py
6: from pathlib import Path
10:     ScalogramV3 Dataset: Tensors + [Kp, Dst] Cosmic Features.
11:     Dioptimalkan: Membuka HDF5 sekali di __init__ untuk mencegah I/O Bottleneck.
13:     def __init__(self, h5_file_path, group_name='train', transform=None, use_polarization=True, use_mad_norm=True, quantile=0.995):
14:         self.h5_file_path = str(h5_file_path)
17:         self.use_polarization = use_polarization
23:             with h5py.File(self.h5_file_path, 'r') as hf:
24:                 if self.group_name not in hf:
```

## `D:\opt\pimes\laws\preprocessing_bundle\core\signal_processing.py`

Hits: `raw, H, Z, log`

```text
3: Bandpass filter PC3 dan analisis rasio Z/H untuk data geomagnetik.
9: import logging
11: logger = logging.getLogger(__name__)
15:     """Process geomagnetic signals with PC3 bandpass filter."""
19:         Initialize processor.
22:             sampling_rate: Sampling rate in Hz (default: 1.0 for 1-second data)
26:         # PC3 pulsation frequency range: 22-100 mHz (0.022-0.1 Hz)
28:         self.pc3_low = 0.022  # Hz
29:         self.pc3_high = 0.1   # Hz
31:     def handle_gaps(self, data):
33:         New Hybrid Gap Strategy for Dissertation Audit:
35:         - Gap > 5s: Zero-Padding + Binary Mask.
```

## `D:\opt\pimes\laws\preprocessing_bundle\data_fetching\geomagnetic_fetcher.py`

Hits: `raw, H, Z, log`

```text
2: Geomagnetic Data Fetcher - Enhanced with Dual Format Support
3: Mengambil data dari server geomagnetik via SSH dengan dukungan untuk:
5: 2. Format .gz (compressed binary) - 0.40MB per file (3.6x smaller)
7: Automatically detects and uses the best available format for maximum data availability.
15: import logging
16: import math
17: import gzip
18: from pathlib import Path
19: logger = logging.getLogger(__name__)
22: sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
23: from read_mdata import read_604rcsv_new_python
25: # SSH Configuration
```

## `D:\opt\pimes\laws\preprocessing_bundle\data_fetching\read_mdata.py`

Hits: `raw, H, Z`

```text
1: ﻿#!/usr/bin/env python3
5: Python implementation of MATLAB `read_604rcsv_new.m` binary reader for FRG604RC 1-sec data.
7: Now computes X and Y components from H & D:
9:     X = H * cos(D_rad)
10:     Y = H * sin(D_rad)
13:     python read_mdata.py --year 2023 --month 1 --day 1 --stn ALR --path mdata
21: def read_604rcsv_new_python(year, month, day, stn, path):
22:     # follow MATLAB behavior for two-digit year
27:     # Try both compressed and uncompressed files
28:     filename = os.path.join(path, stn, f"S{yy:02d}{month:02d}{day:02d}.{stn}")
29:     filename_gz = filename + '.gz'
31:     # Check which file exists
```

## `D:\opt\pimes\laws\preprocessing_bundle\data_loading\v3_dataloader.py`

Hits: `H, Z, log`

```text
1: import torch
2: import math
3: from torch.utils.data import Dataset, DataLoader
4: import h5py
6: from pathlib import Path
10:     ScalogramV3 Dataset: Tensors + [Kp, Dst] Cosmic Features.
11:     Dioptimalkan: Membuka HDF5 sekali di __init__ untuk mencegah I/O Bottleneck.
13:     def __init__(self, h5_file_path, group_name='train', transform=None, use_polarization=True, use_mad_norm=True, quantile=0.995):
14:         self.h5_file_path = str(h5_file_path)
17:         self.use_polarization = use_polarization
23:             with h5py.File(self.h5_file_path, 'r') as hf:
24:                 if self.group_name not in hf:
```

## `D:\opt\pimes\laws\app\models\v8_model.py`

Hits: `H, Z, log`

```text
1: #!/usr/bin/env python3
5: Architecture: MultiTaskScalogramV3_v8
10:   - Task heads: detection, magnitude (5 bins), azimuth (sincos), SupCon projection
12: Magnitude head outputs 5 logits → bin centers [0,1,2,3,4] → discretized M.
16: import logging
17: from pathlib import Path
20: import torch
21: import torch.nn.functional as F
23: logger = logging.getLogger(__name__)
26: _V8_MODEL_PATH = Path(__file__).resolve().parents[2] / 'ScalogramV3_V8_Repository' / 'model' / 'V3_Model_v8.py'
31:     spec = importlib.util.spec_from_file_location('V3_Model_v8', str(_V8_MODEL_PATH))
34:     return mod.MultiTaskScalogramV3_v8
```

## `D:\opt\pimes\laws\app\models\v95_model.py`

Hits: `v95, v9_5, H, Z, log`

```text
1: #!/usr/bin/env python3
3: v95_model.py — V9.5 PIMES (Physics-Informed Magnitude Estimation System) inference wrapper.
5: Architecture: MultiTaskScalogramV9_5_Bayesian
6:   - V8 backbone (EfficientNet-B1 + BiGRU + GNN + cosmic gating) — frozen
7:   - BayesianAzimuthHeadV95 with:
9:       * ConditionalTemporalAttention (station-aware physics features)
12:       * Gated fusion → [sin, cos] azimuth
15:   1. Gatekeeper: Detection + Azimuth + Storm filter
16:   2. Azimuth estimator (station-aware with Bayesian priors)
22: import logging
23: from pathlib import Path
26: import torch
```

## `D:\opt\pimes\deployv8\deploy\scripts\preprocessing\signal_processing.py`

Hits: `raw, H, Z, log`

```text
3: Bandpass filter PC3 dan analisis rasio Z/H untuk data geomagnetik.
9: import logging
11: logger = logging.getLogger(__name__)
15:     """Process geomagnetic signals with PC3 bandpass filter."""
19:         Initialize processor.
22:             sampling_rate: Sampling rate in Hz (default: 1.0 for 1-second data)
26:         # PC3 pulsation frequency range: 22-100 mHz (0.022-0.1 Hz)
28:         self.pc3_low = 0.022  # Hz
29:         self.pc3_high = 0.1   # Hz
31:     def handle_gaps(self, data):
33:         New Hybrid Gap Strategy for Dissertation Audit:
35:         - Gap > 5s: Zero-Padding + Binary Mask.
```

## `D:\opt\pimes\audit_eews\Bayesian\V9_5_Bayesian_Model.py`

Hits: `v95, v9_5, raw, H, Z, log`

```text
1: #!/usr/bin/env python3
3: V9_5_Bayesian_Model.py — V9.5 REVISION: CONDITIONAL STATION-MODULATED PHYSICS (CSMP)
11: from pathlib import Path
12: import torch
13: import torch.nn as nn
14: import torch.nn.functional as F
16: _THIS_DIR  = Path(__file__).parent
17: _ROOT_DIR  = _THIS_DIR.parent
18: _V8_DIR    = _ROOT_DIR / "ScalogramV3_V8_Repository" / "model"
20: sys.path.insert(0, str(_ROOT_DIR))
21: sys.path.insert(0, str(_V8_DIR))
23: from V3_Model_v8 import MultiTaskScalogramV3_v8
```

## `D:\opt\pimes\audit_eews\eews_operational\Bayesian\V9_5_Bayesian_Model.py`

Hits: `v95, v9_5, raw, H, Z, log`

```text
1: #!/usr/bin/env python3
3: V9_5_Bayesian_Model.py — V9.5 REVISION: CONDITIONAL STATION-MODULATED PHYSICS (CSMP)
11: from pathlib import Path
12: import torch
13: import torch.nn as nn
14: import torch.nn.functional as F
16: _THIS_DIR  = Path(__file__).parent
17: _ROOT_DIR  = _THIS_DIR.parent
18: _V8_DIR    = _ROOT_DIR / "ScalogramV3_V8_Repository" / "model"
20: sys.path.insert(0, str(_ROOT_DIR))
21: sys.path.insert(0, str(_V8_DIR))
23: from V3_Model_v8 import MultiTaskScalogramV3_v8
```

## `D:\opt\pimes\audit_eews\eews_operational\app\models\v8_model.py`

Hits: `H, Z, log`

```text
1: #!/usr/bin/env python3
5: Architecture: MultiTaskScalogramV3_v8
10:   - Task heads: detection, magnitude (5 bins), azimuth (sincos), SupCon projection
12: Magnitude head outputs 5 logits → bin centers [0,1,2,3,4] → discretized M.
16: import logging
17: from pathlib import Path
20: import torch
21: import torch.nn.functional as F
23: logger = logging.getLogger(__name__)
26: _V8_MODEL_PATH = Path(__file__).resolve().parent / 'v8_repo' / 'model' / 'V3_Model_v8.py'
31:     spec = importlib.util.spec_from_file_location('V3_Model_v8', str(_V8_MODEL_PATH))
34:     return mod.MultiTaskScalogramV3_v8
```

## `D:\opt\pimes\audit_eews\eews_operational\app\models\v95_model.py`

Hits: `v95, v9_5, H, Z, log`

```text
1: #!/usr/bin/env python3
3: v95_model.py — V9.5 PIMES (Physics-Informed Magnitude Estimation System) inference wrapper.
5: Architecture: MultiTaskScalogramV9_5_Bayesian
6:   - V8 backbone (EfficientNet-B1 + BiGRU + GNN + cosmic gating) — frozen
7:   - BayesianAzimuthHeadV95 with:
9:       * ConditionalTemporalAttention (station-aware physics features)
12:       * Gated fusion → [sin, cos] azimuth
15:   1. Gatekeeper: Detection + Azimuth + Storm filter
16:   2. Azimuth estimator (station-aware with Bayesian priors)
22: import logging
23: from pathlib import Path
26: import torch
```

## `D:\opt\pimes\audit_eews\eews_operational\app\models\bayesian\V9_5_Bayesian_Model.py`

Hits: `v95, v9_5, raw, H, Z, log`

```text
1: #!/usr/bin/env python3
3: V9_5_Bayesian_Model.py — V9.5 REVISION: CONDITIONAL STATION-MODULATED PHYSICS (CSMP)
11: from pathlib import Path
12: import torch
13: import torch.nn as nn
14: import torch.nn.functional as F
16: _THIS_DIR  = Path(__file__).parent
17: _ROOT_DIR  = _THIS_DIR.parent
18: _V8_DIR    = _ROOT_DIR / "ScalogramV3_V8_Repository" / "model"
20: sys.path.insert(0, str(_ROOT_DIR))
21: sys.path.insert(0, str(_V8_DIR))
23: from V3_Model_v8 import MultiTaskScalogramV3_v8
```

## `D:\opt\pimes\1dep_ready\laws\run_blind_test_2026_v8.py`

Hits: `raw, H, Z, log`

```text
1: #!/usr/bin/env python3
6: import os, sys, logging, time, math, re, warnings
7: from pathlib import Path
11: import torch
12: import h5py
19: # ── Paths ────────────────────────────────────────────────────────────────
20: ROOT = Path(__file__).resolve().parent.parent
21: sys.path.insert(0, str(ROOT))
22: sys.path.insert(0, str(Path(__file__).resolve().parent))
28:     from app.models.ulf2_inference import extract_features_realtime_batch
29:     from app.utils.cwt_generator import generate_cwt_tensor_batch
33:         CHECKPOINTS_DIR, PRIORS_DIR, DETECTION_THRESHOLD,
```

## `D:\opt\pimes\1dep_ready\laws\ulf2_feature_extractor.py`

Hits: `raw, H, Z, log`

```text
1: #!/usr/bin/env python3
4: ULF2A PHYSICS-FIRST FEATURE EXTRACTION
6: Extract 53 ULF features from 1 Hz magnetometer windows.
9:   1. Energy (12)       — H/D/Z rms, energy, power, peak freq
13:   5. Polarization (6)  — H/D cross-spectrum, ellipticity, planarity
15:   7. Coherence (8)     — pairwise R, PLV, growth rates
18:   - ulf1_windows.h5       (H_raw, D_raw, Z_raw, H_det, D_det, Z_det)
25: Hard constraints:
34: from pathlib import Path
37: import h5py
42: BASE = Path('D:/multi/scalogramv3')
48: FS = 1.0  # 1 Hz sampling rate
```

## `D:\opt\pimes\1dep_ready\laws\Bayesian\V9_5_Bayesian_Model.py`

Hits: `v95, v9_5, raw, H, Z, log`

```text
1: #!/usr/bin/env python3
3: V9_5_Bayesian_Model.py — V9.5 REVISION: CONDITIONAL STATION-MODULATED PHYSICS (CSMP)
11: from pathlib import Path
12: import torch
13: import torch.nn as nn
14: import torch.nn.functional as F
16: _THIS_DIR  = Path(__file__).parent
17: _ROOT_DIR  = _THIS_DIR.parent
18: _V8_DIR    = _ROOT_DIR / "ScalogramV3_V8_Repository" / "model"
20: sys.path.insert(0, str(_ROOT_DIR))
21: sys.path.insert(0, str(_V8_DIR))
23: from V3_Model_v8 import MultiTaskScalogramV3_v8
```

## `D:\opt\pimes\1dep_ready\laws\preprocessing_bundle\core\signal_processing.py`

Hits: `raw, H, Z, log`

```text
3: Bandpass filter PC3 dan analisis rasio Z/H untuk data geomagnetik.
9: import logging
11: logger = logging.getLogger(__name__)
15:     """Process geomagnetic signals with PC3 bandpass filter."""
19:         Initialize processor.
22:             sampling_rate: Sampling rate in Hz (default: 1.0 for 1-second data)
26:         # PC3 pulsation frequency range: 22-100 mHz (0.022-0.1 Hz)
28:         self.pc3_low = 0.022  # Hz
29:         self.pc3_high = 0.1   # Hz
31:     def handle_gaps(self, data):
33:         New Hybrid Gap Strategy for Dissertation Audit:
35:         - Gap > 5s: Zero-Padding + Binary Mask.
```

