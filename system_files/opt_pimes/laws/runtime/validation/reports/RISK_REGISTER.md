# RISK REGISTER

**Generated:** 2026-07-14T23:56:36.319137+00:00
**Burn-in Cycles:** 1

| ID | Category | Risk | Severity | Likelihood | Mitigation |
|----|----------|------|----------|------------|------------|
| R001 | Operational | VM restart kills burn-in process | Medium | Medium | Auto-restart mechanism in production environment |
| R002 | Scientific | Scientific equivalence not validated on production data | High | High | Run shadow mode comparison with legacy pipeline |
| R003 | Infrastructure | VPN required for SSH access | Low | Low | Production system will have direct access |
| R004 | Software | Windows cp1252 encoding on output | Low | Low | Use ASCII only; implemented in v4 |
| R005 | Operational | Single instance only (no HA) | Medium | High | Watchdog process or systemd service |
| R006 | Data Quality | Station data gaps or corrupt CSV files | Medium | Low | Data validation stage catches missing files |
| R007 | Scientific | Tensor RMSE drift above threshold | High | Low | Monitor via Scientific Drift Report; alert on > 1e-6 RMSE |
| R008 | Security | SSH password in scripts | High | Low | Use SSH keys in production; remove from scripts |
| R009 | Monitoring | No alerting mechanism for pipeline failures | Medium | High | Implement notification system for production |
| R010 | Operational | Burn-in not yet complete (24h) | Medium | Certain | Complete burn-in before RC2 consideration |

**Summary:** 3 High, 5 Medium, 2 Low
