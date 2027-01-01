# -*- coding: utf-8 -*-
"""
PIMES V9.5-R Stream D: Prospective Evidence Logger V1
Generates immutable opportunity records with causal-cutoff assertions and hash chaining.
"""
import os
import sys
import hashlib
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List

sys.path.insert(0, "/opt/pimes")
from stream_d.logger.cutoff_guard import (
    assert_no_future_data,
    assert_temporal_integrity,
    assert_decision_cutoff,
    assert_ground_truth_not_visible
)
from stream_d.logger.hash_chain import compute_payload_hash, compute_row_hash
from stream_d.logger.append_only_ledger import AppendOnlyLedger

WIB = timezone(timedelta(hours=7))

class ProspectiveLogger:
    def __init__(self, ledger_csv_path: str):
        self.ledger = AppendOnlyLedger(ledger_csv_path)

    def log_inference_opportunity(self,
                                  cycle_id: str,
                                  decision_as_of: datetime,
                                  window_start: datetime,
                                  window_end: datetime,
                                  m0_dict: Dict[str, Any],
                                  oaf_dict: Dict[str, Any],
                                  network_dict: Dict[str, Any],
                                  provenance_dict: Dict[str, Any],
                                  telemetry_timestamps: List[datetime]) -> Dict[str, Any]:
        """
        Constructs and records an append-only, tamper-evident opportunity record.
        """
        # 1. Causal Cutoff Hard Enforcements
        assert_decision_cutoff(window_start, window_end, decision_as_of)
        assert_no_future_data(window_end, decision_as_of, "window_end")
        assert_temporal_integrity(telemetry_timestamps, decision_as_of)
        
        # 2. Unique Opportunity ID
        ts_str = decision_as_of.strftime("%Y%m%d-%H%M%S")
        opp_id = f"SD-{ts_str}-{cycle_id[-6:]}"
        
        # 3. Payload Assembly (Zero GT fields)
        payload = {
            "opportunity_id": opp_id,
            "cycle_id": cycle_id,
            "decision_as_of": decision_as_of.isoformat(),
            "decision_timezone": "Asia/Jakarta",
            "decision_window_start": window_start.isoformat(),
            "decision_window_end": window_end.isoformat(),
            
            # M0 Baseline
            "m0_state": m0_dict.get("state", "NORMAL_MONITORING"),
            "m0_P_fused": float(m0_dict.get("P_fused", 0.0)),
            "m0_P_peak": float(m0_dict.get("P_peak", 0.0)),
            "m0_station_count": int(m0_dict.get("station_count", 0)),
            
            # OAF Shadow
            "oaf_E_spatial": float(oaf_dict.get("E_spatial", 0.0)),
            "oaf_O_observability": float(oaf_dict.get("O_observability", 0.0)),
            "oaf_U_uncertainty": float(oaf_dict.get("U_uncertainty", 0.0)),
            "oaf_N_active": int(oaf_dict.get("N_active", 13)),
            "oaf_N_raw_available": int(oaf_dict.get("N_raw_available", 0)),
            "oaf_N_preprocessed_valid": int(oaf_dict.get("N_preprocessed_valid", 0)),
            "oaf_N_STLAF_valid": int(oaf_dict.get("N_STLAF_valid", 0)),
            "oaf_N_evidence_valid": int(oaf_dict.get("N_evidence_valid", 0)),
            "oaf_N_kernel_nonzero": int(oaf_dict.get("N_kernel_nonzero", 0)),
            "oaf_N_eff": float(oaf_dict.get("N_eff", 0.0)),
            
            # Dual-Layer Categories
            "evidence_state": oaf_dict.get("evidence_state", "LOW_EVIDENCE"),
            "confidence_context": oaf_dict.get("confidence_context", "LOW_CONFIDENCE"),
            
            # Network IDs
            "station_ids_valid": ",".join(network_dict.get("valid_stations", [])),
            "station_ids_kernel_nonzero": ",".join(network_dict.get("kernel_stations", [])),
            
            # Cryptographic Provenance
            "laws_sha256": provenance_dict.get("laws_sha256", ""),
            "stlaf_sha256": provenance_dict.get("stlaf_sha256", ""),
            "priors_sha256": provenance_dict.get("priors_sha256", ""),
            "stations_registry_sha256": provenance_dict.get("stations_registry_sha256", ""),
            
            # Ground Truth strictly NULL initially
            "ground_truth_status": None,
            "ground_truth_event_id": None,
            "ground_truth_as_of": None,
            "ground_truth_magnitude": None,
            "ground_truth_lat": None,
            "ground_truth_lon": None,
            "ground_truth_depth": None,
            "ground_truth_distance": None,
            "lead_time": None
        }
        
        # 4. Assert GT Isolation
        assert_ground_truth_not_visible(payload, phase="decision")
        
        # 5. Append to Ledger
        row_hash = self.ledger.append_record(payload)
        payload["row_hash"] = row_hash
        return payload
