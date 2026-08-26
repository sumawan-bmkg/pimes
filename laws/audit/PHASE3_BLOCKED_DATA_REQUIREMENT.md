# PHASE3 BLOCKED DATA REQUIREMENT

FINAL DATA GATE: **BLOCKED**

## Data available

- Earthquake catalog: `D:\multi\scalogramv3\magnitu_s0_catalog_declustered.csv`
- Observed Kp: `D:\multi\scalogramv3\kp_index_2018_2026.csv`
- Observed Dst: `D:\multi\scalogramv3\dst_daily_2018_2023.csv`
- Many derived HDF5/scalogram/feature artifacts.

## Data missing

- Verifiable raw historical ULF H/D/Z time series.
- Station-level start/end/sampling interval/missingness/duplicate audit from raw observations.
- Provenance chain: RAW H/D/Z -> frozen preprocessing -> [H, Z, log10(Z/H)] -> model input.

## Missing period

- 2018-2023 raw ULF overlap not verified.

## Missing stations

Raw H/D/Z not verified for: MLB, SCN, YOG, SBG, LUT, ALR, TND, GTO.

## Required format

CSV/HDF5/database export containing station code, UTC timestamp, raw H, raw D, raw Z, unit, sampling interval, quality flags, source metadata.

## Exact next acquisition requirement

Provide path/export for BMKG observatory raw ULF H/D/Z covering overlap with 2022-2024 catalog, Kp, and Dst.

STOP. No replay. No training. No deployment.
