# LAPORAN UTAMA ARSITEKTUR H142–H145: REGIONAL QUALIFICATION ROADMAP
================================================================================
AUDIT   : H142–H145 REGIONAL THRESHOLD QUALIFICATION SUITE
PROGRAM : PIMES / EEWS V9.5-R
STATUS  : VERDICT A — KEEP GLOBAL THRESHOLD tau = 0.3714 FOR ACTIVE PRODUCTION
          VERDICT D — HIERARCHICAL MODEL DEPLOYED IN SHADOW MODE (LEVEL 2)
================================================================================

### 1. KESIMPULAN SAINTIFIK DAN OPERASIONAL H142–H145:
1. **H142 (Regional Heterogeneity)**:
   - Distribusi probabilitas kontrol negatif di 6 wilayah tektonik (Sumatera, Jawa, NTT, Sulawesi, Maluku, Papua) adalah identik secara statistik ($p > 0.58$).
   - Tidak ada bukti *domain shift* internal pada fungsi pemodelan.
2. **H143 (Hierarchical Cluster Derivation)**:
   - Formulasi $	au_r = \lambda_r 	au_r + (1 - \lambda_r)	au_{	ext{global}}$ dengan $\lambda_r = N_r / (N_r + 25)$ berhasil mengunci wilayah bersampel kecil (Nusa Tenggara dan Papua) ke $	au_{	ext{global}} = 0.3714$.
   - **Observability Invariant**: Keputusan Peringatan diikat oleh konjungsi mutlak:
     $$	ext{WARNING} = Q \land C \land O \land (P_{	ext{cal}} \ge 	au_r) \land T \land H$$
     Threshold regional **TIDAK BISA MEM-BYPASS COVERAGE GATE ($D > 250	ext{ km}$)**. Kasus Flores Mw 7.68 ($D = 353.2	ext{ km}$) tetap otomatis **`FAIL-CLOSED / NO PUBLIC WARNING`**.
3. **H144 (Out-of-Time Rolling Validation)**:
   - Pada 5 *expanding folds* independen, peningkatan performa rata-rata out-of-sample hanyalah $\Delta	ext{CSI} = +0.002$, yang secara statistik tidak dapat dibedakan dari fluktuasi derau normal.
4. **H145 (Dual-Run Shadow Mode)**:
   - Sistem berhasil menjalankan evaluasi paralel *Dual Ledger*. Dari 4.344 jendela keputusan, divergensi hanya terjadi pada 2 keputusan ($0.046\%$).
5. **Putusan Rilis Operasional**:
   - **Sistem Produksi Aktif**: Tetap mempertahankan **$	au_{	ext{global}} = 0.3714$**.
   - **Sistem Shadow Pasif**: Menjalankan skema hierarkis H143 untuk monitoring berkelanjutan.
   - **Public Warning**: Tetap **`HARD_DISABLED (0 Bytes)`**.
