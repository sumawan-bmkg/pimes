#!/usr/bin/env python3
"""
LAWS Evaluation Pipeline (Jalur B — read-only, dissertation demo)

Usage:
    python evaluate.py
    python evaluate.py --cases cases.json

Produces:
    results/predictions.json   — per-sample inference results
    results/confusion_matrix.json
    results/evaluation_report.md
    results/summary.json

Reads ONLY from:
    - laws/checkpoints/*.pth  (read-only copy)
    - laws/priors/*.pt        (read-only copy)
    - laws/h5/*.h5            (read-only, local samples)
    - cases/                  (test case definitions)

DOES NOT modify production, OIC, or engineering-frozen artifacts.
"""
import sys, os, json, time, warnings, argparse
from pathlib import Path

warnings.filterwarnings('ignore')

# ── Paths ────────────────────────────────────────────────────────
ROOT = Path(__file__).resolve().parent
LAWS = ROOT.parent / 'laws'
RESULTS = ROOT / 'results'
CASES_DIR = ROOT / 'cases'

sys.path.insert(0, str(LAWS))


# ── Load Model ──────────────────────────────────────────────────
def load_v95_model(device='cpu'):
    from app.models.v95_model import V95PimesInference
    ckpt = LAWS / 'checkpoints' / 'v95_pimes_champion.pth'
    print(f'[MODEL] Loading V9.5 from {ckpt.name} ({ckpt.stat().st_size/1e6:.1f} MB)')
    t0 = time.perf_counter()
    model = V95PimesInference(checkpoint_path=ckpt, device=device)
    elapsed = time.perf_counter() - t0
    print(f'[MODEL] Loaded in {elapsed:.2f}s')
    return model


# ── Load Case ────────────────────────────────────────────────────
def load_h5_case(case):
    """Load a real H5 case."""
    import h5py
    import numpy as np
    import torch

    h5_path = Path(case['h5_path'])
    station = case.get('station', 'ALR')

    with h5py.File(str(h5_path), 'r') as f:
        tensor = np.array(f['daily'][station]['tensors'][0], dtype=np.float32)
        cosmic = np.array(f['daily'][station]['cosmic_features'][0], dtype=np.float32)
        label = {
            'event': int(f['daily'][station]['label_event'][0]),
            'magnitude': int(f['daily'][station]['label_mag'][0]),
            'azimuth': float(f['daily'][station]['label_azm'][0]),
        }

    kp_norm = float(cosmic[0]) / 9.0
    dst_norm = float(np.tanh(cosmic[1] / 50.0))

    x_img = torch.from_numpy(tensor).float().unsqueeze(0)
    x_cosmic = torch.tensor([[kp_norm, dst_norm]], dtype=torch.float32)

    return x_img, x_cosmic, station, label


def load_synthetic_case(case):
    """Generate a synthetic non-event tensor (noise baseline)."""
    import numpy as np
    import torch

    # Non-event: low-amplitude noise, simulating quiet magnetometer data
    amplitude = case.get('amplitude', 0.005)
    tensor = np.random.randn(3, 128, 1440).astype(np.float32) * amplitude
    # Add mild DC offset (realistic quiet baseline)
    tensor += np.linspace(0, 0.01, 1440)[np.newaxis, np.newaxis, :]

    kp_norm = case.get('kp_norm', 0.2)
    dst_norm = case.get('dst_norm', 0.0)

    x_img = torch.from_numpy(tensor).float().unsqueeze(0)
    x_cosmic = torch.tensor([[kp_norm, dst_norm]], dtype=torch.float32)

    label = {
        'event': 0,
        'magnitude': 0,
        'azimuth': 0.0,
    }

    return x_img, x_cosmic, 'SYN', label


# ── Run Inference ────────────────────────────────────────────────
def run_inference(model, x_img, x_cosmic, station):
    import torch
    from app.utils.prior_loader import get_prior_for_station, load_all_priors
    from app.utils.kp_dst_gate import storm_gate_decision

    priors_dir = LAWS / 'priors'
    stn_id, prior_vec = get_prior_for_station(station, priors_dir=priors_dir, device='cpu')
    station_id = torch.tensor([stn_id], dtype=torch.long)
    prior_vec = prior_vec.unsqueeze(0)

    gate = storm_gate_decision(float(x_cosmic[0, 0].item()), float(x_cosmic[0, 1].item()))

    t0 = time.perf_counter()
    result = model.predict(x_img, x_cosmic, station_id, prior_vec)
    elapsed_ms = (time.perf_counter() - t0) * 1000

    return {
        **result,
        'station': station,
        'storm_gate': gate['storm_mode'],
        'gate_reason': gate['reason'],
        'inference_ms': round(elapsed_ms, 2),
    }


