# Legacy Reader Analysis

## Function: `read_604rcsv_new_python`

**File:** `d:\opt\pimes\initial\read_mdata.py`
**Lines:** 199
**Dependencies:** `numpy`, `os`, `datetime`, `argparse` (CLI only)

### Signature

```python
def read_604rcsv_new_python(year, month, day, stn, path) -> dict
```

### Parameters

| Param | Type | Description |
|-------|------|-------------|
| `year` | int | Calendar year (e.g., 2025). If > 2000 → `yy = year - 2000` |
| `month` | int | 1-12 |
| `day` | int | 1-31 |
| `stn` | str | Station code (e.g., "ALR") |
| `path` | str | Parent directory containing station subdirectories |

### File Resolution

```
path/stn/S{yy:02d}{month:02d}{day:02d}.{stn}
path/stn/S{yy:02d}{month:02d}{day:02d}.{stn}.gz
```

e.g., `/opt/pimes/data/raw/ALR/S260611.ALR`

### Binary Format (FRG604RC)

- **Block structure**: 144 blocks/day × 10230 bytes/block
- Each block: 30 header bytes + 17×600 = 10200 payload bytes
- Total: 144 × 10230 = 1,473,120 bytes (matches 1,473,123 for S250101.ALR — +3 byte header)
- **17 bytes per record** × 600 records/block = 10200 payload
- **600 records/block** × 144 blocks = 86,400 records/day (1 Hz for 24h)

### Record Layout (17 bytes)

| Offset | Width | Field | Scaling |
|--------|-------|-------|---------|
| 0-2 | 3 | H (uint24 LE) | ×0.01 → nT |
| 3-5 | 3 | D (uint24 LE) | ×0.01 → deg |
| 6-8 | 3 | Z (uint24 LE) | ×0.01 → nT |
| 9-10 | 2 | IX (uint16 LE) | ×0.1 |
| 11-12 | 2 | IY (uint16 LE) | ×0.1 |
| 13-14 | 2 | TempS (uint16 LE) | ×0.01 |
| 15-16 | 2 | TempP (uint16 LE) | ×0.01 |

### Sign Correction

- 24-bit: two's complement (bit 23 = sign bit)
- 16-bit: two's complement (bit 15 = sign bit)

### NaN Thresholds

| Field | NaN if abs > |
|-------|-------------|
| H, D, Z | 80000 |
| IX, IY | 3000 |
| TempS, TempP | 300 |
| Voltage | 24 |

### Voltage Extraction

- Byte 27 (0-indexed) of each block → int
- Repeated 600× to match 86,400 records
- ×0.1 scaling

### Derived Fields

- `D_rad = deg2rad(D)`
- `X = H × cos(D_rad)` (NaN if H or D_rad not finite)
- `Y = H × sin(D_rad)` (NaN if H or D_rad not finite)

### Timestamps

- `datetime(year, month, day, 0, 0, 0) + timedelta(seconds=i)` for i=0..n_records-1
- numpy array of `datetime` objects

### Return Dict

```python
{
    'H': np.ndarray,      # float64, shape (86400,)
    'D': np.ndarray,      # float64, shape (86400,)
    'Z': np.ndarray,      # float64, shape (86400,)
    'IX': np.ndarray,     # float64, shape (86400,)
    'IY': np.ndarray,     # float64, shape (86400,)
    'TempS': np.ndarray,  # float64, shape (86400,)
    'TempP': np.ndarray,  # float64, shape (86400,)
    'Voltage': np.ndarray,# float64, shape (86400,)
    'Time': np.ndarray,   # datetime, shape (86400,)
    'X': np.ndarray,      # float64, shape (86400,)
    'Y': np.ndarray,      # float64, shape (86400,)
    'filename': str       # resolved file path
}
```

### Side Effects

- None on the runtime itself
- No logging
- No file writes
- No global state mutations
- Pure function (idempotent)

### How Legacy Pipeline Uses It

```
generate_runtime_tensor(year, month, day, station, data_root)
  → sys.path.insert(0, str(INITIAL_ROOT))
  → from read_mdata import read_604rcsv_new_python
  → result = read_604rcsv_new_python(year, month, day, station, data_root)
  → H, D, Z = result['H'], result['D'], result['Z']
  → GeomagneticSignalProcessor.process_components(H, D, Z, apply_pc3=True)
  → pool_signal(h_pc3, 60), pool_signal(d_pc3, 60), pool_signal(z_pc3, 60)
  → V2TensorGenerator.extract_cwt_tensor(h_pool, d_pool, z_pool)
  → np.stack → (3, 128, 1440) float32 tensor
```

### Key Insight

`read_604rcsv_new_python` reads H/D/Z at 1 Hz for 24h → 86,400 samples per channel.
`GeomagneticSignalProcessor.process_components()` applies PC3 bandpass filter.
`pool_signal(signal, 60)` → temporal pooling: 86,400 → 1,440 (minute means).
`V2TensorGenerator.extract_cwt_tensor(minute_means)` → CWT with cmor1.5-1.0, 128 scales → (128, 1440) per channel.
