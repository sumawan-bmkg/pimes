"""
Safety Invariants Test Suite for PIMES Command Center V3.4 (STATE_3E MAGNITUDE FRONTIER)
"""

import pytest
from fastapi.testclient import TestClient
from app import app, PRODUCTION_SYSTEM_STATUS, AUTHORITATIVE_STATIONS_24, PLANNED_STATIONS_FORBIDDEN

client = TestClient(app)

def test_system_overview_state_3e():
    response = client.get("/api/v1/system/overview")
    assert response.status_code == 200
    data = response.json()
    assert data["system"]["release_state"] == "STATE_3E"
    assert data["system"]["public_egress_status"] == "HARD_BLOCKED_0_BYTES"
    assert data["system"]["raw_catalog_total_events"] == 1817
    assert data["system"]["m40_events_total"] == 1642
    assert data["system"]["evaluated_mature_target_events_m55"] == 52

def test_frontier_cohorts_endpoint():
    response = client.get("/api/v1/frontier/cohorts")
    assert response.status_code == 200
    data = response.json()
    assert len(data["cohorts"]) == 6
    assert data["total_raw_catalog"] == 1817
    assert "hierarchical_frontier_policy" in data

def test_frontier_scoreboard_endpoint():
    response = client.get("/api/v1/frontier/scoreboard")
    assert response.status_code == 200
    data = response.json()
    assert len(data["cumulative_thresholds"]) == 5
    m55 = next(t for t in data["cumulative_thresholds"] if t["threshold"] == "Mw >= 5.5")
    assert m55["csi"] == 0.8214
    assert m55["verdict"] == "PRIMARY_TARGET"

def test_station_admission_control():
    res_alr = client.post("/api/v1/stations/admission_test?station_code=ALR")
    assert res_alr.status_code == 200
    assert res_alr.json()["decision"] == "PASS"

    res_lbj = client.post("/api/v1/stations/admission_test?station_code=LBJ")
    assert res_lbj.status_code == 200
    assert res_lbj.json()["decision"] == "BLOCKED"

    res_rogue = client.post("/api/v1/stations/admission_test?station_code=ROGUE_XYZ")
    assert res_rogue.status_code == 200
    assert res_rogue.json()["decision"] == "BLOCKED"
