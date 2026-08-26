-- ================================================================
-- PHASE 4.2 — PHASE CLASSIFICATION (AUDITABLE DATA PROVENANCE)
-- ================================================================
-- Adds data_class to phase4_inference_telemetry so migration/heartbeat/
-- qualification/live-prospective records are distinguishable.
--
--   BOOTSTRAP            -> DB migration / bootstrap test records
--   SYSTEM_HEARTBEAT     -> HRTBT engineering heartbeat
--   LIVE_BMKG            -> real BMKG H/D/Z inference (72h qualification)
--   LIVE_BMKG_PROSPECTIVE-> real BMKG inference AFTER T0_SCIENTIFIC
--
-- Also adds clock_type to phase4_prospective_clock:
--   ENGINEERING -> T0_ENGINEERING (infra live)
--   SCIENTIFIC  -> T0_SCIENTIFIC (72h qualification passed)
--
-- One-time migration. Backfills existing rows, then re-locks immutability.
-- ================================================================

BEGIN;

-- 1. Temporarily disable immutability trigger for backfill
DROP TRIGGER IF EXISTS trg_immutable_telemetry ON phase4_inference_telemetry;

-- 2. Add data_class column + CHECK constraint
ALTER TABLE phase4_inference_telemetry
    ADD COLUMN IF NOT EXISTS data_class VARCHAR(32) NOT NULL DEFAULT 'BOOTSTRAP';
ALTER TABLE phase4_inference_telemetry
    ADD CONSTRAINT chk_data_class
    CHECK (data_class IN ('BOOTSTRAP', 'SYSTEM_HEARTBEAT', 'LIVE_BMKG', 'LIVE_BMKG_PROSPECTIVE'));

-- 3. Backfill existing rows (hashes NOT recomputed — chain stays valid)
UPDATE phase4_inference_telemetry
SET data_class = 'SYSTEM_HEARTBEAT'
WHERE station = 'HRTBT' AND data_class = 'BOOTSTRAP';

UPDATE phase4_inference_telemetry
SET data_class = 'LIVE_BMKG'
WHERE station IN ('SCN', 'YOG', 'SBG') AND data_class = 'BOOTSTRAP';

-- id 1-100 (MLB 2018 bootstrap test) remain 'BOOTSTRAP' by default

-- 4. Re-enable immutability trigger
CREATE TRIGGER trg_immutable_telemetry
    BEFORE UPDATE OR DELETE ON phase4_inference_telemetry
    FOR EACH ROW
    EXECUTE FUNCTION fn_prevent_telemetry_modification();

-- 5. Prospective clock: distinguish T0_ENGINEERING vs T0_SCIENTIFIC
ALTER TABLE phase4_prospective_clock
    ADD COLUMN IF NOT EXISTS clock_type VARCHAR(16) NOT NULL DEFAULT 'ENGINEERING';
UPDATE phase4_prospective_clock
SET clock_type = 'ENGINEERING'
WHERE clock_type = 'ENGINEERING';  -- no-op; existing row is ENGINEERING

-- 6. Bump schema version
INSERT INTO phase4_schema_version (version, description)
VALUES (2, 'Phase 4.2 - data_class phase classification + clock_type T0 distinction')
ON CONFLICT (version) DO NOTHING;

COMMIT;

-- ================================================================
-- VERIFICATION QUERIES
-- ================================================================
-- SELECT data_class, COUNT(*) FROM phase4_inference_telemetry GROUP BY data_class;
-- SELECT id, clock_type FROM phase4_prospective_clock ORDER BY id;
