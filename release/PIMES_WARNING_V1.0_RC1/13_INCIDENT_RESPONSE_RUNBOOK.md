# INCIDENT RESPONSE RUNBOOK
================================================================================
PROSEDUR DARURAT KEGAGALAN SISTEM:
1. Anomali Telemetri Palsu / False Spike:
   - Sistem otomatis masuk ke STATE 8 (Fail Closed).
   - Eksekusi Kill Switch B (/opt/pimes/services/kill_switch.py --mode egress_disable).
2. Kegagalan Database Ledger:
   - Pipeline otomatis memblokir inferensi baru hingga integritas ledger terverifikasi.
3. Eskalasi Insiden:
   - Hubungi On-Call Duty Geophysicist & Lead Systems Engineer dalam 15 menit.
