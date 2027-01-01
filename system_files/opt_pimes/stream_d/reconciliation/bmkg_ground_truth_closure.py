# -*- coding: utf-8 -*-
"""
PIMES V9.5-R Stream D: Isolated Post-Hoc Ground Truth Closure
Executed strictly downstream from decisions to reconcile prospective opportunities with BMKG catalog.
"""
import os
import csv
import sys
from datetime import datetime
from typing import Dict, Any, List

sys.path.insert(0, "/opt/pimes")
from stream_d.logger.cutoff_guard import assert_no_future_data

class BMKGGroundTruthClosure:
    def __init__(self, closure_log_path: str):
        self.closure_log_path = closure_log_path

    def reconcile_opportunity(self, 
                              opportunity_id: str,
                              decision_as_of: datetime,
                              gt_event: Dict[str, Any],
                              closure_timestamp: datetime) -> Dict[str, Any]:
        """
        Reconciles a prospective opportunity record with post-decision Ground Truth.
        Ensures closure_timestamp > decision_as_of.
        """
        if closure_timestamp <= decision_as_of:
            raise ValueError("Ground Truth closure must occur strictly after decision_as_of")
            
        closure_record = {
            "opportunity_id": opportunity_id,
            "reconciliation_time": closure_timestamp.isoformat(),
            "decision_as_of": decision_as_of.isoformat(),
            "gt_event_id": gt_event.get("event_id"),
            "gt_magnitude": gt_event.get("magnitude"),
            "gt_latitude": gt_event.get("latitude"),
            "gt_longitude": gt_event.get("longitude"),
            "gt_depth": gt_event.get("depth"),
            "gt_distance_km": gt_event.get("distance_km"),
            "lead_time_hours": gt_event.get("lead_time_hours"),
            "match_status": gt_event.get("match_status", "MATCHED")
        }
        
        file_exists = os.path.exists(self.closure_log_path) and os.path.getsize(self.closure_log_path) > 0
        with open(self.closure_log_path, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(closure_record.keys()))
            if not file_exists:
                writer.writeheader()
            writer.writerow(closure_record)
            f.flush()
            
        return closure_record
