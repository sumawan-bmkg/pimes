# RANCANGAN PERATURAN BADAN METEOROLOGI, KLIMATOLOGI, DAN GEOFISIKA
# REPUBLIK INDONESIA
# NOMOR ... TAHUN 2026
# TENTANG
# PENYELENGGARAAN SISTEM PERINGATAN DINI PREKURSOR GEMPABUMI DAN INTEGRASI EEWS NASIONAL

## BAB I: KETENTUAN UMUM
- **Pasal 1**: Sistem Peringatan Dini Prekursor Gempa Bumi (PIMES / EEWS V9.5-R) adalah sistem resmi BMKG untuk mendeteksi anomali fisika litosfer sebelum terjadinya gempa bumi berkekuatan sedang hingga besar.
- **Pasal 2**: BMKG adalah satu-satunya lembaga pemerintah yang berwenang menyelenggarakan, memverifikasi, dan menyebarluaskan peringatan dini prekursor gempa bumi di wilayah Republik Indonesia.

## BAB II: HIERARKI PRODUK DAN PITA MAGNITUDO
- **Pasal 3**: Peringatan dini prekursor diklasifikasikan ke dalam 5 tingkatan magnitudo:
  1. *Tier 1 ($4.0 \le M_w < 4.5$)*: Expert Detection Advisory (Internal Litbang BMKG).
  2. *Tier 2 ($4.5 \le M_w < 5.0$)*: Elevated Expert Watch (Pemantauan Meja EOC).
  3. *Tier 3 ($5.0 \le M_w < 5.5$)*: Operational Warning Candidate (Kesiapsiagaan Antar-Lembaga).
  4. *Tier 4 ($5.5 \le M_w < 6.0$)*: High-Priority Warning Candidate (Target Primer Peringatan).
  5. *Tier 5 ($M_w \ge 6.0$)*: Major Event Priority (Disposisi Tertinggi Kepala BMKG).

## BAB III: TATA CARA OTORISASI DUA PIHAK (TWO-PERSON RULE)
- **Pasal 4**: Peringatan dini Tier 4 dan Tier 5 dilarang disebarluaskan secara otomatis oleh sistem kecerdasan buatan.
- **Pasal 5**: Setiap rilis peringatan wajib ditandatangani secara kriptografis oleh minimal dua pejabat berwenang (Kepala Pusat Gempabumi & Tsunami dan Deputi Bidang Geofisika atas persetujuan Kepala BMKG).

## BAB IV: SISTEM PENGAMAN DAN PEMBATALAN DARURAT (FAIL-CLOSED & KILL-SWITCH)
- **Pasal 6**: Sistem wajib dilengkapi tombol pemutus darurat (*hardware kill-switch*) dengan waktu respon pemutusan < 150 milidetik.
- **Pasal 7**: Dalam hal terjadi anomali cuaca antariksa ($Dst \le -100	ext{ nT}$), sistem wajib secara otomatis menahan seluruh peringatan (*auto-abstain*).
