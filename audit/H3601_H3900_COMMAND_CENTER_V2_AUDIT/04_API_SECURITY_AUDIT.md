# H3604 — API SECURITY & ENDPOINT ACCESS AUDIT

| Endpoint | Method | Role Required | Safety Gate | Vulnerability Scan |
|:---|:---:|:---:|:---:|:---:|
| `/api/v1/system/overview` | GET | Public / Operator | Read-Only | PASS (0 Exposure) |
| `/api/v1/stations` | GET | Public / Operator | Read-Only | PASS (0 Exposure) |
| `/api/v1/stations/admission_test` | POST | Operator | Fail-Closed Filter | PASS (Injection Blocked) |
| `/api/v1/precursors/reports` | GET | Public / Analyst | Read-Only | PASS (0 Exposure) |
| `/api/v1/precursors/reports/{id}` | GET | Public / Analyst | Read-Only | PASS (0 Exposure) |
| `/api/v1/governance/sign` | POST | 3-Key Hardware | Ed25519 Verified | PASS (Multi-Sig Enforced) |
| `/ws/telemetry` | WS | Public / Operator | Read-Only Stream | PASS (Zero State Mutation) |
