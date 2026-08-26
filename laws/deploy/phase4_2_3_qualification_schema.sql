-- PHASE 4.2.3 — QUALIFICATION CLOCK (additive, idempotent)
-- Executable 72-hour qualification governance gate.
-- READ-ONLY w.r.t. telemetry: creates new table only. No ALTER on telemetry.

CREATE TABLE IF NOT EXISTS phase4_qualification_clock (
    id SERIAL PRIMARY KEY,
    clock_type VARCHAR(32) NOT NULL DEFAULT 'ENGINEERING',
    prospective_start_utc TIMESTAMPTZ NOT NULL,
    qualification_duration_hours INTEGER NOT NULL DEFAULT 72,
    qualification_deadline_utc TIMESTAMPTZ NOT NULL,
    qualification_state VARCHAR(32) NOT NULL DEFAULT 'QUALIFICATION_RUNNING',
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at_utc TIMESTAMPTZ,
    evaluated_at_utc TIMESTAMPTZ,
    evaluator_version VARCHAR(64) NOT NULL DEFAULT 'phase4.2.3.v1',
    source_hash VARCHAR(128),
    governance_note TEXT,
    CONSTRAINT chk_qual_duration CHECK (qualification_duration_hours = 72),
    CONSTRAINT chk_qual_state CHECK (
        qualification_state IN (
            'QUALIFICATION_RUNNING',
            'QUALIFICATION_COMPLETE',
            'QUALIFICATION_INVALID'
        )
    )
);

-- Only ONE active qualification clock row.
CREATE UNIQUE INDEX IF NOT EXISTS uq_qualification_clock_singleton
    ON phase4_qualification_clock ((qualification_state != 'QUALIFICATION_COMPLETE'))
    WHERE qualification_state != 'QUALIFICATION_COMPLETE';

-- Immutability: cannot modify core clock fields after initialization.
CREATE OR REPLACE FUNCTION trg_protect_qualification_clock()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'UPDATE' THEN
        IF NEW.prospective_start_utc IS DISTINCT FROM OLD.prospective_start_utc
           OR NEW.qualification_duration_hours IS DISTINCT FROM OLD.qualification_duration_hours
           OR NEW.qualification_deadline_utc IS DISTINCT FROM OLD.qualification_deadline_utc THEN
            RAISE EXCEPTION 'qualification clock core fields are immutable';
        END IF;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_protect_qualification_clock ON phase4_qualification_clock;
CREATE TRIGGER trg_protect_qualification_clock
    BEFORE UPDATE ON phase4_qualification_clock
    FOR EACH ROW EXECUTE FUNCTION trg_protect_qualification_clock();
