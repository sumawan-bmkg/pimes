#!/usr/bin/env python3
"""
visualize.py — Generate visualizations from evaluation results.

Produces PNG images from results/predictions.json:
  1. scalogram_examples.png — Side-by-side scalograms (event vs non-event)
  2. detection_scatter.png  — P(event) distribution
  3. architecture_diagram.png — Pipeline flow diagram

Reads from results/predictions.json (read-only output from evaluate.py).
"""
import json, os
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.gridspec import GridSpec

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / 'results'
LAWS = ROOT.parent / 'laws'


def plot_scalogram_examples():
    """Plot real event scalogram alongside synthetic non-event."""
    import h5py

    fig, axes = plt.subplots(2, 3, figsize=(14, 8))
    fig.suptitle('LAWS V9.5 Input Examples: Scalogram Tensor (3, 128, 1440)',
                 fontsize=14, fontweight='bold')

    # Real event (ALR)
    with h5py.File(str(LAWS / 'h5' / 'scalogram_ALR_20260101.h5'), 'r') as f:
        tensor_eq = np.array(f['daily']['ALR']['tensors'][0], dtype=np.float32)
        label_event = int(f['daily']['ALR']['label_event'][0])
        label_mag = int(f['daily']['ALR']['label_mag'][0])
        label_azm = float(f['daily']['ALR']['label_azm'][0])

    components = ['H', 'D', 'Z']
    for j, (ax, comp) in enumerate(zip(axes[0], components)):
        im = ax.imshow(tensor_eq[j], aspect='auto', cmap='inferno',
                       vmin=0, vmax=np.percentile(tensor_eq[j], 99))
        ax.set_title(f'EQ Event - {comp} component', fontsize=11)
        ax.set_ylabel('Frequency bin')
        ax.set_xlabel('Time (samples)')
        if j == 0:
            ax.set_ylabel('Frequency bin')
        plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

    fig.text(0.5, 0.51,
             f'Label: Event=M{label_mag} Azm={label_azm:.1f} Station=ALR Date=2026-01-01',
             ha='center', fontsize=10, style='italic', color='red')

    # Synthetic non-event
    np.random.seed(42)
    tensor_ne = np.random.randn(3, 128, 1440).astype(np.float32) * 0.005
    tensor_ne += np.linspace(0, 0.01, 1440)[np.newaxis, np.newaxis, :]

    for j, (ax, comp) in enumerate(zip(axes[1], components)):
        im = ax.imshow(tensor_ne[j], aspect='auto', cmap='inferno',
                       vmin=-0.03, vmax=0.03)
        ax.set_title(f'Non-Event (synthetic) - {comp} component', fontsize=11)
        ax.set_ylabel('Frequency bin')
        ax.set_xlabel('Time (samples)')
        plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

    fig.text(0.5, 0.01,
             'Label: No Event (quiet baseline, amplitude=0.005)',
             ha='center', fontsize=10, style='italic', color='blue')

    plt.tight_layout(rect=[0, 0.03, 1, 0.95])
    out_path = RESULTS / 'scalogram_examples.png'
    fig.savefig(str(out_path), dpi=150, bbox_inches='tight')
    plt.close()
    print(f'[VIZ] Saved {out_path}')
    return out_path


def plot_detection_scatter(predictions):
    """Plot P(event) distribution with labels."""
    fig, ax = plt.subplots(figsize=(10, 6))

    eq = [p for p in predictions if p['label_event'] == 1]
    ne = [p for p in predictions if p['label_event'] == 0]

    if eq:
        eq_probs = [p['detection_prob'] for p in eq]
        eq_names = [p['case_id'] for p in eq]
        ax.scatter(range(len(eq)), eq_probs, c='red', s=200, zorder=5,
                   marker='^', edgecolors='darkred', linewidths=1.5, label='Earthquake Event')
        for i, name in enumerate(eq_names):
            ax.annotate(f'{name}\nP={eq_probs[i]:.3f}', (i, eq_probs[i]),
                        textcoords="offset points", xytext=(10, 5), fontsize=9,
                        color='darkred')

    if ne:
        ne_probs = [p['detection_prob'] for p in ne]
        ne_names = [p['case_id'] for p in ne]
        offset = len(eq) if eq else 0
        ax.scatter(range(offset, offset + len(ne)), ne_probs, c='blue', s=200, zorder=5,
                   marker='s', edgecolors='darkblue', linewidths=1.5, label='Non-Event')
        for i, name in enumerate(ne_names):
            ax.annotate(f'{name}\nP={ne_probs[i]:.3f}', (offset + i, ne_probs[i]),
                        textcoords="offset points", xytext=(10, -15), fontsize=9,
                        color='darkblue')

    ax.axhline(y=0.5, color='gray', linestyle='--', linewidth=1.5, alpha=0.7, label='Detection threshold (0.5)')
    ax.set_ylabel('P(Event)', fontsize=12)
    ax.set_xlabel('Sample', fontsize=12)
    ax.set_title('LAWS V9.5 Detection Probability Distribution', fontsize=14, fontweight='bold')
    ax.legend(loc='upper right')
    ax.set_ylim(-0.05, 1.1)
    ax.grid(True, alpha=0.3)

    out_path = RESULTS / 'detection_scatter.png'
    fig.savefig(str(out_path), dpi=150, bbox_inches='tight')
    plt.close()
    print(f'[VIZ] Saved {out_path}')
    return out_path


