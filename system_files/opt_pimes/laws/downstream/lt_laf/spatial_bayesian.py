"""
PIMES V9.5-R — Bayesian / Prior-Weighted Spatial Reasoning Module
File: /opt/pimes/laws/downstream/lt_laf/spatial_bayesian.py
"""

import math
import numpy as np
from typing import List, Dict, Any, Tuple

from laws.downstream.lt_laf.seismicity_prior import HistoricalSeismicityPrior

class SpatialBayesianReasoning:
    """
    Computes Prior-Weighted Spatial Evidence by combining Multi-Station
    Directional Conductivity Anomaly (DCA) with the Historical Seismicity Prior.
    
    Terminology Contract:
      Output is explicitly labeled 'PRIOR-WEIGHTED SPATIAL EVIDENCE'
      and is NOT a calibrated probability of earthquake occurrence.
    """
    
    def __init__(self, prior_module: HistoricalSeismicityPrior = None):
        self.version = "BAYESIAN_SPATIAL_EVIDENCE_V1"
        self.prior = prior_module or HistoricalSeismicityPrior()
        self.angular_sigma_deg = 30.0

    def compute_spatial_evidence_field(
        self, 
        station_dca_list: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Combines directional compatibility from active stations with the 2D seismicity prior.
        """
        valid_stations = [
            item for item in station_dca_list 
            if item.get("quality_flag") in ["VALID", "DEGRADED"]
            and item.get("station") in self.prior.station_coords
        ]
        
        n_valid = len(valid_stations)
        
        # 1. Evaluate Directional Compatibility Grid
        dir_grid = np.zeros((self.prior.n_lat, self.prior.n_lon), dtype=np.float32)
        
        if n_valid > 0:
            for stn_info in valid_stations:
                stn_name = stn_info["station"]
                stn_lat, stn_lon = self.prior.station_coords[stn_name]
                obs_dir = stn_info["ca_direction_deg"]
                conf = stn_info.get("ca_direction_confidence", 0.5)
                
                for i, lat in enumerate(self.prior.lats):
                    for j, lon in enumerate(self.prior.lons):
                        # Calculate bearing from station to grid point
                        d_lat = lat - stn_lat
                        d_lon = lon - stn_lon
                        dist_deg = math.sqrt(d_lat**2 + d_lon**2)
                        
                        # Sensitive up to 450 km (~4.0 deg)
                        if 0.1 <= dist_deg <= 4.5:
                            # Forward azimuth from station to grid point
                            bearing_rad = math.atan2(d_lon, d_lat)
                            bearing_deg = math.degrees(bearing_rad) % 360.0
                            
                            # Angular difference
                            ang_diff = abs(bearing_deg - obs_dir)
                            ang_diff = min(ang_diff, 360.0 - ang_diff)
                            
                            # Gaussian directional kernel with distance decay
                            dir_compat = math.exp(- (ang_diff**2) / (2.0 * (self.angular_sigma_deg**2)))
                            dist_weight = 1.0 / (1.0 + (dist_deg / 2.0)**2)
                            
                            dir_grid[i, j] += conf * dir_compat * dist_weight

            # Normalize directional grid
            if np.sum(dir_grid) > 0:
                dir_grid /= np.sum(dir_grid)
        else:
            dir_grid = np.ones((self.prior.n_lat, self.prior.n_lon), dtype=np.float32) / (self.prior.n_lat * self.prior.n_lon)

        # 2. Prior-Weighted Spatial Evidence = DirectionalCompatibility(s) * SeismicityPrior(s)
        evidence_grid = dir_grid * self.prior.prior_grid
        sum_ev = np.sum(evidence_grid)
        if sum_ev > 0:
            evidence_grid /= sum_ev

        # 3. Extract Summary Metrics
        max_idx = np.unravel_index(np.argmax(evidence_grid), evidence_grid.shape)
        peak_lat = float(self.prior.lats[max_idx[0]])
        peak_lon = float(self.prior.lons[max_idx[1]])
        peak_intensity = float(evidence_grid[max_idx])
        
        # Spatial coincidence ratio (comparison against uniform distribution)
        uniform_density = 1.0 / (self.prior.n_lat * self.prior.n_lon)
        coincidence_ratio = float(peak_intensity / uniform_density)
        
        # Spatial evidence state
        if coincidence_ratio >= 4.0 and n_valid >= 3:
            spatial_state = "ELEVATED_COINCIDENCE"
            conf_score = round(min(0.90, 0.40 + 0.1 * coincidence_ratio), 4)
        elif coincidence_ratio >= 2.0 and n_valid >= 1:
            spatial_state = "MODERATE_ALIGNMENT"
            conf_score = round(min(0.65, 0.30 + 0.08 * coincidence_ratio), 4)
        else:
            spatial_state = "BACKGROUND_NOMINAL"
            conf_score = 0.20

        return {
            "spatial_evidence_state": spatial_state,
            "peak_evidence_centroid": {
                "latitude": round(peak_lat, 2),
                "longitude": round(peak_lon, 2)
            },
            "coincidence_ratio": round(coincidence_ratio, 2),
            "spatial_evidence_score": round(conf_score, 4),
            "valid_stations_count": n_valid,
            "seismicity_prior_version": self.prior.version,
            "bayesian_method_version": self.version,
            "interpretation": "Spatial decision-support evidence derived from directional anomaly and historical seismicity prior."
        }
