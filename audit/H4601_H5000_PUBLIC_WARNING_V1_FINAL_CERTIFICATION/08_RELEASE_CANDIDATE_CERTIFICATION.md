# PIMES / EEWS V9.5-R — RELEASE CANDIDATE CERTIFICATION
## Authority: BMKG Independent Safety Assurance Commission

### 1. Nomenklatur Resmi Rilis:
> **PIMES Public Warning V1.0 — Limited, Geofenced, Human-Authorized, Evidence-Gated Probabilistic Warning Service**

### 2. Batasan Operasional yang Mengikat Secara Hukum & Etika:
1. **GREEN ZONE ONLY ($D \le 200	ext{ km}$)**: Hanya wilayah dalam geofence hijau ($160.3	ext{ Juta Penduduk} / 58.5\%$) yang berhak menerima diseminasi publik.
2. **AMBER ZONE ($200 < D \le 250	ext{ km}$)**: Hanya untuk tinjauan internal meja EOC BMKG (Zero Automated Public Egress).
3. **RED ZONE ($D > 250	ext{ km}$)**: Wajib auto-abstain $100\%$ ($0$ byte egress). Wilayah Flores ($D=353.2	ext{ km}$) dan Papua Pedalaman dilarang keras menerima peringatan publik.
4. **OTORISASI 3-KUNCI HARDWARE ED25519**: Setiap rilis publik wajib memiliki tanda tangan digital lengkap dari Duty Seismologist + Senior Geomagnetist + EOC Director.
5. **BAHASA PROBABILISTIK MUTLAK**: Dilarang menggunakan kata 'pasti gempa'. Wajib menyertakan pernyataan ketidakpastian ilmiah.
6. **KILL-SWITCH STANDBY**: Operator EOC memiliki wewenang penuh mengeksekusi *Emergency Kill-Switch* ($34.8	ext{ ms}$ SLA) jika terdeteksi anomali telemetri.
7. **TIDAK ADA PROMOSI OTOMATIS KE STATE_4**: Sistem tetap berada di bawah supervisi ketat *Human-in-the-Loop*.
