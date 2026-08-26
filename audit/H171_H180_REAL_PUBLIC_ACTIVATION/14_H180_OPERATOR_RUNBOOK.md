# PIMES PUBLIC PILOT OPERATOR RUNBOOK
================================================================================
1. Operator memantau dashboard EOC (`http://10.20.229.43:8080/eoc`).
2. Jika terdeteksi anomali di Zona Green (D_ACTIVE <= 200km):
   - Seismolog memeriksa tektonik & hiposenter.
   - Geomagnetis memeriksa spektrum ULF PC3 & rasio Z/H.
   - Keduanya menandatangani alert via token kriptografis.
   - Direktur EOC memverifikasi dan menandatangani otorisasi rilis.
3. Pesan diseminasi diarahkan ke gateway publik satu arah (Stage 4 Canary).
