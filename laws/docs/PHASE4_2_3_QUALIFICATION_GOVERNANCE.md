# PHASE 4.2.3 — QUALIFICATION GOVERNANCE

## Purpose

Membuat 72-hour qualification clock **executable** dan **auditable**.

Sebelum Phase 4.2.3, "72h qualification" hanyalah konsep governance pada dokumentasi.
Tidak ada kode yang menghitung deadline, tidak ada state yang disimpan, tidak ada gate.

Phase 4.2.3 menambahkan:

1. Tabel `phase4_qualification_clock` (additive, tamper-evident)
2. Fungsi canonical `calculate_qualification_deadline(start_utc)`
3. Evaluator `evaluate_qualification_clock(now_utc)`
4. Read-only audit + acceptance gate 12 item
5. systemd timer evaluasi tiap 15 menit

## Tiga State Terpisah

```
A. ENGINEERING CLOCK
   prospective_start_utc        = 2026-08-15T11:12:56.747677+07 WIB
   (dari phase4_prospective_clock — TIDAK diubah, TIDAK di-reset)

B. QUALIFICATION STATE
   QUALIFICATION_RUNNING
   QUALIFICATION_COMPLETE
   QUALIFICATION_INVALID

C. SCIENTIFIC STATE
   T0_SCIENTIFIC_NOT_SET
   T0_SCIENTIFIC_SET_BY_HUMAN_GOVERNANCE
```

**Kunci:** QUALIFICATION_COMPLETE TIDAK PERNAH menetapkan T0_SCIENTIFIC.
Transition hanya:

```
QUALIFICATION_RUNNING → QUALIFICATION_COMPLETE
```

Setelah COMPLETE, sistem memasuki `READY_FOR_HUMAN_GOVERNANCE` —
bukan T0 aktif.

## Clock Rules

- Sumber: `prospective_start_utc` dari DB (bukan systemd, bukan file, bukan boot time)
- Durasi: **72 jam EXACTLY**
- Deadline: `qualification_deadline_utc = prospective_start_utc + timedelta(hours=72)`
- Internal: UTC. Display: timezone server (WIB +07)
- **JANGAN hardcode timezone offset.** +08 adalah error dari laporan lama.

## Tabel `phase4_qualification_clock`

| Kolom | Tipe | Catatan |
|---|---|---|
| id | SERIAL PK | |
| clock_type | VARCHAR(32) | ENGINEERING |
| prospective_start_utc | TIMESTAMPTZ | dari phase4_prospective_clock |
| qualification_duration_hours | INTEGER | CHECK = 72 |
| qualification_deadline_utc | TIMESTAMPTZ | start + 72h |
| qualification_state | VARCHAR(32) | RUNNING/COMPLETE/INVALID |
| created_at_utc | TIMESTAMPTZ | |
| completed_at_utc | TIMESTAMPTZ | NULL sampai selesai |
| evaluated_at_utc | TIMESTAMPTZ | update saat evaluasi |
| evaluator_version | VARCHAR(64) | phase4.2.3.v1 |
| source_hash | VARCHAR(128) | SHA256 parameter clock |
| governance_note | TEXT | catatan |

**Immutability trigger:** `trg_protect_qualification_clock`
- Memblokir UPDATE terhadap: `prospective_start_utc`, `qualification_duration_hours`, `qualification_deadline_utc`
- Koreksi hanya via append record governance, bukan overwrite

**Unique singleton:** hanya SATU active clock (yang belum COMPLETE)

## Evaluator

```
evaluate_qualification_clock(now_utc, start_utc, deadline_utc)
  now < start      → QUALIFICATION_INVALID
  now < deadline   → QUALIFICATION_RUNNING
  else             → QUALIFICATION_COMPLETE
```

Output: state, start, deadline, elapsed_seconds, remaining_seconds, evaluated_at

## Continuity vs Elapsed

Dua konsep terpisah:

```
TIME_ELAPSED     = 72h wall clock berlalu (qualification_state)
DATA_CONTINUITY  = bukti kontinuitas telemetry (gap, count, hash)
```

`QUALIFICATION_COMPLETE + DATA_CONTINUITY=FAIL` → masih mungkin, dan ditandai jelas.

## Human Governance Handoff

```
QUALIFICATION_COMPLETE
  AND DATA_CONTINUITY != FAIL
  AND HASH_CHAIN = PASS
  AND PUBLIC_WARNING = DISABLED
        ↓
READY_FOR_HUMAN_GOVERNANCE
        ↓
HUMAN DECISION (wajib)
  APPROVE_T0_SCIENTIFIC
  REJECT_T0_SCIENTIFIC
  EXTEND_QUALIFICATION
```

## Anti-Auto-Transition

Kode qualification module TIDAK mengandung:
- `set_t0`
- `T0_SCIENTIFIC =`
- `activate_scientific`
- `publish_alert`
- `issue_warning`
- `auto_transition`

Scan otomatis pada Gate Q10. Hasil wajib: `ABSENT`.

## Deployment

```bash
sudo bash /opt/pimes/laws/deploy/phase4_2_3_deploy.sh
```

Urutan: preflight → snapshot → verifikasi clock → migration (transaction) →
unit tests → read-only audit → acceptance gate → systemd units → timer →
verifikasi daemon + T0 + warning → report.

## Verifikasi Post-Deployment

```bash
systemctl status pimes-phase4-shadow.service
systemctl status pimes-phase4-qualification.timer
systemctl list-timers | grep phase4
psql -d phase4_telemetry -c \
  "SELECT prospective_start_utc, qualification_deadline_utc, qualification_state, evaluated_at_utc \
   FROM phase4_qualification_clock;"
```

## Files

```
deploy/
  phase4_2_3_qualification_schema.sql
  phase4_2_3_migrate.py
  phase4_2_3_deploy.sh
  systemd/pimes-phase4-qualification.service
  systemd/pimes-phase4-qualification.timer
audit/
  phase4_2_3_qualification_audit.py
phase4_deployment/
  phase4_2_3_qualification_clock.py
phase4_deployment/tests/
  test_phase4_2_3_qualification_clock.py
validation/
  phase4_2_3_acceptance_gate.py
docs/
  PHASE4_2_3_QUALIFICATION_GOVERNANCE.md
```
