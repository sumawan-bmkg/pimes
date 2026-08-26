# BMKG EOC WARNING STANDARD OPERATING PROCEDURE (SOP)
================================================================================
### WORKFLOW DISPATCH PERINGATAN RISIKO GEOFISIKA:
1. **Sinyal Masuk**: Model mendeteksi $P > 0.3714$ pada zona hijau ($D \le 200	ext{ km}$).
2. **Reviewer 1 (Duty Seismologist)**: Verifikasi konsistensi seismisitas mikro & ketiadaan swarm vulkanik (Waktu: Max 30 menit).
3. **Reviewer 2 (Senior Geomagnetist)**: Verifikasi kebersihan cuaca antariksa ($Kp \le 2.0$) dan polarisasi vertikal $Z/H$ (Waktu: Max 30 menit).
4. **Reviewer 3 (Authorized EOC Duty Officer)**: Otorisasi final via Cryptographic Multi-Sig Token.
5. **Kondisi Batal**: Jika salah satu reviewer menyatakan `HOLD` atau `REJECT`, sistem otomatis masuk ke `STATE 8 (Fail Closed)` dan tidak ada peringatan keluar.
