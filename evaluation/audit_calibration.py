#!/usr/bin/env python3
"""
audit_calibration.py — Expanded evaluation on 37 golden cases + 2 H5 cases.
Golden tensors scaled to match H5 production distribution.
"""
import sys, json, time, warnings, math
from pathlib import Path
import numpy as np

warnings.filterwarnings('ignore')

ROOT = Path(__file__).resolve().parent
LAWS = ROOT.parent / 'laws'
RESULTS = ROOT / 'results'
GOLDEN = LAWS / 'runtime' / 'validation' / 'golden_dataset'
H5_DIR = LAWS / 'h5'

sys.path.insert(0, str(LAWS))

# ── Scale calibration ────────────────────────────────────
# H5 production tensor: mean ~11.5, std ~7.5
# Golden dataset tensor: mean ~0.00336, std ~0.0045
# Scale factor to match production distribution
H5_MEAN = 11.5
GOLDEN_MEAN = 0.00336
SCALE_FACTOR = H5_MEAN / GOLDEN_MEAN  # ~3400

def load_model(device='cpu'):
    from app.models.v95_model import V95PimesInference
    ckpt = LAWS / 'checkpoints' / 'v95_pimes_champion.pth'
    print(f'[MODEL] Loading {ckpt.name} ({ckpt.stat().st_size/1e6:.1f} MB)')
    t0 = time.perf_counter()
    m = V95PimesInference(checkpoint_path=ckpt, device=device)
    print(f'[MODEL] Loaded in {time.perf_counter()-t0:.2f}s')
    return m



def load_h5_case(station, h5_path):
    import h5py, torch
    with h5py.File(str(h5_path), 'r') as f:
        tensor = np.array(f['daily'][station]['tensors'][0], dtype=np.float32)
        cosmic = np.array(f['daily'][station]['cosmic_features'][0], dtype=np.float32)
    kp_norm = float(cosmic[0]) / 9.0
    dst_norm = float(np.tanh(cosmic[1] / 50.0))
    x_img = torch.from_numpy(tensor).float().unsqueeze(0)
    x_cosmic = torch.tensor([[kp_norm, dst_norm]], dtype=torch.float32)
    return x_img, x_cosmic


