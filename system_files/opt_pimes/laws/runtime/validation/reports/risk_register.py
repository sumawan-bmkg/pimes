"""
ERB Risk Register — classify all project risks, severity, likelihood.
"""
import os, json, datetime
ERB_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "reports"))
BURNIN = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "burnin"))
REPORT_PATH = os.path.join(ERB_DIR, "RISK_REGISTER.md")
RUNTIME = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
EVIDENCE_PATH = os.path.join(ERB_DIR, "ERB_EVIDENCE.json")

with open(EVIDENCE_PATH) as f: ev = json.load(f)
csv_info = ev.get("sources", {}).get("burnin_csv", {})
cycle_count = csv_info.get("lines", 0)

RISKS = [
    {"id": "R001", "cat": "Operational", "risk": "VM restart kills burn-in process",
     "severity": "Medium", "likelihood": "Medium", "impact": "Burn-in needs manual restart",
     "mitigation": "Auto-restart mechanism in production environment"},
    {"id": "R002", "cat": "Scientific", "risk": "Scientific equivalence not validated on production data",
     "severity": "High", "likelihood": "High", "impact": "Cannot guarantee operational accuracy",
     "mitigation": "Run shadow mode comparison with legacy pipeline"},
    {"id": "R003", "cat": "Infrastructure", "risk": "VPN required for SSH access",
     "severity": "Low", "likelihood": "Low", "impact": "Cannot monitor when VPN is down",
     "mitigation": "Production system will have direct access"},
    {"id": "R004", "cat": "Software", "risk": "Windows cp1252 encoding on output",
     "severity": "Low", "likelihood": "Low", "impact": "Unicode chars corrupted in logs",
     "mitigation": "Use ASCII only; implemented in v4"},
    {"id": "R005", "cat": "Operational", "risk": "Single instance only (no HA)",
     "severity": "Medium", "likelihood": "High", "impact": "No failover if process crashes",
     "mitigation": "Watchdog process or systemd service"},
    {"id": "R006", "cat": "Data Quality", "risk": "Station data gaps or corrupt CSV files",
     "severity": "Medium", "likelihood": "Low", "impact": "Pipeline crash or invalid results",
     "mitigation": "Data validation stage catches missing files"},
    {"id": "R007", "cat": "Scientific", "risk": "Tensor RMSE drift above threshold",
     "severity": "High", "likelihood": "Low", "impact": "Scientific drift in predictions",
     "mitigation": "Monitor via Scientific Drift Report; alert on > 1e-6 RMSE"},
    {"id": "R008", "cat": "Security", "risk": "SSH password in scripts",
     "severity": "High", "likelihood": "Low", "impact": "Credential exposure in code",
     "mitigation": "Use SSH keys in production; remove from scripts"},
    {"id": "R009", "cat": "Monitoring", "risk": "No alerting mechanism for pipeline failures",
     "severity": "Medium", "likelihood": "High", "impact": "Failures go unnoticed",
     "mitigation": "Implement notification system for production"},
    {"id": "R010", "cat": "Operational", "risk": "Burn-in not yet complete (24h)",
     "severity": "Medium", "likelihood": "Certain",
     "impact": "Operational stability not fully validated",
     "mitigation": "Complete burn-in before RC2 consideration"},
]

with open(REPORT_PATH, "w") as f:
    f.write("# RISK REGISTER\n\n")
    f.write("**Generated:** %s\n" % datetime.datetime.now(datetime.timezone.utc).isoformat())
    f.write("**Burn-in Cycles:** %d\n\n" % cycle_count)
    f.write("| ID | Category | Risk | Severity | Likelihood | Mitigation |\n")
    f.write("|----|----------|------|----------|------------|------------|\n")
    for r in RISKS:
        f.write("| %s | %s | %s | %s | %s | %s |\n" % (
            r["id"], r["cat"], r["risk"], r["severity"], r["likelihood"], r["mitigation"]))

    high = sum(1 for r in RISKS if r["severity"] == "High")
    med = sum(1 for r in RISKS if r["severity"] == "Medium")
    low = sum(1 for r in RISKS if r["severity"] == "Low")
    f.write("\n**Summary:** %d High, %d Medium, %d Low\n" % (high, med, low))

print("[ERB] Risk Register -> %s" % REPORT_PATH)
