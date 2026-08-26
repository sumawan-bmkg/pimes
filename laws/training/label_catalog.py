#!/usr/bin/env python3
"""
Label Catalog Generator for V9.5 Training
==========================================
STEP 1: This must run BEFORE training.

Reads H5 scalograms and generates labels via:
  1. H5 embedded labels (if present)
  2. BMKG earthquake catalog CSV (if available)
  3. Synthetic labels for testing (fallback)

Output: training/labels_catalog.csv with columns:
  [filename, station, event, magnitude, azimuth, kp, dst, distance_km, gate]

For unlabeled H5 files, falls back to:
  - event=0, magnitude=0, azimuth=0 (no-event assumption)
  - flagged as unlabeled in the catalog
"""

import os, sys, re, glob, json, csv, math
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional

import h5py
import numpy as np

_HERE = Path(__file__).parent.parent  # laws/
sys.path.insert(0, str(_HERE))

# Station coordinates (lat, lon) for 22 stations — used for azimuth + distance
STATION_COORDS = {
    'ALR': (-8.15, 115.09),
    'AMB': (-6.84, 113.76),
    'CLP': (-7.16, 112.74),
    'GTO': (0.53, 123.56),
    'KPY': (-8.63, 115.52),
    'LPS': (-8.45, 115.60),
    'LUT': (-10.17, 123.56),
    'LWA': (-8.33, 116.35),
    'LWK': (-2.44, 121.35),
    'MLB': (-2.63, 107.63),
    'PLU': (-6.85, 107.61),
    'ROT': (-1.46, 123.09),
    'SBG': (-1.00, 100.46),
    'SCN': (-10.28, 105.24),
    'SKB': (-2.09, 105.11),
    'SMI': (-0.87, 100.64),
    'SRG': (-3.31, 114.59),
    'SRO': (-7.52, 112.72),
    'TNT': (-6.59, 106.77),
    'TRD': (-8.21, 115.52),
    'TRT': (-5.64, 105.76),
    'YOG': (-7.79, 110.37),
}

# Magnitude class boundaries: [0=M<4, 1=4-4.5, 2=4.5-5, 3=5-5.5, 4=5.5+]
MAG_BINS = [0, 4.0, 4.5, 5.0, 5.5, 10.0]

# Detection radius (km) and time window (±24h)
DETECTION_RADIUS_KM = 200.0
DETECTION_WINDOW_HOURS = 24


def haversine(lat1, lon1, lat2, lon2) -> float:
    """Distance in km between two lat/lon points."""
    R = 6371.0
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin(dlon/2)**2
    return R * 2 * math.asin(math.sqrt(a))


def bearing(lat1, lon1, lat2, lon2) -> float:
    """Bearing from (lat1,lon1) to (lat2,lon2) in degrees from North."""
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    dlon = lon2 - lon1
    x = math.sin(dlon) * math.cos(lat2)
    y = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(dlon)
    return (math.degrees(math.atan2(x, y)) + 360) % 360


def parse_date_from_filename(filename: str) -> Optional[datetime]:
    """Extract date from scalogram_STATION_YYYYMMDD.h5."""
    m = re.search(r'(\d{4})(\d{2})(\d{2})', filename)
    if m:
        try:
            return datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    return None


def mag_to_class(mag: float) -> int:
    """Convert magnitude float to 5-class integer."""
    for i in range(len(MAG_BINS) - 1):
        if MAG_BINS[i] <= mag < MAG_BINS[i+1]:
            return i
    return len(MAG_BINS) - 2  # highest class


def load_h5_labels(data_root: str) -> Dict[str, dict]:
    """Load labels from H5 files that have embedded label_event, label_mag, label_azm."""
    labels = {}
    h5_files = sorted(glob.glob(os.path.join(data_root, 'scalogram_*.h5')))

    print(f'Scanning {len(h5_files)} H5 files for embedded labels...')
    n_labeled = 0

    for fp in h5_files:
        fn = os.path.basename(fp)
        stn = fn.split('_')[1] if '_' in fn else 'ALR'

        try:
            with h5py.File(fp, 'r') as f:
                if 'daily' not in f:
                    continue
                d = f['daily']
                if stn not in d:
                    continue
                g = d[stn]

                has_event = 'label_event' in g
                has_mag = 'label_mag' in g
                has_azm = 'label_azm' in g

                if has_event:
                    ev = int(np.array(g['label_event']).flat[0])
                    mag = int(np.array(g['label_mag']).flat[0]) if has_mag else 0
                    azm = float(np.array(g['label_azm']).flat[0]) if has_azm else 0.0
                    cosmic = np.array(g['cosmic_features']).flatten().tolist() if 'cosmic_features' in g else [0.0, 0.0]

                    labels[fn] = {
                        'event': ev,
                        'magnitude': mag,
                        'azimuth': azm,
                        'kp': cosmic[0] if len(cosmic) > 0 else 0.0,
                        'dst': cosmic[1] if len(cosmic) > 1 else 0.0,
                        'source': 'h5_embedded',
                    }
                    n_labeled += 1
        except Exception as e:
            print(f'  Warning: {fn}: {e}')

    print(f'Found {n_labeled} labeled H5 files')
    return labels


def load_bmkg_catalog(catalog_path: str) -> List[dict]:
    """
    Load BMKG earthquake catalog CSV.
    Expected columns: time, lat, lon, depth, mag (and optionally others).
    Returns list of dicts.
    """
    events = []
    if not catalog_path or not os.path.exists(catalog_path):
        print(f'BMKG catalog not found at {catalog_path}')
        return events

    with open(catalog_path) as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                t = datetime.fromisoformat(row['time'].replace('Z', '+00:00'))
                events.append({
                    'time': t,
                    'lat': float(row['lat']),
                    'lon': float(row['lon']),
                    'depth_km': float(row.get('depth', 0)),
                    'mag': float(row['mag']),
                })
            except (ValueError, KeyError):
                continue

    print(f'Loaded {len(events)} earthquakes from BMKG catalog')
    return events


