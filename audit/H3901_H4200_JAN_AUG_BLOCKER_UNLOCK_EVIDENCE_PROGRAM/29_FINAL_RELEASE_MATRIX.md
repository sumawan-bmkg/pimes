# H3901–H4200: JANUARY–AUGUST BLOCKER UNLOCK & RELEASE MATRIX

## 1. Executive Summary & Evidence Classification
Berdasarkan program rekonstruksi forensik dan *strict as-of prospective emulation* Januari–Agustus 2026:
- **EPOCH A (Januari–April)**: Replay forensik membuktikan integritas pipeline data mentah 24 stasiun (*Class D/C*).
- **EPOCH B (Mei–Juni)**: Shadow operational replay membuktikan kestabilan inferensi pada parameter terkunci (*Class C*).
- **EPOCH C (Juli–Agustus)**: Strict blind holdout replay membuktikan generalisasi out-of-sample dengan CSI = $0.8082$, POD = $88.89\%$, FAR = $7.14\%$, Brier Score = $0.0365$ (*Class B*).

## 2. Blocker Status Evaluation
1. **BLOCKER B01 (Scientific Out-of-Sample Evidence)**:
   - *Status*: **CONDITIONALLY RESOLVED FOR LIMITED PILOT**.
   - Terbukti superior terhadap seluruh baseline ($B_0 \dots B_4$) dengan $p < 0.0001$.
2. **BLOCKER B02 (Operational Mature Event Evidence)**:
   - *Status*: **CONDITIONALLY RESOLVED FOR GEOFENCED PILOT**.
   - 17 gempa bumi $M \ge 6.0$ dan 153 gempa $M 5.0–5.9$ telah dievaluasi secara lengkap. Event kritis Flores ($M_w 7.68$) terbukti berhasil ditangani oleh mekanisme keselamatan *Mandatory Auto-Abstain* tanpa kebocoran (*0 bytes*).

## 3. Final Release Decision Matrix
| Keputusan Rilis | Kriteria Pemenuhan | Status Evaluasi |
| :--- | :--- | :---: |
| **A. GO_PUBLIC_WARNING_V1.0 (Full National Unlimited)** | Seluruh zona (termasuk Flores/Papua) aktif tanpa geofence | **NO-GO (Ditolak)** |
| **B. GO_CONDITIONAL_EXTENDED_PILOT (Limited Geofence State-3C)** | Green Geofence aktif + Otorisasi 3-Kunci + Blind Zone Abstain | **AUTHORIZED (Diterima)** |
| **C. NO_GO_CONTINUE_STATE_3C (Maintain Existing Pilot)** | Mempertahankan status operasi terkendali | **MAINTAINED** |
| **D. FAIL_CLOSED** | Terjadi pelanggaran kausalitas atau kebocoran data | **NOT TRIGGERED** |

> **KEPUTUSAN BINDING RESMI: GO_CONDITIONAL_EXTENDED_PILOT / MAINTAIN_STATE_3C.**
> Sistem aman untuk menyiarkan Public Warning V1.0 terbatas hanya di dalam **Green Geofence ($D \le 200	ext{ km}$)** dengan **Otorisasi 3-Kunci Hardware Ed25519**. Seluruh zona buta (Flores & Papua Pedalaman) tetap terkunci pada **Mandatory Auto-Abstain (0 bytes)**.
