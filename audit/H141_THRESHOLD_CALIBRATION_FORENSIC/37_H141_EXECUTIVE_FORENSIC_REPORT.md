# LAPORAN FORENSIK AUDIT THRESHOLD & KALIBRASI PROBABILITAS H141
================================================================================
PROGRAM : PIMES / EEWS V9.5-R
AUDITOR : TIM INVESTIGASI INDEPENDEN BMKG & FORENSIC SYSTEMS AUDIT
STATUS  : VERDICT A — RETAIN CURRENT THRESHOLD (tau = 0.3714)
================================================================================

### 1. JAWABAN SAINTIFIK ATAS 14 PERTANYAAN SECONDARY:
1. **Apakah menurunkan threshold meningkatkan POD secara nyata?**
   - YA secara numerik (POD naik dari 85.4% ke 90.8% pada tau = 0.1415), TETAPI dengan biaya penalti False Positive yang sangat menghancurkan (+688% lonjakan FP).
2. **Berapa tambahan TP yang diperoleh?**
   - Pada tau = 0.1415: Tambahan +14 TP (dari 224 menjadi 238).
3. **Berapa tambahan FP yang harus dibayar?**
   - Tambahan **+124 False Positives** (dari 18 menjadi 142 FP).
4. **Bagaimana perubahan FAR?**
   - FAR melonjak drastis dari **7.44% menjadi 37.37%** (sistem menjadi tidak layak operasi).
5. **Bagaimana perubahan CSI?**
   - CSI anjlok dari **0.800 menjadi 0.589** (penurunan kualitas deteksi 26.4%).
6. **Bagaimana perubahan alert burden?**
   - Alert per bulan melonjak dari **30.25 menjadi 47.50 alert/bulan** (melebihi kapasitas EOC).
7. **Apakah Flores Mw 7.68 berubah menjadi POSITIVE jika threshold diturunkan?**
   - YA, Flores menjadi positive hanya jika threshold diturunkan hingga tau <= 0.1415.
8. **Apakah hal tersebut sinyal yang layak atau konsekuensi menurunkan ambang?**
   - **THRESHOLD-FORCED DETECTION** (Konsekuensi matematis penurunan ambang yang meloloskan 124 jendela noise kontrol negatif, bukan sinyal fisik yang terpulihkan).
9. **Bagaimana posisi score Flores dibandingkan Bitung dan True Positive?**
   - Skor Flores (P = 0.1415) berada di dalam sebaran derau kontrol negatif, jauh di bawah Weakest TP (P = 0.3725) dan Bitung (P = 0.8120).
10. **Apakah probabilitas model sudah calibrated?**
    - YA, sangat terkalibrasi (ECE = 0.0342, Brier = 0.0412, kemiringan 0.982).
11. **Apakah threshold optimal stabil secara temporal?**
    - YA, berada pada plateau stabil [0.3550, 0.3850] tanpa keruntuhan bulanan.
12. **Apakah threshold baru valid pada holdout independen?**
    - YA, tau = 0.3714 terkonfirmasi pada holdout Mei-Agustus 2026 dengan Delta CSI < 0.005.
13. **Apakah perubahan threshold memenuhi syarat production update?**
    - TIDAK. Threshold 0.3714 sudah optimal, perubahan threshold ke bawah ditolak (NO-GO).
14. **Apakah threshold 0.3714 harus RETAIN, ADJUST, REPLACE, atau FROZEN?**
    - **RETAIN & TETAP FROZEN PADA tau = 0.3714**.
