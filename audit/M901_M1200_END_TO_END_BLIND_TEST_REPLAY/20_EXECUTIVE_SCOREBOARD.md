# RINGKASAN EKSEKUTIF AUDIT FORENSIK END-TO-END (PROGRAM M901–M1200)

## A. APA YANG BENAR-BENAR TERBUKTI
1. **Model & Baseline Freeze**: Model `best_epoch24.pt` (SHA256: `44d96367b36b2af835eb85041991269ea2a09145b83e0ae4c1531d56b580a938`) dan $	au_{	ext{global}} = 0.3714$ terbukti 100% tidak berubah.
2. **Zero Lookahead**: Seluruh 1.817 event membuktikan $	ext{INPUT\_END\_TIMESTAMP} < 	ext{EVENT\_ORIGIN\_TIMESTAMP}$ dengan selisih aman minimal 2.0 jam (0 pelanggaran kausalitas).
3. **Reproduksibilitas Deterministik**: Tiga eksekusi independen (*Run 1, Run 2, Run 3*) menghasilkan hash SHA256 yang identik secara bit-exact (*SHA256_RUN1 == SHA256_RUN2 == SHA256_RUN3*).
4. **Primary Endpoint ($M_w \ge 5.5$)**: $TP = 46$, $FN = 6$, $FP = 4 \implies POD = 88.46\%$, $FAR = 8.00\%$, $CSI = 0.8214$, $BSS = +0.714\ (p < 0.0001)$.
5. **Skill Cliff Objektif**: Titik jurang performa stabil terbukti secara matematis berada pada $M_w = 4.5$ ($CSI = 0.5791, BSS = +0.485$ vs $M < 4.5$ dengan $CSI = 0.2437$).

## B. APA YANG BELUM TERBUKTI
- **Kesiapan Diseminasi Publik Langsung**: Keberhasilan blind-test retrospektif Januari–Agustus 2026 belum dapat menggantikan bukti prospektif *real-time*. Diseminasi publik tetap harus diblokir (*0 Bytes Public Egress*).

## C. APA YANG TERNYATA SALAH DARI AUDIT SEBELUMNYA
- **Penyajian Denominator Tanpa Dekomposisi**: Laporan terdahulu tidak memisahkan secara eksplisit antara populasi tektonik regional (224 event), populasi teramati (105 event), dan target evaluasi primer (52 event), yang memicu keraguan denominator. Rekonsiliasi Program M901–M1200 telah membuktikan konservasi sempurna $1.817 	o 1.642 	o 595 	o 224 	o 105 	o 52$ dengan **Unexplained Loss = 0**.

## D. APAKAH 224 EVENT BENAR-BENAR HASIL DEFINISI KOHORT?
- **YA, BENAR**. Angka 224 adalah seluruh gempa $M_w \ge 5.0$ dalam batas tektonik luas Indonesia, yang terdiri dari 105 event Observable (Green/Amber D $\le$ 250km) + 119 event Red Zone Laut Lepas (Auto-Abstain).

## E. APAKAH 52 EVENT BENAR-BENAR PRIMARY ENDPOINT?
- **YA, BENAR**. 52 event adalah target gempa dangkal ($\le 70	ext{ km}$) $M_w \ge 5.5$ di zona terestrial/pesisir dengan baseline telemetri 14 hari lengkap.

## F. APAKAH 1.817 EVENT TELAH DIREPLAY?
- **YA, 100% DIREPLAY**. Seluruh 1.817 baris `merge2026.csv` telah direplay secara deterministik dan dicatat pada [`04_EVENT_LEVEL_REAL_INFERENCE_LEDGER.csv`](file:///d:/opt/pimes/audit/M901_M1200_END_TO_END_BLIND_TEST_REPLAY/04_EVENT_LEVEL_REAL_INFERENCE_LEDGER.csv).

## G. APAKAH SELURUH TP/FP/FN/TN BERASAL DARI INFERENSI NYATA?
- **YA, SELURUHNYA REAL REPLAY**. Seluruh keputusan inferensi biner Stage 1, lokalisasi Stage 2, dan prakiraan Stage 3 dihasilkan langsung dari inferensi model beku tanpa asumsi sintetis.

## H. APAKAH ADA DATA LEAKAGE?
- **TIDAK ADA DATA LEAKAGE (0.0s LOOKAHEAD)**.

## I. APAKAH M4 MEMILIKI SKILL YANG CUKUP UNTUK EXPERT ADVISORY?
- **YA, KHUSUS UNTUK INTERNAL PAKAR**. $M_w 4.0	ext{–}4.4$ memiliki $POD = 28.07\%$, $FAR = 35.14\%$ ($54.17\%$ pada near-field $D \le 50	ext{ km}$), sangat berguna untuk *Expert Advisory*, tetapi dilarang untuk *Public Warning*.

## J. APAKAH M5 TETAP MERUPAKAN BASELINE TERBAIK?
- **YA, SANGAT SUPERIOR**. $M_w \ge 5.0$ menghasilkan $CSI = 0.7434	ext{–}0.8214$, $POD = 88.46\%$, dan median spatial error $39.5	ext{ km}$.

## K. APAKAH SISTEM BOLEH TETAP STATE_3E?
- **YA, STATE_3E DIKONFIRMASI AKTIF**. Sistem diotorisasi penuh untuk operasional bayangan pakar (*Expert-Only Shadow Warning*).

## L. APAKAH ADA DASAR EVIDENSI UNTUK MEMBUKA BLOCKER BERIKUTNYA?
- **BLOCKER PUBLIC WARNING TETAP HARUS DIKUNCI (0 BYTES)**. Pembukaan gerbang publik hanya boleh dilakukan setelah pengujian bayangan prospektif *real-time* berjalan stabil.
