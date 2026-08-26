-- Additive DB migration script to upgrade to Phase 1/v2 schema.
-- Strict rule: NO DROP TABLE, NO DELETE of historical records. All actions must be additive.

CREATE TABLE IF NOT EXISTS laws_alerts (
    alert_id SERIAL PRIMARY KEY,
    event_time TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    state VARCHAR(50) NOT NULL,
    level INTEGER NOT NULL,
    activity_score DOUBLE PRECISION NOT NULL,
    calibrated_probability DOUBLE PRECISION NOT NULL,
    persistence_hours INTEGER NOT NULL,
    station_consensus INTEGER NOT NULL,
    spatial_coherence DOUBLE PRECISION NOT NULL,
    storm_status VARCHAR(50) NOT NULL,
    data_quality VARCHAR(50) NOT NULL,
    evidence_window INTEGER NOT NULL,
    model_version VARCHAR(50) NOT NULL,
    preprocessing_version VARCHAR(50) NOT NULL,
    policy_version VARCHAR(50) NOT NULL
);

CREATE TABLE IF NOT EXISTS stlaf_snapshots (
    snapshot_id SERIAL PRIMARY KEY,
    event_time TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    field_state VARCHAR(50) NOT NULL,
    regional_activity DOUBLE PRECISION NOT NULL,
    spatial_coherence DOUBLE PRECISION NOT NULL,
    temporal_persistence BOOLEAN NOT NULL,
    active_stations TEXT NOT NULL, -- JSON array of active stations
    hotspots TEXT NOT NULL,        -- JSON array of hotspots
    trajectory TEXT,
    confidence DOUBLE PRECISION NOT NULL,
    quality VARCHAR(50) NOT NULL,
    model_version VARCHAR(50) NOT NULL,
    preprocessing_version VARCHAR(50) NOT NULL
);

CREATE TABLE IF NOT EXISTS system_health (
    id SERIAL PRIMARY KEY,
    event_time TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    cpu_utilization DOUBLE PRECISION,
    memory_utilization DOUBLE PRECISION,
    disk_utilization DOUBLE PRECISION,
    station_availability DOUBLE PRECISION,
    missing_rate DOUBLE PRECISION,
    invalid_rate DOUBLE PRECISION
);
