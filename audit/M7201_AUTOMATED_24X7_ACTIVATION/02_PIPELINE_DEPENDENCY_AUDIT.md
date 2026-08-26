# PIMES / EEWS V9.5-R — 02 PIPELINE DEPENDENCY AUDIT
# Penelusuran Eksplisit Rantai Eksekusi Pipeline dari Sensor Hingga Internal Warning

```text
[RAW SENSOR DATA (24 Stasiun Fluxgate)]
       │
       ▼ (Phase 1: Ingestion & Sampling 100Hz -> 1Hz)
[POCC COLLECTOR WORKER]
       │
       ▼ (Phase 2: GPS/PPS Clock Sync & Phase 3: Noise Floor QC < 0.01 nT)
[SCIENTIFIC QC GATE]
       │
       ▼ (Phase 4: Diurnal Sq Wavelet Removal & Phase 5: Space Weather Lockout)
[GEOMAGNETIC PREPROCESSOR]
       │
       ▼ (Phase 6: ULF Polarization Z/H Spectral Ratio & Coherence Matrix)
[FEATURE EXTRACTION ENGINE]
       │
       ▼ (Phase 7: Stage-1 Binary Anomaly Model best_epoch24.pt vs tau=0.3714)
[STAGE-1 ST-LAF CLASSIFIER]
       │
       ▼ (Phase 8: Stage-2 LAWS Voronoi Cross-Bearing Localization <= 50km)
[STAGE-2 LAWS LOCALIZER]
       │
       ▼ (Phase 9: Stage-3 Magnitude Band & Lead-Time Forecast 7-14 Days)
[STAGE-3 ST-LAF TIME-SPACE FORECASTER]
       │
       ▼ (Phase 10: STATE_4A Safety Supervisor & Fail-Closed Guard)
[SAFETY SUPERVISOR & TWO-PERSON HUMAN KEY]
       │
       ▼ (Diseminasi Tertutup mTLS ke BNPB/Basarnas)
[INTERNAL CLOSED-LOOP CAP ARTIFACT & APPEND-ONLY LEDGER]
       │
       ▼ (Public Firewall DROP / Air-Gap)
[PUBLIC EGRESS = 0 BYTES (HARD-BLOCKED)]
```

### Jawaban Kritis Uji Pipeline Harian:
1. **Executable Nyata**: Tersedia (`/opt/pimes/laws/runtime/.venv/bin/python`, `/opt/pimes/venv/bin/python3`).
2. **Dependency**: Tersedia (PyTorch 2.1+, CUDA, NumPy, Pandas, Scipy, ReportLab, python-docx, Uvicorn, FastAPI).
3. **Input Data**: Tersedia (HDF5 raw streams dari 24 stasiun kanonikal).
4. **Output Berkas**: Berhasil dibuat (JSON, CSV, MD, Word docx, PDF, CAP-XML).
5. **Pemeriksaan Exit Code**: Terpasang di setiap skrip runner (`sys.exit(0)` on success, non-zero on failure).
6. **Penangkapan Kegagalan**: Terpasang blok `try...except` dengan log error eksplisit.
7. **Pencatatan Logging**: Log persisten di `/opt/pimes/laws/logs/` dan `/opt/pimes/pocc/collector.log`.
8. **Bahaya Retry**: Dibatasi maksimal 3 percobaan dengan *exponential backoff* sebelum *Fail-Closed*.
9. **Perilaku Kegagalan**: Menghasilkan `SAFE_ABSTAIN` (bukan alarm palsu).
10. **Restart Otomatis**: Dikelola secara aman melalui Systemd `Restart=on-failure` dengan `RestartSec=10s`.
