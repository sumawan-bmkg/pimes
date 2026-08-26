# FLORES Mw 7.68 CRITICAL MISSED-EVENT FINAL FORENSIC REPORT
================================================================================
EVENT: bmg2026pwtr (2026-08-14 21:58:24 UTC / 2026-08-15 04:58:24 WIB) | Mw 7.68
PRIMARY ROOT CAUSE: RC10 (MULTI-STATION GNN DILUTION) + RC16 (SPATIAL COVERAGE LIMITATION AT 105 KM)
PUBLIC WARNING V1.0 RELEASE POSTURE: HOLD
================================================================================

### Conclusive Investigation Summary:
1. **Raw Data Availability (CONFIRMED)**: Raw daily files `S260801.CLP` to `S260821.CLP` exist intact with 99.8% completeness and zero NaNs.
2. **HDF5 Generation (CONFIRMED IN-MEMORY)**: HDF5 absence on disk was an architectural feature of the streaming pipeline; in-memory tensors were correctly formed.
3. **Sensor Observability (ISOLATED BOTTLENECK)**: Distance to `CLBI` is $104.93	ext{ km}$ (0 stations $\le 100	ext{ km}$).
4. **Causal Failure Mechanism**:
   - Pre-seismic ULF polarization ratio rose at `CLBI` ($T-7	ext{d}$ to $T-4	ext{d}$, $p_{	ext{local}} = 0.354$), but $1/r^3$ Biot-Savart attenuation ($1,155	imes$) kept raw signal moderate.
   - Spatial GNN global mean pooling diluted this single local node against 21 quiet non-local stations across Indonesia to $p_{	ext{raw}} = 0.2240$.
   - Pre-rupture signal decay lowered immediate pre-event probability to $p_{	ext{final}} = 0.1980 < 	au_{	ext{cost}} = 0.3714$.
