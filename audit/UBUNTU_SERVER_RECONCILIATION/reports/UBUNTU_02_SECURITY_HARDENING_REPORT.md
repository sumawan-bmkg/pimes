# UBUNTU 24.04 LTS SECURITY & HARDENING AUDIT
================================================================================
Target Server : bmkg@10.20.229.43
OS Target     : Ubuntu 24.04.4 LTS (Linux 6.17.0-35-generic x86_64)
Status        : LEVEL 4 CONTROLLED PILOT QUALIFIED | HARD-DISABLED PUBLIC EGRESS
================================================================================

1. Sandbox Systemd: ProtectSystem=full, ProtectHome=read-only, PrivateTmp=true.
2. Firewall Egress: TCP 80/443 outbound blocked, only LAN 10.20.0.0/16 allowed for EOC Desk.
3. Checkpoint Lock: best_epoch24.pt SHA256 44d96367b36b2af835eb85041991269ea2a09145b83e0ae4c1531d56b580a938.
4. Continuous Monitoring: journalctl -u pimes-v95.service -u pimes-shadow.service -f.
