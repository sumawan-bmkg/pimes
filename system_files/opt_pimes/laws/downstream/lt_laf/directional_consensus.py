"""
PIMES V9.5-R — Multi-Station Directional Consensus Aggregator
File: /opt/pimes/laws/downstream/lt_laf/directional_consensus.py
"""

import math
import numpy as np
from typing import List, Dict, Any

class MultiStationDirectionalConsensus:
    """
    Performs robust circular aggregation of directional conductivity anomalies
    across the active geomagnetic network.
    """
    
    def __init__(self):
        self.method_version = "CIRCULAR_CONSENSUS_V1"

    def aggregate(self, station_dca_list: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Aggregates valid station DCA directions using weighted circular statistics:
          C = sum(w_i * cos(theta_i))
          S = sum(w_i * sin(theta_i))
          theta_consensus = atan2(S, C) mod 360
          R = sqrt(C^2 + S^2) / sum(w_i)
        """
        valid_items = [
            item for item in station_dca_list 
            if item.get("quality_flag") in ["VALID", "DEGRADED"] 
            and not math.isnan(item.get("ca_direction_deg", float('nan')))
        ]
        
        n_total = len(station_dca_list)
        n_valid = len(valid_items)
        
        if n_valid == 0:
            return {
                "dca_network_direction_deg": 0.0,
                "dca_network_spread_deg": 180.0,
                "dca_resultant_length": 0.0,
                "dca_valid_stations": 0,
                "dca_total_stations": n_total,
                "dca_confidence": 0.0,
                "dca_quality": "NO_VALID_DATA",
                "method_version": self.method_version
            }
            
        # Extract angles and compute weights
        angles_rad = np.array([math.radians(item["ca_direction_deg"]) for item in valid_items])
        
        # Weights combine coherence, r2, and confidence
        weights = np.array([
            max(0.1, item.get("ca_coherence", 0.5) * item.get("ca_r2", 0.5) * item.get("ca_direction_confidence", 0.5))
            for item in valid_items
        ])
        
        sum_w = float(np.sum(weights))
        if sum_w <= 0:
            weights = np.ones(n_valid)
            sum_w = float(n_valid)
            
        # Weighted circular summation
        C = float(np.sum(weights * np.cos(angles_rad)))
        S = float(np.sum(weights * np.sin(angles_rad)))
        
        # Consensus angle via quadrant-preserving atan2
        consensus_rad = math.atan2(S, C)
        consensus_deg = float(math.degrees(consensus_rad) % 360.0)
        
        # Mean resultant length R in [0, 1]
        R = float(math.sqrt(C**2 + S**2) / sum_w)
        R = max(0.0, min(1.0, R))
        
        # Circular standard deviation: s = sqrt(2 * (1 - R))
        circ_std_rad = math.sqrt(max(0.0, 2.0 * (1.0 - R)))
        spread_deg = float(math.degrees(circ_std_rad))
        
        # Network confidence: penalized if few stations or high dispersion
        station_ratio = min(1.0, n_valid / 7.0) # saturated at 7 stations
        confidence = float(R * station_ratio)
        
        if R >= 0.70 and n_valid >= 4:
            quality = "HIGH_CONSENSUS"
        elif R >= 0.40 and n_valid >= 2:
            quality = "MODERATE_CONSENSUS"
        else:
            quality = "LOW_CONSENSUS"
            
        return {
            "dca_network_direction_deg": round(consensus_deg, 1),
            "dca_network_spread_deg": round(spread_deg, 1),
            "dca_resultant_length": round(R, 4),
            "dca_valid_stations": n_valid,
            "dca_total_stations": n_total,
            "dca_confidence": round(confidence, 4),
            "dca_quality": quality,
            "method_version": self.method_version
        }
