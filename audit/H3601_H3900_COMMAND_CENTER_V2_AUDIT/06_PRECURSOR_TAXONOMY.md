# H3606 — PRECURSOR TAXONOMY (P0 TO P7)

| Level | Taxonomy Code | Scientific Meaning | Public Action |
|:---:|:---|:---|:---:|
| **P0** | `NOMINAL` | Tidak ada anomali bermakna pada seluruh sensor | None |
| **P1** | `OBSERVED_ANOMALY` | Anomali observasional terdeteksi pada 1 stasiun | None |
| **P2** | `PERSISTENT_ANOMALY` | Anomali bertahan secara temporal (> 6 jam) | None |
| **P3** | `SPATIALLY_COHERENT` | Konsistensi multi-stasiun / koherensi spasial | None |
| **P4** | `PRECURSOR_CANDIDATE` | Kandidat prekursor terkualifikasi untuk tinjauan ilmiah | None |
| **P5** | `MODEL_ESCALATED` | Probabilitas AI model melewati ambang batas ($P \ge 0.3714$) | None |
| **P6** | `OPERATIONALLY_ELIGIBLE` | Lulus 4-Gate & Green Geofence, siap otorisasi 3-kunci | EOC Desk Review |
| **P7** | `PUBLIC_WARNING_AUTHORIZED` | Diotorisasi penuh oleh 3 Pejabat Kunci (Ed25519) | Authorized CAP |

**Critical Safety Rule**: Levels P0 to P6 MUST NOT claim an earthquake will occur.
