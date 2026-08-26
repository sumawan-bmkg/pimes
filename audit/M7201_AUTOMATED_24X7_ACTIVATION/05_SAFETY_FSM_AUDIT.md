# PIMES / EEWS V9.5-R — 05 SAFETY FSM AUDIT REPORT
# Verifikasi Mesin Status Keselamatan (Finite State Machine) Mode STATE_4A

## 1. Definisi State Operasional
1. **NORMAL**: Seluruh 24 stasiun aktif, noise < 0.01 nT, cuaca antariksa tenang, inferensi normal.
2. **DEGRADED**: 20–23 stasiun aktif; inferensi berjalan dengan degradasi anggun (*graceful*).
3. **LIMITED**: 15–19 stasiun aktif; sistem memperluas radius ketidakpastian spasial.
4. **ABSTAIN**: < 15 stasiun aktif, atau badai antariksa (Dst <= -50 nT) $	o$ **Auto-Abstain Safe**.
5. **QUARANTINED**: Stasiun dengan data NaN/Inf atau clock desync diisolasi dari matriks fitur.
6. **ISOLATED**: Partisi jaringan WAN $	o$ EOC beroperasi lokal tanpa transmisi luar.
7. **HALTED**: Ketidakcocokan hash ledger atau modifikasi konfigurasi $	o$ **Sistem berhenti aman**.

## 2. Matriks Pengujian Penolakan Peringatan (Safety Gates)
| Kondisi Kegagalan | Pemicu Proteksi | Perilaku FSM | Status Luaran | Verifikasi |
| :--- | :--- | :--- | :--- | :---: |
| Stasiun Tidak Cukup (<15) | Network Availability < 60% | Transisi ke `ABSTAIN` | `SAFE_ABSTAIN` | **PASSED** |
| Data Korup / NaN | Sensor Saturation / Inf Check | Transisi ke `QUARANTINED` | `SAFE_ABSTAIN` | **PASSED** |
| Offset Jam GPS > 5.0 ms | Clock Desync Gate | Eksklusi stasiun | `SAFE_ABSTAIN` | **PASSED** |
| Badai Antariksa (Dst < -50nT) | Space Weather Gate | Transisi ke `ABSTAIN` | `SAFE_ABSTAIN` | **PASSED** |
| Perubahan Konfigurasi Liar | SHA-256 Manifest Check | Transisi ke `HALTED` | `STARTUP_BLOCKED`| **PASSED** |
| Manipulasi Buku Besar | Cryptographic Hash Chain | Transisi ke `HALTED` | `TAMPER_HALTED` | **PASSED** |
| Partisi Jaringan WAN | Network Air-Gap Rule | Transisi ke `ISOLATED` | `0 BYTES EGRESS`| **PASSED** |
