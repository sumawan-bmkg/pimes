# 5-TIER INDEPENDENT KILL SWITCH RUNBOOK
================================================================================
1. KILL_SWITCH_A (Application Stop) : systemctl stop pimes-warning.service
2. KILL_SWITCH_B (Egress Disable)    : iptables -A OUTPUT -p tcp --dport 443 -j DROP
3. KILL_SWITCH_C (Network Deny)      : ufw deny out to any
4. KILL_SWITCH_D (API Revocation)    : redis-cli set PIMES_AUTH_TOKEN_REVOKED true
5. KILL_SWITCH_E (Quarantine Mode)   : touch /opt/pimes/runtime/EMERGENCY_LOCKDOWN

Verifikasi Waktu Propagasi: < 45 milidetik.
