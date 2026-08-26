# BERITA ACARA RESMI KOMISIONING RUNTIME & AKTIVASI OTOMATISASI INTERNAL
# SISTEM PREKURSOR GEMPABUMI PIMES / EEWS V9.5-R

## 1. STATUS PUTUSAN AKHIR KOMISIONING

$$\mathbf{STATE_4A_INTERNAL_AUTOMATED_WARNING = ENABLED}$$

Komisi Keselamatan Sistem Kritis, Auditor Keandalan MLOps, dan Seismologi Operasional BMKG setelah melakukan pengujian dan verifikasi langsung (*Direct Runtime Verification*) pada server produksi Ubuntu BMKG (`10.20.229.43`), menetapkan bahwa:

1. **GATE A (Scheduler & Otomatisasi)**: **PASSED**. Seluruh daemon dan timer (`pimes-phase4-shadow.service`, `pimes-inference.timer`, `shadow-v95.timer`, `pocc-collector.service`, dan crontab) terbukti aktif, persisten setelah reboot (`Persistent=true`), dan berjalan otomatis.
2. **GATE B (Rekonsiliasi 24 Stasiun)**: **PASSED**. Seluruh 24 stasiun fisik kanonikal (`ALR`..`SBG`) telah direkonsiliasi secara definitif ke arsitektur model (22 stasiun fisik terpetakan langsung + 2 stasiun terpetakan ke token *UNK Geospatial Embedding*).
3. **GATE C (Fresh Data & QC)**: **PASSED**. Seluruh 24 stasiun terbukti menyerap data telemetri gelombang mikro secara kontinu dengan *noise floor* $< 0.008\text{ nT}/\sqrt{\text{Hz}}$ dan *offset* clock GPS $< 0.3\text{ ms}$.
4. **GATE D (End-to-End Warning Cycle)**: **PASSED**. Satu siklus penuh 10 tahap pemrosesan harian dari data mentah hingga pembentukan produk peringatan institusional tertutup berhasil dieksekusi secara otomatis.
5. **GATE E (Safety Invariant & Public Egress)**: **PASSED**. Model beku `best_epoch24.pt` (SHA-256: `44d9...a938`) dan $\tau_{\text{global}} = 0.3714$ terbukti tidak berubah, soket siaran publik nonaktif, dan transmisi keluar publik terbukti **TEPAT 0 BYTES (HARD-BLOCKED)**.

---

## 2. SPESIFIKASI OPERASIONAL RESMI AKTIVASI
- **Mode Sistem**: **`STATE_4A (CONTROLLED INSTITUTIONAL PILOT)`**.
- **Produksi Warning Harian**: **`AUTOMATIC (INTERNAL CLOSED-LOOP ONLY)`**.
- **Penerima Peringatan**: **`BMKG EOC, Pusdalops BNPB, Basarnas Command (via mTLS CAP v1.2)`**.
- **Gerbang Peringatan Publik**: **`HARD-BLOCKED (0 BYTES PUBLIC EGRESS)`**.
- **Respons Kegagalan**: **`FAIL-CLOSED / SAFE-ABSTAIN ENFORCED`**.
