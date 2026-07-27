# ORR Checkpoint Report Template

## Metadata
| Field | Value |
|---|---|
| **Check #** | [4-9] |
| **Check Name** | [e.g. Operations Verification] |
| **Objective** | [One-line purpose of this checkpoint] |
| **Verification Time** | [WITA] |
| **Environment** | [Production / Staging, Host, Port] |
| **Examiner** | [Panel member] |
| **Date** | [YYYY-MM-DD] |

## Evidence Collected
- [ ] API response: `[endpoint]` → `[expected output]`
- [ ] Log snippet: `[log file]` → `[expected content]`
- [ ] Metrics: `[metric name]` = `[value]` (threshold: `[limit]`)
- [ ] Service status: `[systemctl status]` → `[active|failed]`
- [ ] Screenshot/recording: `[path]`

## Acceptance Criteria
| # | Criterion | PASS/FAIL |
|---|---|---|
| 1 | [Criterion description] | |
| 2 | [Criterion description] | |
| 3 | [Criterion description] | |

## Result
**PASS / FAIL**

## Observations
[Key findings, anomalies, deviations from expected]

## Corrective Actions
| # | Action | Owner | Deadline |
|---|---|---|---|
| | | | |

## Residual Risk
**None / Low / Medium / High**

## Decision
**Proceed to Check #[next] / Halt for corrective action**

---

## Instructions
1. Fill all metadata fields before collecting evidence.
2. For each evidence item, capture the exact command output or API response.
3. Mark each acceptance criterion PASS only if supporting evidence exists.
4. If FAIL: document root cause, assign corrective action, schedule re-verification.
5. If PASS with observations: note residual risk level.
6. At decision step: PASS → proceed to next checkpoint. FAIL → halt, fix, re-verify.
