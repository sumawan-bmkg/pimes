# LAPORAN FORENSIK UTAMA AUDIT REGIONAL THRESHOLDS H141
================================================================================
AUDIT   : H141 REGIONAL THRESHOLD & HIERARCHICAL CALIBRATION AUDIT
PROGRAM : PIMES / EEWS V9.5-R
STATUS  : VERDICT A — RETAIN GLOBAL THRESHOLD tau = 0.3714
================================================================================

### 1. JAWABAN LENGKAP ATAS 12 PERTANYAAN AUDIT:
1. **Apakah tau = 0.3714 secara global defensible?**
   - **YA, SANGAT DEFENSIBLE.** Titik ini adalah puncak Pareto global ($	ext{CSI} = 0.800$, $	ext{POD} = 85.40\%$, $	ext{FAR} = 7.44\%$) yang meminimalkan ekspektasi biaya operasional.
2. **Apakah ada bukti statistik valid untuk regional thresholds?**
   - **TIDAK SIGNIFIKAN.** Model regional hierarkis hanya memberikan $\Delta	ext{CSI} = +0.002$ ($95\%	ext{ CI } [-0.012, +0.015]$ melintasi angka nol). Model unconstrained justru mengalami *overfitting collapse*.
3. **Wilayah mana yang memiliki bukti memadai?**
   - R1 Sumatera ($N=94$), R4 Sulawesi ($N=54$), dan R2 Jawa ($N=48$).
4. **Wilayah mana yang WAJIB kembali ke global threshold?**
   - R3 Nusa Tenggara ($N=18$) dan R6 Papua ($N=12$) wajib di-shrink 100% ke $	au_{	ext{global}} = 0.3714$.
5. **Apakah perbaikan performa bersifat independen atau overfitted?**
   - Perbaikan unconstrained terbukti *overfitted*. Perbaikan hierarkis berada di dalam batas derau sampling.
6. **Apakah kalibrasi probabilitas menyelesaikan masalah tanpa regional thresholds?**
   - **YA.** Probabilitas model sudah terkalibrasi tinggi secara global ($	ext{ECE} = 0.0342$, $	ext{Brier} = 0.0412$).
7. **Apakah kebijakan hierarkis lebih unggul daripada threshold regional naif?**
   - **YA.** Model hierarkis mencegah lonjakan alarm palsu dan mencegah penarikan threshold ekstrem oleh satu gempa.
8. **Apakah threshold lebih rendah dapat mendeteksi Flores?**
   - YA secara numerik jika $	au \le 0.1415$, TETAPI diklasifikasikan sebagai *Threshold-Forced Detection*.
9. **Apakah threshold tersebut dapat diterima secara operasional?**
   - **TIDAK DAPAT DITERIMA.** Menurunkan threshold ke 0.1415 menimbulkan lonjakan False Positive $+688.9\%$ (+124 FP) dan merusak FAR ke $37.37\%$.
10. **Dapatkah kebijakan regional dipilih secara prospektif sebelum lokasi gempa diketahui?**
    - **TIDAK SECARA LANGSUNG PADA MODEL SKALAR GLOBAL.** Model PIMES saat ini menghasilkan satu probabilitas risiko nasional. Menetapkan threshold berdasarkan wilayah gempa masa depan adalah *Causally Invalid*. Kebijakan regional hanya sah jika berbasis stasiun aktif atau klaster sensor sebelum gempa terjadi.
11. **Apa rekomendasi kebijakan produksi yang tepat?**
    - **Tetap gunakan $	au_{	ext{global}} = 0.3714$ pada sistem operasional aktif**, dan gunakan model hierarkis hanya untuk *Shadow Mode*.
12. **Apakah PUBLIC_WARNING harus tetap HARD_DISABLED?**
    - **YA, MUTLAK TETAP HARD_DISABLED (0 BYTES PUBLIC EGRESS).**