def plot_architecture():
    """Pipeline architecture diagram."""
    fig, ax = plt.subplots(figsize=(12, 10))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 14)
    ax.axis('off')
    ax.set_title('LAWS V9.5 Inference Pipeline Architecture', fontsize=16, fontweight='bold', pad=20)

    boxes = [
        (5, 12.5, 'Raw Magnetometer Data (H, D, Z)\n1440 samples/day x 23 stations', '#E3F2FD', '#1565C0'),
        (5, 11.0, 'CWT Scalogram Generation\n3 x 128 x 1440 tensor', '#E8F5E9', '#2E7D32'),
        (5, 9.5, 'Kp/Dst Cosmic Feature Extraction\nStorm Gate Filter', '#FFF3E0', '#E65100'),
        (3, 7.5, 'V8 Backbone\nEfficientNet-B1', '#F3E5F5', '#6A1B9A'),
        (7, 7.5, 'Station Embedding\n23 x 32-D', '#E0F7FA', '#00695C'),
        (5, 6.0, 'Spatial GNN + BiGRU\nStation Consensus', '#F3E5F5', '#6A1B9A'),
        (5, 4.5, 'BayesianAzimuthHeadV95\nPhysics-Informed Fusion', '#FFFDE7', '#F57F17'),
        (3, 2.8, 'Detection\nP(event) [0,1]', '#FFEBEE', '#C62828'),
        (5, 2.8, 'Azimuth\n[0, 360) degrees', '#FFF3E0', '#E65100'),
        (7, 2.8, 'Gate Value\n[0, 1]', '#E8F5E9', '#2E7D32'),
        (5, 1.0, 'Multitask Output\nDetection + Azimuth + Gate', '#ECEFF1', '#37474F'),
    ]

    for x, y, text, bg, border in boxes:
        bbox = dict(boxstyle='round,pad=0.4', facecolor=bg, edgecolor=border, linewidth=2)
        ax.text(x, y, text, ha='center', va='center', fontsize=10, bbox=bbox,
                fontweight='bold', color=border)

    # Arrows
    arrows = [
        (5, 12.0, 5, 11.5),
        (5, 10.5, 5, 10.0),
        (5, 9.0, 3.5, 8.0),
        (5, 9.0, 6.5, 8.0),
        (3, 7.0, 5, 6.5),
        (7, 7.0, 5, 6.5),
        (5, 5.5, 5, 5.0),
        (5, 4.0, 3, 3.3),
        (5, 4.0, 5, 3.3),
        (5, 4.0, 7, 3.3),
        (3, 2.3, 5, 1.5),
        (5, 2.3, 5, 1.5),
        (7, 2.3, 5, 1.5),
    ]

    for x1, y1, x2, y2 in arrows:
        ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                     arrowprops=dict(arrowstyle='->', color='#546E7A', lw=2))

    out_path = RESULTS / 'architecture_diagram.png'
    fig.savefig(str(out_path), dpi=150, bbox_inches='tight')
    plt.close()
    print(f'[VIZ] Saved {out_path}')
    return out_path


def main():
    RESULTS.mkdir(parents=True, exist_ok=True)

    # Load predictions
    pred_path = RESULTS / 'predictions.json'
    if pred_path.exists():
        with open(pred_path) as f:
            predictions = json.load(f)
    else:
        predictions = []

    print('[VIZ] Generating visualizations...')

    # 1. Scalogram examples
    plot_scalogram_examples()

    # 2. Detection scatter
    if predictions:
        plot_detection_scatter(predictions)

    # 3. Architecture diagram
    plot_architecture()

    print('[VIZ] Done. All visualizations in results/')


if __name__ == '__main__':
    main()
