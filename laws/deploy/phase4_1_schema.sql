
-- ================================================================
-- PHASE 4 — POSTGRESQL TELEMETRY SCHEMA (PRODUCTION)
-- ================================================================
-- SQLite: LOCAL / TEST / FORENSIC ONLY
-- PostgreSQL: PRODUCTION ONLY
-- ================================================================

-- Schema version tracking
CREATE TABLE IF NOT EXISTS phase4_schema_version (
    version INTEGER PRIMARY KEY,
    description TEXT NOT NULL,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 1. Immutable Inference Telemetry (Tamper-Evident Hash Chain)
CREATE TABLE IF NOT EXISTS phase4_inference_telemetry (
    id BIGSERIAL PRIMARY KEY,
    observation_time_utc TIMESTAMPTZ NOT NULL,
    inference_time_utc TIMESTAMPTZ NOT NULL,
    ingestion_time_utc TIMESTAMPTZ NOT NULL,
    station VARCHAR(8) NOT NULL,
    model_version VARCHAR(64) NOT NULL,
    model_sha256 VARCHAR(64) NOT NULL,
    preprocessing_version VARCHAR(64) NOT NULL,
    preprocessing_sha256 VARCHAR(64) NOT NULL,
    input_quality VARCHAR(16) NOT NULL,
    sample_count INTEGER NOT NULL,
    sampling_rate REAL NOT NULL,
    missing_fraction REAL NOT NULL,
    laws_probability REAL NOT NULL,
    laws_level SMALLINT NOT NULL CHECK (laws_level IN (0, 1, 2, 3)),
    stlaf_active_station_count SMALLINT NOT NULL,
    stlaf_active_stations TEXT NOT NULL,
    stlaf_state VARCHAR(32) NOT NULL,
    kp REAL NOT NULL,
    dst REAL NOT NULL,
    storm_status VARCHAR(16) NOT NULL,
    network_status VARCHAR(16) NOT NULL,
    model_state VARCHAR(32) NOT NULL,
    warning_state VARCHAR(32) NOT NULL,
    operational_eligibility VARCHAR(32) NOT NULL,
    failure_code VARCHAR(64) NOT NULL DEFAULT 'NONE',
    latency_ms REAL NOT NULL,
    public_warning_state VARCHAR(16) NOT NULL DEFAULT 'DISABLED',
    previous_hash VARCHAR(64) NOT NULL,
    record_hash VARCHAR(64) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_public_warning_hard_disabled CHECK (public_warning_state = 'DISABLED')
);

-- Immutability enforcement: NO UPDATE, NO DELETE on telemetry rows
-- (Implemented via PostgreSQL REVOKE or trigger in production)

CREATE INDEX IF NOT EXISTS idx_telemetry_obs_time ON phase4_inference_telemetry (observation_time_utc);
CREATE INDEX IF NOT EXISTS idx_telemetry_station ON phase4_inference_telemetry (station);
CREATE INDEX IF NOT EXISTS idx_telemetry_record_hash ON phase4_inference_telemetry (record_hash);
CREATE INDEX IF NOT EXISTS idx_telemetry_warning_state ON phase4_inference_telemetry (warning_state);

-- 2. Station Health
CREATE TABLE IF NOT EXISTS phase4_station_health (
    id BIGSERIAL PRIMARY KEY,
    timestamp_utc TIMESTAMPTZ NOT NULL,
    station VARCHAR(8) NOT NULL,
    online BOOLEAN NOT NULL,
    data_available BOOLEAN NOT NULL,
    data_quality VARCHAR(16) NOT NULL,
    last_sample_utc TIMESTAMPTZ NOT NULL,
    latency_ms REAL NOT NULL,
    missing_fraction REAL NOT NULL,
    failure_code VARCHAR(64) NOT NULL DEFAULT 'NONE',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. System Health
CREATE TABLE IF NOT EXISTS phase4_system_health (
    id BIGSERIAL PRIMARY KEY,
    timestamp_utc TIMESTAMPTZ NOT NULL,
    daemon_status VARCHAR(32) NOT NULL,
    model_status VARCHAR(32) NOT NULL,
    database_status VARCHAR(32) NOT NULL,
    api_status VARCHAR(32) NOT NULL,
    network_status VARCHAR(16) NOT NULL,
    last_successful_inference_utc TIMESTAMPTZ,
    queue_depth INTEGER NOT NULL DEFAULT 0,
    latency_ms REAL NOT NULL,
    disk_usage_pct REAL NOT NULL,
    memory_usage_pct REAL NOT NULL,
    cpu_usage_pct REAL NOT NULL,
    hash_chain_status VARCHAR(16) NOT NULL DEFAULT 'CHAIN_VALID',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. Daily Summary (materialized at end of each UTC day)
CREATE TABLE IF NOT EXISTS phase4_daily_summary (
    id BIGSERIAL PRIMARY KEY,
    date DATE UNIQUE NOT NULL,
    total_inferences BIGINT NOT NULL,
    successful_inferences BIGINT NOT NULL,
    failed_inferences BIGINT NOT NULL,
    L0_count BIGINT NOT NULL,
    L1_count BIGINT NOT NULL,
    L2_count BIGINT NOT NULL,
    L3_count BIGINT NOT NULL,
    stlaf_consensus_count BIGINT NOT NULL,
    full_network_count BIGINT NOT NULL,
    degraded_network_count BIGINT NOT NULL,
    minimum_network_count BIGINT NOT NULL,
    insufficient_network_count BIGINT NOT NULL,
    storm_suppressed_count BIGINT NOT NULL,
    data_unavailable_count BIGINT NOT NULL,
    model_failure_count BIGINT NOT NULL,
    mean_inference_latency_ms REAL,
    p95_inference_latency_ms REAL,
    mean_missing_fraction REAL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 5. Integrity Chain Audit Log
CREATE TABLE IF NOT EXISTS phase4_integrity_chain (
    id BIGSERIAL PRIMARY KEY,
    audit_timestamp TIMESTAMPTZ NOT NULL,
    total_records_verified BIGINT NOT NULL,
    chain_status VARCHAR(16) NOT NULL,
    first_record_hash VARCHAR(64),
    last_record_hash VARCHAR(64),
    broken_at_id BIGINT,
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 6. Prospective Clock
CREATE TABLE IF NOT EXISTS phase4_prospective_clock (
    id SERIAL PRIMARY KEY,
    prospective_start_utc TIMESTAMPTZ NOT NULL,
    deployment_manifest_version VARCHAR(64) NOT NULL,
    model_sha256_at_start VARCHAR(64) NOT NULL,
    initialized_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Record schema version
INSERT INTO phase4_schema_version (version, description)
VALUES (1, 'Phase 4.1 Production PostgreSQL schema - 6 tables, tamper-evident hash chain, immutability constraints')
ON CONFLICT (version) DO NOTHING;

-- ================================================================
-- IMMUTABILITY ENFORCEMENT TRIGGER
-- ================================================================
-- Prevents UPDATE and DELETE on phase4_inference_telemetry
CREATE OR REPLACE FUNCTION fn_prevent_telemetry_modification()
RETURNS TRIGGER AS $$
BEGIN
    RAISE EXCEPTION 'IMMUTABILITY VIOLATION: UPDATE/DELETE on phase4_inference_telemetry is PROHIBITED. Use append-only writes.';
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_immutable_telemetry ON phase4_inference_telemetry;
CREATE TRIGGER trg_immutable_telemetry
    BEFORE UPDATE OR DELETE ON phase4_inference_telemetry
    FOR EACH ROW
    EXECUTE FUNCTION fn_prevent_telemetry_modification();
