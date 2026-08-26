# RELEASE ROLLBACK & EMERGENCY DOWNGRADE RUNBOOK
================================================================================
PROSEDUR ROLLBACK KE STAGE SEBELUMNYA:
1. Pemicu Rollback: Terjadi False Alarm pada wilayah terverifikasi tenang, anomali model crash, atau kegagalan kill switch.
2. Langkah Eksekusi:
   a. systemctl stop pimes-warning.service
   b. ln -sfn /opt/pimes/releases/PIMES_V9.4_STABLE /opt/pimes/runtime/active
   c. systemctl start pimes-warning.service
3. Verifikasi: Periksa status ledger dan pastikan tidak ada data yang corrupt.
