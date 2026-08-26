-- ================================================================
-- PHASE 4.2 — DATA CLASS CORRECTION
-- ================================================================
-- The 2018-01 SCN/YOG/SBG records are from the 100-record SQLite
-- bootstrap test, NOT real BMKG inference. They were misclassified
-- by the broad WHERE station IN (...) backfill.
--
-- Correction: reclassify all records with T_obs < 2026-01-01 as
-- BOOTSTRAP (they predate live feed by 8 years).
-- ================================================================

BEGIN;

-- Drop immutability trigger for correction
DROP TRIGGER IF EXISTS trg_immutable_telemetry ON phase4_inference_telemetry;

-- Reclassify 2018 test records as BOOTSTRAP
UPDATE phase4_inference_telemetry
SET data_class = 'BOOTSTRAP'
WHERE observation_time_utc < '2026-01-01'
  AND data_class = 'LIVE_BMKG';

-- Recreate immutability trigger
CREATE TRIGGER trg_immutable_telemetry
    BEFORE UPDATE OR DELETE ON phase4_inference_telemetry
    FOR EACH ROW
    EXECUTE FUNCTION fn_prevent_telemetry_modification();

COMMIT;
