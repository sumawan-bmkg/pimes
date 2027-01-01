# -*- coding: utf-8 -*-
"""
Publication-Quality Spatial Map Generator for PIMES Evidence Packages.
Strictly bounded to FROZEN_STATION_REGISTRY_V1.
"""
import os, math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
from .station_registry import FROZEN_STATION_REGISTRY_V1, ACTIVE_13_PHYSICAL_STATIONS, resolve_station_coordinates

def generate_laws_map(station_p_laws, output_path, target_date_str):
    fig, ax = plt.subplots(figsize=(10, 5), dpi=200)
    fig.patch.set_facecolor('#0f172a')
    ax.set_facecolor('#1e293b')
    
    ax.set_xlim(94.0, 142.0)
    ax.set_ylim(-11.5, 7.0)
    ax.grid(True, linestyle='--', color='#334155', alpha=0.5, linewidth=0.7)
    
    # 24 Canonical Reference
    for stn_id, info in FROZEN_STATION_REGISTRY_V1.items():
        if not info["active"]:
            ax.plot(info["lon"], info["lat"], marker='s', markersize=4, color='#64748b', alpha=0.5, zorder=2)
            ax.text(info["lon"] + 0.35, info["lat"] - 0.2, stn_id, fontsize=6, color='#64748b', alpha=0.5, zorder=2)
            
    # 13 Active Physical Sensors
    for stn in ACTIVE_13_PHYSICAL_STATIONS:
        c = resolve_station_coordinates(stn)
        p_val = station_p_laws.get(stn, 0.0)
        c_color = '#ef4444' if p_val >= 0.75 else ('#eab308' if p_val >= 0.3714 else '#10b981')
        ax.plot(c["lon"], c["lat"], marker='o', markersize=8, color=c_color, markeredgecolor='white', markeredgewidth=1.2, zorder=5)
        ax.text(c["lon"] + 0.4, c["lat"] - 0.15, f"{stn}\n({p_val:.2f})", fontsize=7, fontweight='bold', color='#f8fafc', zorder=6)
        
    ax.set_title(f"PIMES V9.5-R — LAWS Spatial Evidence Map ({target_date_str})", fontsize=11, fontweight='bold', color='#f8fafc', pad=10)
    ax.set_xlabel("Longitude (°E)", fontsize=8, color='#94a3b8')
    ax.set_ylabel("Latitude (°N/S)", fontsize=8, color='#94a3b8')
    ax.tick_params(colors='#94a3b8', labelsize=8)
    
    plt.tight_layout()
    plt.savefig(output_path, facecolor=fig.get_facecolor(), edgecolor='none')
    plt.close()

def generate_stlaf_map(station_stlaf, output_path, target_date_str):
    fig, ax = plt.subplots(figsize=(10, 5), dpi=200)
    fig.patch.set_facecolor('#0f172a')
    ax.set_facecolor('#1e293b')
    
    ax.set_xlim(94.0, 142.0)
    ax.set_ylim(-11.5, 7.0)
    ax.grid(True, linestyle='--', color='#334155', alpha=0.5, linewidth=0.7)
    
    for stn_id, info in FROZEN_STATION_REGISTRY_V1.items():
        if not info["active"]:
            ax.plot(info["lon"], info["lat"], marker='s', markersize=4, color='#64748b', alpha=0.5, zorder=2)
            
    for stn in ACTIVE_13_PHYSICAL_STATIONS:
        c = resolve_station_coordinates(stn)
        val = station_stlaf.get(stn, 0.0)
        c_color = '#ef4444' if val >= 75.0 else ('#f59e0b' if val >= 37.14 else '#06b6d4')
        ax.plot(c["lon"], c["lat"], marker='^', markersize=9, color=c_color, markeredgecolor='white', markeredgewidth=1.2, zorder=5)
        ax.text(c["lon"] + 0.4, c["lat"] - 0.15, f"{stn}\n[{val:.1f}]", fontsize=7, fontweight='bold', color='#f8fafc', zorder=6)
        
    ax.set_title(f"PIMES V9.5-R — ST-LAF Spatial Activity Map ({target_date_str})", fontsize=11, fontweight='bold', color='#f8fafc', pad=10)
    ax.set_xlabel("Longitude (°E)", fontsize=8, color='#94a3b8')
    ax.set_ylabel("Latitude (°N/S)", fontsize=8, color='#94a3b8')
    ax.tick_params(colors='#94a3b8', labelsize=8)
    
    plt.tight_layout()
    plt.savefig(output_path, facecolor=fig.get_facecolor(), edgecolor='none')
    plt.close()

def generate_event_map(events, bmkg_events, output_path, target_date_str):
    fig, ax = plt.subplots(figsize=(10, 5), dpi=200)
    fig.patch.set_facecolor('#0f172a')
    ax.set_facecolor('#1e293b')
    
    ax.set_xlim(94.0, 142.0)
    ax.set_ylim(-11.5, 7.0)
    ax.grid(True, linestyle='--', color='#334155', alpha=0.5, linewidth=0.7)
    
    for stn_id, info in FROZEN_STATION_REGISTRY_V1.items():
        m_color = '#06b6d4' if info["active"] else '#64748b'
        ax.plot(info["lon"], info["lat"], marker='o' if info["active"] else 's', markersize=5 if info["active"] else 3.5, color=m_color, zorder=3)
        ax.text(info["lon"] + 0.35, info["lat"] - 0.2, stn_id, fontsize=6.5, color='#94a3b8', zorder=3)
        
    for ev in events:
        contribs = ev.get("stations") or []
        valid_coords = [resolve_station_coordinates(c.strip()) for c in contribs if resolve_station_coordinates(c.strip())]
        if valid_coords:
            c_lat = np.mean([c["lat"] for c in valid_coords])
            c_lon = np.mean([c["lon"] for c in valid_coords])
            ax.plot(c_lon, c_lat, marker='X', markersize=12, color='#f43f5e', markeredgecolor='white', markeredgewidth=1.5, zorder=6)
            ax.text(c_lon + 0.4, c_lat + 0.2, f"Anomaly Centroid\n(P_peak={ev.get('peak_probability',0):.2f})", fontsize=7.5, color='#f43f5e', fontweight='bold', zorder=7)
            
    for b in bmkg_events:
        eq_lat = float(b["latitude"])
        eq_lon = float(b["longitude"])
        eq_mag = float(b.get("magnitude", 5.0))
        ax.plot(eq_lon, eq_lat, marker='*', markersize=14, color='#fbbf24', markeredgecolor='#b45309', markeredgewidth=1.2, zorder=8)
        ax.text(eq_lon + 0.4, eq_lat - 0.3, f"BMKG M{eq_mag:.1f}\n{b.get('region','')[:18]}", fontsize=7, color='#fbbf24', fontweight='bold', zorder=9)
        
    ax.set_title(f"PIMES V9.5-R — Anomaly Events & BMKG Earthquakes Map ({target_date_str})", fontsize=11, fontweight='bold', color='#f8fafc', pad=10)
    ax.set_xlabel("Longitude (°E)", fontsize=8, color='#94a3b8')
    ax.set_ylabel("Latitude (°N/S)", fontsize=8, color='#94a3b8')
    ax.tick_params(colors='#94a3b8', labelsize=8)
    
    plt.tight_layout()
    plt.savefig(output_path, facecolor=fig.get_facecolor(), edgecolor='none')
    plt.close()