def main():
    RESULTS.mkdir(parents=True, exist_ok=True)
    model = load_model(device='cpu')

    # ── Pre-load priors ────────────────────────────────
    import torch
    from app.utils.prior_loader import STATION_TO_ID, STATION_ORDER
    global prior_vec_t
    all_priors = {}
    for stn in STATION_ORDER:
        p = LAWS / 'priors' / f'prior_{stn}.pt'
        pri = torch.ones(360) / 360.0 if (stn == 'UNK' or not p.exists()) else torch.load(p, map_location='cpu')
        all_priors[stn] = pri

    def prior_vec(station_code):
        stn_id = STATION_TO_ID.get(station_code, STATION_TO_ID.get('UNK', 22))
        return all_priors.get(station_code, all_priors['ALR']).unsqueeze(0)

    prior_vec_t = prior_vec('ALR')  # default

    # ── Cases ──────────────────────────────────────────
    # Build case list
    cases = []

    # 1. H5 cases (real production data, no scaling needed)
    for h5_path in sorted(H5_DIR.glob('*.h5')):
        import h5py
        stn = h5_path.stem.split('_')[1]
        date = h5_path.stem.split('_')[2]
        with h5py.File(str(h5_path), 'r') as f:
            ev = int(f['daily'][stn]['label_event'][0])
        cases.append({
            'id': f'{stn}_{date}_h5',
            'type': 'h5',
            'path': h5_path,
            'station': stn,
            'label_event': ev,
            'scale': 1.0,
        })

    # 2. Golden cases (need scale to match production)
    label_map = {'earthquake': 1, 'normal': 0, 'precursor': 0, 'unknown': 0, 'storm': None}
    for gd in sorted(GOLDEN.iterdir()):
        parts = gd.name.split('_', 2)
        stn = parts[0]
        label_str = parts[2]
        label = label_map.get(label_str)
        if label is None:
            continue  # skip storm
        cases.append({
            'id': gd.name,
            'type': 'golden',
            'path': gd / 'tensor.npy',
            'station': stn,
            'label_event': label,
            'label_str': label_str,
            'scale': SCALE_FACTOR,
        })

    prior_vec_t = prior_vec('ALR')
    predictions = []
    errors = []

    print(f'\n[CASES] {len(cases)} total ({sum(1 for c in cases if c["label_event"]==1)} EQ, {sum(1 for c in cases if c["label_event"]==0)} NE)')
    print(f'  H5: {sum(1 for c in cases if c["type"]=="h5")} | Golden: {sum(1 for c in cases if c["type"]=="golden")}')
    print(f'  Scale factor for golden tensors: {SCALE_FACTOR:.0f}')
    print(f'{"="*60}')

    for i, case in enumerate(cases, 1):
        try:
            if case['type'] == 'h5':
                x_img, x_cosmic = load_h5_case(case['station'], case['path'])
            else:  # golden
                tensor = np.load(case['path']).astype(np.float32) * case['scale']
                x_img = torch.from_numpy(tensor).float().unsqueeze(0)
                x_cosmic = torch.tensor([[0.2, 0.0]], dtype=torch.float32)

            station_code = case['station']
            stn_id = STATION_TO_ID.get(station_code, STATION_TO_ID.get('UNK', 22))
            pv = all_priors.get(station_code, all_priors['ALR']).unsqueeze(0)
            station_id = torch.tensor([stn_id], dtype=torch.long)

            t0 = time.perf_counter()
            result = model.predict(x_img, x_cosmic, station_id, pv)
            elapsed = (time.perf_counter() - t0) * 1000

            pred_event = 1 if result['detection_prob'] >= 0.5 else 0
            correct = pred_event == case['label_event']

            predictions.append({
                'case_id': case['id'],
                'type': case['type'],
                'station': station_code,
                'label_event': case['label_event'],
                'detection_prob': result['detection_prob'],
                'detection_class': result['detection_class'],
                'azimuth_deg': result['azimuth_deg'],
                'gate_value': result['gate_value'],
                'pred_as_0.5': pred_event,
                'correct': correct,
                'inference_ms': round(elapsed, 1),
            })

            status = 'OK' if correct else 'MISS'
            det_str = f'P={result["detection_prob"]:.4f}'
            print(f'[{i:>2}/{len(cases)}] {case["id"]:<40s} {det_str:>12s} {status}')

        except Exception as e:
            errors.append(case['id'])
            print(f'[{i:>2}/{len(cases)}] {case["id"]:<40s} ERROR: {e}')

    # Save raw results
    out_path = RESULTS / 'audit_predictions.json'
    with open(out_path, 'w') as f:
        json.dump(predictions, f, indent=2)
    print(f'\n[SAVED] {out_path} ({len(predictions)} predictions)')

    # ── Threshold sweep ────────────────────────────────
    thresholds = np.linspace(0.0, 1.0, 201)
    best_f1, best_th, best_acc, best_prec, best_rec = 0, 0.5, 0, 0, 0
    tps = fps = tns = fns = 0
    sweep = []

    for th in thresholds:
        tp = fp = tn = fn = 0
        for p in predictions:
            pred = 1 if p['detection_prob'] >= th else 0
            actual = p['label_event']
            if actual == 1 and pred == 1: tp += 1
            elif actual == 0 and pred == 1: fp += 1
            elif actual == 0 and pred == 0: tn += 1
            else: fn += 1
        acc = (tp+tn)/(tp+fp+tn+fn) if (tp+fp+tn+fn) > 0 else 0
        prec = tp/(tp+fp) if (tp+fp) > 0 else 0
        rec = tp/(tp+fn) if (tp+fn) > 0 else 0
        f1 = 2*prec*rec/(prec+rec) if (prec+rec) > 0 else 0

        if f1 > best_f1:
            best_f1, best_th = f1, th
            best_acc, best_prec, best_rec = acc, prec, rec
            tps, fps, tns, fns = tp, fp, tn, fn

        if th in [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0] or th == best_th:
            sweep.append({
                'threshold': float(th),
                'f1': float(f1),
                'accuracy': float(acc),
                'precision': float(prec),
                'recall': float(rec),
            })

    # Ensure best threshold is in sweep
    if not any(abs(s['threshold'] - best_th) < 0.001 for s in sweep):
        sweep.append({
            'threshold': float(best_th),
            'f1': float(best_f1),
            'accuracy': float(best_acc),
            'precision': float(best_prec),
            'recall': float(best_rec),
        })
    sweep.sort(key=lambda x: x['threshold'])

    # ── Summary ─────────────────────────────────────────
    at_05 = {
        'correct': sum(1 for p in predictions if p['correct']),
        'tp': sum(1 for p in predictions if p['label_event']==1 and p['detection_prob']>=0.5),
        'fp': sum(1 for p in predictions if p['label_event']==0 and p['detection_prob']>=0.5),
        'tn': sum(1 for p in predictions if p['label_event']==0 and p['detection_prob']<0.5),
        'fn': sum(1 for p in predictions if p['label_event']==1 and p['detection_prob']<0.5),
    }
    n_valid = len(predictions)
    at_05['accuracy'] = round((at_05['correct'])/n_valid, 4) if n_valid > 0 else 0
    at_05['precision'] = round(at_05['tp']/(at_05['tp']+at_05['fp']), 4) if (at_05['tp']+at_05['fp']) > 0 else 0
    at_05['recall'] = round(at_05['tp']/(at_05['tp']+at_05['fn']), 4) if (at_05['tp']+at_05['fn']) > 0 else 0
    at_05['f1'] = round(2*at_05['precision']*at_05['recall']/(at_05['precision']+at_05['recall']), 4) if (at_05['precision']+at_05['recall']) > 0 else 0

    eq_probs = [p['detection_prob'] for p in predictions if p['label_event'] == 1]
    ne_probs = [p['detection_prob'] for p in predictions if p['label_event'] == 0]

    summary = {
        'total_cases': len(cases),
        'evaluated': len(predictions),
        'errors': len(errors),
        'scale_factor': SCALE_FACTOR,
        'class_distribution': {
            'earthquake': sum(1 for p in predictions if p['label_event'] == 1),
            'non_event': sum(1 for p in predictions if p['label_event'] == 0),
        },
        'at_threshold_0.5': at_05,
        'optimal_threshold': {
            'threshold': float(best_th),
            'f1': float(best_f1),
            'accuracy': float(best_acc),
            'precision': float(best_prec),
            'recall': float(best_rec),
            'confusion': {'TP': tps, 'FP': fps, 'TN': tns, 'FN': fns},
        },
        'threshold_sweep': sweep,
        'event_prob_statistics': {
            'eq_count': len(eq_probs),
            'eq_min': round(min(eq_probs), 6) if eq_probs else None,
            'eq_max': round(max(eq_probs), 6) if eq_probs else None,
            'eq_mean': round(float(np.mean(eq_probs)), 6) if eq_probs else None,
            'eq_median': round(float(np.median(eq_probs)), 6) if eq_probs else None,
            'ne_count': len(ne_probs),
            'ne_min': round(min(ne_probs), 6) if ne_probs else None,
            'ne_max': round(max(ne_probs), 6) if ne_probs else None,
            'ne_mean': round(float(np.mean(ne_probs)), 6) if ne_probs else None,
            'ne_median': round(float(np.median(ne_probs)), 6) if ne_probs else None,
        },
    }

    sum_path = RESULTS / 'audit_summary.json'
    with open(sum_path, 'w') as f:
        json.dump(summary, f, indent=2)

    # ── Print ───────────────────────────────────────────
    print(f'\n{"="*60}')
    print(f'CALIBRATION AUDIT SUMMARY')
    print(f'{"="*60}')
    print(f'Cases: {len(predictions)} ({summary["class_distribution"]["earthquake"]} EQ, {summary["class_distribution"]["non_event"]} NE)')
    print(f'Scale: {SCALE_FACTOR:.0f}x (golden -> H5)')
    print(f'')
    print(f'P(event) distribution:')
    print(f'  EQ: min={summary["event_prob_statistics"]["eq_min"]:.6f}, max={summary["event_prob_statistics"]["eq_max"]:.6f}, mean={summary["event_prob_statistics"]["eq_mean"]:.6f}, median={summary["event_prob_statistics"]["eq_median"]:.6f}')
    print(f'  NE: min={summary["event_prob_statistics"]["ne_min"]:.6f}, max={summary["event_prob_statistics"]["ne_max"]:.6f}, mean={summary["event_prob_statistics"]["ne_mean"]:.6f}, median={summary["event_prob_statistics"]["ne_median"]:.6f}')
    print(f'')
    print(f'At threshold 0.5:')
    print(f'  Accuracy={at_05["accuracy"]:.1%} Precision={at_05["precision"]:.4f} Recall={at_05["recall"]:.4f} F1={at_05["f1"]:.4f}')
    print(f'  TP={at_05["tp"]} FP={at_05["fp"]} TN={at_05["tn"]} FN={at_05["fn"]}')
    print(f'')
    print(f'Optimal threshold: th={best_th:.3f} F1={best_f1:.4f}')
    print(f'  At optimal: Acc={best_acc:.1%} Prec={best_prec:.4f} Rec={best_rec:.4f}')
    print(f'  TP={tps} FP={fps} TN={tns} FN={fns}')
    print(f'')
    print(f'Threshold sweep:')
    for s in sweep:
        print(f'  th={s["threshold"]:.3f}: acc={s["accuracy"]:.1%} prec={s["precision"]:.4f} rec={s["recall"]:.4f} f1={s["f1"]:.4f}')
    print(f'{"="*60}')

if __name__ == '__main__':
    main()
