# PREPROCESSING INVENTORY
Path: `/opt/pimes/laws/preprocessing_bundle` & `/opt/pimes/laws/validation_suite`

## Current Implementation
- `ulf2_feature_extractor.py`: Extracts features from H, D, Z.
- CWT scaling logic (`cmor1.5-1.0`, 128 scales).
- Polarization `log10(Z/H)` logic exists but requires numerical stability verification (epsilon handling).

## Validation
- `validation_suite/` contains rigorous scientific validation for CWT, HDF5, normalization, bandpass, and signal alignment.
- DO NOT MODIFY preprocessing logic. Must preserve exact output for existing models.