# ── Confusion Matrix ─────────────────────────────────────────────
def compute_confusion(predictions, threshold=0.5):
    tp = fp = tn = fn = 0
    for p in predictions:
        pred = 1 if p['detection_prob'] >= threshold else 0
        actual = p['label_event']
        if actual == 1 and pred == 1:
            tp += 1
        elif actual == 0 and pred == 1:
            fp += 1
        elif actual == 0 and pred == 0:
            tn += 1
        else:
            fn += 1

    total = tp + fp + tn + fn
    accuracy = (tp + tn) / total if total > 0 else 0
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0

    return {
        'confusion_matrix': {'TP': tp, 'FP': fp, 'TN': tn, 'FN': fn},
        'accuracy': round(accuracy, 4),
        'precision': round(precision, 4),
        'recall': round(recall, 4),
        'f1': round(f1, 4),
        'threshold': threshold,
        'total_samples': total,
    }


# ── Report ───────────────────────────────────────────────────────
def generate_report(predictions, confusion, output_dir):
    lines = []
    lines.append('# LAWS V9.5 Evaluation Report')
    lines.append('')
    lines.append(f'**Generated:** {time.strftime("%Y-%m-%d %H:%M:%S")}')
    lines.append(f'**Samples:** {len(predictions)}')
    lines.append(f'**Model:** V9.5 PIMES Champion (v95_pimes_champion.pth)')
    lines.append(f'**Device:** CPU')
    lines.append('')

    lines.append('## Per-Sample Results')
    lines.append('')
    lines.append('| # | Sample | Label | P(event) | Pred | Confidence | Azimuth | Gate | Storm | Latency |')
    lines.append('|---|--------|-------|----------|------|------------|---------|------|-------|---------|')
    for i, p in enumerate(predictions, 1):
        label_str = 'EQ' if p['label_event'] else 'NE'
        pred_str = 'EVENT' if p['detection_prob'] >= 0.5 else 'no-event'
        conf = max(p['detection_prob'], 1 - p['detection_prob'])
        storm = 'STORM' if p['storm_gate'] else 'clear'
        lines.append(
            f'| {i} | {p["case_id"]} | {label_str} | {p["detection_prob"]:.4f} | '
            f'{pred_str} | {conf:.2f} | {p["azimuth_deg"]:.1f} | {p["gate_value"]:.4f} | '
            f'{storm} | {p["inference_ms"]:.1f}ms |'
        )
    lines.append('')

    lines.append('## Confusion Matrix')
    lines.append('')
    cm = confusion['confusion_matrix']
    lines.append(f'| | Predicted Event | Predicted Non-Event |')
    lines.append(f'|---|---|---|')
    lines.append(f'| **Actual Event** | TP={cm["TP"]} | FN={cm["FN"]} |')
    lines.append(f'| **Actual Non-Event** | FP={cm["FP"]} | TN={cm["TN"]} |')
    lines.append('')

    lines.append('## Metrics')
    lines.append('')
    lines.append(f'- **Accuracy:** {confusion["accuracy"]:.1%}')
    lines.append(f'- **Precision:** {confusion["precision"]:.1%}')
    lines.append(f'- **Recall:** {confusion["recall"]:.1%}')
    lines.append(f'- **F1 Score:** {confusion["f1"]:.4f}')
    lines.append(f'- **Threshold:** {confusion["threshold"]}')
    lines.append('')

    # Multitask outputs for event samples
    event_preds = [p for p in predictions if p['label_event'] == 1]
    if event_preds:
        lines.append('## Multitask Output (Event Samples Only)')
        lines.append('')
        lines.append('| Sample | True Mag | Predicted Azimuth | True Azimuth | Az Error |')
        lines.append('|--------|----------|-------------------|--------------|----------|')
        for p in event_preds:
            az_err = abs(p['azimuth_deg'] - p.get('true_azimuth', 0))
            if az_err > 180:
                az_err = 360 - az_err
            lines.append(
                f'| {p["case_id"]} | M{p["true_mag"]} | {p["azimuth_deg"]:.1f} | '
                f'{p.get("true_azimuth", 0):.1f} | {az_err:.1f} |'
            )
        lines.append('')

    lines.append('## Architecture Summary')
    lines.append('')
    lines.append('```')
    lines.append('Input: (1, 3, 128, 1440) scalogram tensor')
    lines.append('  |')
    lines.append('  v')
    lines.append('V8 Backbone: EfficientNet-B1 -> BiGRU -> SpatialGNN')
    lines.append('  |')
    lines.append('  v')
    lines.append('Cosmic Gate: Kp/Dst normalization -> storm filter')
    lines.append('  |')
    lines.append('  v')
    lines.append('V9.5 BayesianAzimuthHead:')
    lines.append('  Station Embedding (23x32)')
    lines.append('  ConditionalTemporalAttention (physics + station)')
    lines.append('  Prior Projection (360 -> 160)')
    lines.append('  Gated Fusion -> Detection + Azimuth')
    lines.append('  |')
    lines.append('  v')
    lines.append('Output: event_prob, magnitude, azimuth, gate_value')
    lines.append('```')

    report_path = output_dir / 'evaluation_report.md'
    report_path.write_text('\n'.join(lines), encoding='utf-8')
    return report_path


