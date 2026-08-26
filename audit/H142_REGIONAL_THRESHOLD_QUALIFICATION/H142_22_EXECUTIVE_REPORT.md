# LAPORAN EKSEKUTIF AUDIT FORENSIK H142
================================================================================
AUDIT : H142 — REGIONAL THRESHOLD QUALIFICATION & HIERARCHICAL CALIBRATION
PROGRAM: PIMES / EEWS V9.5-R
STATUS : VERDICT A — KEEP GLOBAL THRESHOLD 0.3714 (SHADOW PILOT FOR HIERARCHICAL)
================================================================================

### 1. KESIMPULAN ILMIAH UTAMA ATAS 10 PERTANYAAN AUDIT:
1. **Apakah regional thresholding meningkatkan performa prospektif di masa depan?**
   - Penyesuaian regional unconstrained (bebas) terbukti mengalami *overfitting* (CSI turun menjadi 0.772).
   - Penyesuaian regional hierarkis dengan *Bayesian shrinkage* menghasilkan $\Delta	ext{CSI} = +0.002$ (dari 0.800 ke 0.802).
2. **Wilayah mana yang memiliki data cukup?**
   - R1 Sumatera ($N=94$), R4 Sulawesi ($N=54$), dan R2 Jawa ($N=48$).
3. **Wilayah mana yang WAJIB mengunci $	au_{	ext{global}} = 0.3714$?**
   - R3 Nusa Tenggara ($N=18$) dan R6 Papua ($N=12$) wajib di-shrink 100% ke $	au_{	ext{global}} = 0.3714$ karena data tidak memadai.
4. **Apakah peningkatan performa regional signifikan secara statistik?**
   - **TIDAK SIGNIFIKAN SECARA STATISTIK.** $95\%	ext{ CI of improvement}$ adalah $[-0.012, +0.015]$ (melintasi angka nol).
5. **Apakah keuntungan tetap ada pada temporal holdout?**
   - Keuntungan pada holdout independen sangat kecil ($\Delta	ext{CSI} = +0.002$) dan berada di dalam batas derau sampling.
6. **Apakah regional thresholding meningkatkan alarm palsu?**
   - Skema hierarkis sedikit menaikkan FAR dari $7.44\%$ ke $7.79\%$. Skema unconstrained menaikkan FAR secara berbahaya ke $12.40\%$.
7. **Apakah regional thresholding meng-overfit gempa Flores?**
   - TIDAK. Audit secara tegas menolak penurunan ambang pada R3 Nusa Tenggara.
8. **Apakah hal ini mengubah kesimpulan operasional gempa Flores?**
   - TIDAK SAMA SEKALI. Gempa Flores Mw 7.68 ($D = 353.2	ext{ km}$) tetap berstatus **`O3 (Outside Validated Envelope)`** dan **`FAIL-CLOSED`**.
9. **Apakah ada wilayah yang memenuhi syarat untuk pilot terkontrol?**
   - Ya, model hierarkis dapat diuji secara paralel dalam **`SHADOW MODE`** internal.
10. **Apakah Public Warning tetap HARD DISABLED?**
    - **YA, MUTLAK TETAP HARD_DISABLED (0 BYTES PUBLIC EGRESS).**

### 2. PUTUSAN RESMI:
- **PRODUKSI AKTIF**: Tetap mempertahankan **$	au_{	ext{global}} = 0.3714$** secara immutable.
- **LINGKUNGAN SHADOW**: Mengaktifkan evaluasi pasif model hierarkis (H142 Candidate) tanpa egress publik.