def match_events_to_stations(
    station_name: str,
    file_date: datetime,
    events: List[dict],
) -> List[dict]:
    """
    Find earthquakes near a station within ±24h window.

    Returns list of matching events with computed distance_km, azimuth, gate.
    """
    if station_name not in STATION_COORDS:
        return []

    stn_lat, stn_lon = STATION_COORDS[station_name]
    window = timedelta(hours=DETECTION_WINDOW_HOURS)

    matches = []
    for ev in events:
        dt = abs((ev['time'] - file_date).total_seconds())
        if dt > window.total_seconds():
            continue

        dist = haversine(stn_lat, stn_lon, ev['lat'], ev['lon'])
        if dist > DETECTION_RADIUS_KM:
            continue

        azm = bearing(stn_lat, stn_lon, ev['lat'], ev['lon'])
        gate = max(0.0, 1.0 - dist / DETECTION_RADIUS_KM)  # linear decay

        matches.append({
            'distance_km': dist,
            'azimuth': azm,
            'gate': gate,
            'magnitude': ev['mag'],
            'event_time': ev['time'],
        })

    # Sort by distance (closest first)
    matches.sort(key=lambda x: x['distance_km'])
    return matches


def generate_catalog(
    data_root: str,
    output_path: str,
    bmkg_catalog_path: Optional[str] = None,
    force: bool = False,
):
    """Generate the full label catalog."""
    if os.path.exists(output_path) and not force:
        print(f'Catalog already exists at {output_path}. Use --force to regenerate.')
        return

    print('═' * 60)
    print('LABEL CATALOG GENERATOR — V9.5 Training')
    print('═' * 60)

    # Step 1: Get H5 embedded labels
    h5_labels = load_h5_labels(data_root)

    # Step 2: Load BMKG catalog if available
    bmkg_events = []
    if bmkg_catalog_path:
        bmkg_events = load_bmkg_catalog(bmkg_catalog_path)

    # Step 3: Discover all H5 files
    h5_files = sorted(glob.glob(os.path.join(data_root, 'scalogram_*.h5')))
    print(f'Processing {len(h5_files)} H5 files...')

    rows = []
    n_labeled_h5 = 0
    n_labeled_bmkg = 0
    n_unlabeled = 0

    for fp in h5_files:
        fn = os.path.basename(fp)
        stn = fn.split('_')[1] if '_' in fn else 'ALR'
        file_date = parse_date_from_filename(fn)

        # Check H5 embedded labels
        if fn in h5_labels:
            lab = h5_labels[fn]
            rows.append({
                'filename': fn,
                'station': stn,
                'event': lab['event'],
                'magnitude': lab['magnitude'],
                'azimuth': lab['azimuth'],
                'kp': lab['kp'],
                'dst': lab['dst'],
                'distance_km': 0.0,
                'gate': 1.0 if lab['event'] == 1 else 0.0,
                'source': 'h5_embedded',
            })
            n_labeled_h5 += 1
            continue

        # Try BMKG catalog matching
        if file_date and bmkg_events:
            matches = match_events_to_stations(stn, file_date, bmkg_events)
            if matches:
                best = matches[0]
                mag_class = mag_to_class(best['magnitude'])
                rows.append({
                    'filename': fn,
                    'station': stn,
                    'event': 1,
                    'magnitude': mag_class,
                    'azimuth': best['azimuth'],
                    'kp': 0.0,
                    'dst': 0.0,
                    'distance_km': round(best['distance_km'], 1),
                    'gate': round(best['gate'], 4),
                    'source': 'bmkg_catalog',
                })
                n_labeled_bmkg += 1
                continue

        # Unlabeled — no event assumption
        rows.append({
            'filename': fn,
            'station': stn,
            'event': 0,
            'magnitude': 0,
            'azimuth': 0.0,
            'kp': 0.0,
            'dst': 0.0,
            'distance_km': 9999.0,
            'gate': 0.0,
            'source': 'unlabeled_no_event',
        })
        n_unlabeled += 1

    # Write CSV
    os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else '.', exist_ok=True)
    with open(output_path, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    print('═' * 60)
    print(f'CATALOG GENERATED: {output_path}')
    print(f'  Total files:      {len(rows)}')
    print(f'  H5 embedded:      {n_labeled_h5}')
    print(f'  BMKG matched:     {n_labeled_bmkg}')
    print(f'  Unlabeled:        {n_unlabeled}')
    total_labeled = n_labeled_h5 + n_labeled_bmkg
    if total_labeled > 0:
        print(f'  Positive rate:    {sum(1 for r in rows if r["event"] == 1) / total_labeled * 100:.1f}%')
    print('═' * 60)


def main():
    import argparse
    parser = argparse.ArgumentParser(description='Generate V9.5 training label catalog')
    parser.add_argument('--data_root', type=str, default='d:/opt/pimes/laws/h5')
    parser.add_argument('--output', type=str, default='d:/opt/pimes/laws/training/labels_catalog.csv')
    parser.add_argument('--bmkg_catalog', type=str, default=None,
                        help='Path to BMKG earthquake catalog CSV (optional)')
    parser.add_argument('--force', action='store_true',
                        help='Force regenerate even if catalog exists')
    args = parser.parse_args()

    generate_catalog(args.data_root, args.output, args.bmkg_catalog, args.force)


if __name__ == '__main__':
    main()