# ── Main ─────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description='LAWS Evaluation Pipeline')
    parser.add_argument('--cases', type=Path, default=CASES_DIR / 'test_cases.json')
    parser.add_argument('--device', type=str, default='cpu')
    parser.add_argument('--threshold', type=float, default=0.5)
    args = parser.parse_args()

    RESULTS.mkdir(parents=True, exist_ok=True)

    # Load cases
    print(f'[CASES] Loading from {args.cases}')
    with open(args.cases, 'r') as f:
        cases = json.load(f)
    print(f'[CASES] {len(cases)} test cases')

    # Load model
    model = load_v95_model(device=args.device)

    # Run inference on each case
    print(f'\n{"=" * 60}')
    print(f'RUNNING INFERENCE ON {len(cases)} CASES')
    print(f'{"=" * 60}')

    predictions = []
    total_ms = 0

    for i, case in enumerate(cases, 1):
        case_id = case.get('id', f'case_{i:03d}')
        case_type = case.get('type', 'h5')

        print(f'\n[{i}/{len(cases)}] {case_id} ({case_type})')

        try:
            if case_type == 'h5':
                x_img, x_cosmic, station, label = load_h5_case(case)
            elif case_type == 'synthetic':
                x_img, x_cosmic, station, label = load_synthetic_case(case)
            else:
                print(f'  UNKNOWN type: {case_type}, skip')
                continue

            result = run_inference(model, x_img, x_cosmic, station)
            total_ms += result['inference_ms']

            pred_event = 1 if result['detection_prob'] >= args.threshold else 0
            correct = pred_event == label['event']
            status = 'CORRECT' if correct else 'WRONG'

            pred_entry = {
                'case_id': case_id,
                'case_type': case_type,
                'station': station,
                'label_event': label['event'],
                'true_mag': label.get('magnitude', 0),
                'true_azimuth': label.get('azimuth', 0.0),
                'detection_prob': result['detection_prob'],
                'detection_class': result['detection_class'],
                'azimuth_deg': result['azimuth_deg'],
                'azimuth_sin': result['azimuth_sin'],
                'azimuth_cos': result['azimuth_cos'],
                'gate_value': result['gate_value'],
                'storm_gate': result['storm_gate'],
                'inference_ms': result['inference_ms'],
                'prediction_correct': correct,
            }
            predictions.append(pred_entry)

            print(f'  Label: {"EQ" if label["event"] else "NE"}')
            print(f'  Detection: P={result["detection_prob"]:.4f} (class={result["detection_class"]})')
            print(f'  Azimuth: {result["azimuth_deg"]:.1f}')
            print(f'  Gate: {result["gate_value"]:.4f}')
            print(f'  Status: {status} ({result["inference_ms"]:.1f}ms)')

        except Exception as e:
            print(f'  ERROR: {e}')
            import traceback
            traceback.print_exc()
            predictions.append({
                'case_id': case_id,
                'error': str(e),
                'prediction_correct': False,
            })

    # Save predictions
    pred_path = RESULTS / 'predictions.json'
    with open(pred_path, 'w') as f:
        json.dump(predictions, f, indent=2)
    print(f'\n[RESULTS] Predictions saved to {pred_path}')

    # Compute confusion matrix
    confusion = compute_confusion([p for p in predictions if 'error' not in p], args.threshold)
    confusion_path = RESULTS / 'confusion_matrix.json'
    with open(confusion_path, 'w') as f:
        json.dump(confusion, f, indent=2)
    print(f'[RESULTS] Confusion matrix saved to {confusion_path}')

    # Summary
    valid = [p for p in predictions if 'error' not in p]
    n_correct = sum(1 for p in valid if p.get('prediction_correct'))
    summary = {
        'total_cases': len(cases),
        'successful_runs': len(valid),
        'errors': len(predictions) - len(valid),
        'n_correct': n_correct,
        'accuracy': round(n_correct / len(valid), 4) if valid else 0,
        'total_latency_ms': round(total_ms, 2),
        'avg_latency_ms': round(total_ms / len(valid), 2) if valid else 0,
        'confusion': confusion,
    }
    summary_path = RESULTS / 'summary.json'
    with open(summary_path, 'w') as f:
        json.dump(summary, f, indent=2)

    # Generate report
    report_path = generate_report(predictions, confusion, RESULTS)
    print(f'[RESULTS] Report generated at {report_path}')

    # Print summary
    print(f'\n{"=" * 60}')
    print(f'EVALUATION SUMMARY')
    print(f'{"=" * 60}')
    print(f'Cases: {summary["total_cases"]}')
    print(f'Correct: {summary["n_correct"]}/{summary["successful_runs"]}')
    print(f'Accuracy: {summary["accuracy"]:.1%}')
    print(f'Avg latency: {summary["avg_latency_ms"]:.1f}ms')
    print(f'F1: {confusion["f1"]:.4f}')
    print(f'{"=" * 60}')


if __name__ == '__main__':
    main()
