# PIMES / EEWS V9.5-R — 13 EMERGENCY ROLLBACK & KILL-SWITCH PROCEDURE

## 1. Prosedur Darurat Penghentian Total (Immediate Kill-Switch)
Jika terdeteksi anomali integritas, kebocoran data, atau modifikasi liar:
```bash
# 1. Hentikan seluruh service otomatisasi seketika
sudo systemctl stop pimes-daily-cycle.timer pimes-daily-cycle.service pimes-inference.timer shadow-v95.timer

# 2. Putuskan akses diseminasi
sudo systemctl stop pimes-phase4-shadow.service pocc-collector.service

# 3. Kunci firewall lokal (Isolasi Mutlak)
sudo iptables -F OUTPUT
sudo iptables -A OUTPUT -d 127.0.0.1 -j ACCEPT
sudo iptables -A OUTPUT -j DROP
```

## 2. Prosedur Pemulihan Status Aman (Safe Rollback to STATE_3E)
```bash
# Kembalikan konfigurasi ke checkpoint dasar terverifikasi
cp /opt/pimes/laws/checkpoints/optA/best_epoch24.pt.bak /opt/pimes/laws/checkpoints/optA/best_epoch24.pt
sha256sum /opt/pimes/laws/checkpoints/optA/best_epoch24.pt
# Pastikan menghasilkan: 44d96367b36b2af835eb85041991269ea2a09145b83e0ae4c1531d56b580a938
```
