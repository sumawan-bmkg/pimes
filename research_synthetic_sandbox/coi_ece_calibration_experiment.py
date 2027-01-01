"""Isolated COI sensitivity audit & post-prediction probability calibration (ECE) experiment.

STRICT ISOLATION:
- Pure synthetic unit test (SYNTHETIC_UNIT_SELF_TEST_ONLY_NO_POCC_WRITES).
- Does NOT touch DB `pocc`, production code, or guardrails.
- Preserves original baseline files intact for reproducibility.
"""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit, logit
from scipy.stats import wasserstein_distance
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from storm_conditioning_gate import assert_not_static_cosmic_fallback, compute_coi_mask
from generative_models_skeleton import generate_physics_residual_ulf, SyntheticULFConfig
from validation_metrics_suite import brier_and_ece, mmd_rbf, pr_auc_binary, zh_polarization_ratio

OUT = Path(__file__).resolve().parent


def coi_sensitivity_audit() -> list[dict]:
    """Compare valid COI fraction on central target window across lengths & reflection padding."""
    periods = np.linspace(10.0, 100.0, 16)
    e_fold = np.sqrt(2.0)
    results = []
    for n_win in (128, 256, 512, 1024):
        m_raw = compute_coi_mask(len(periods), n_win, periods, dt_sec=1.0, e_folding=e_fold)
        frac_raw = float(np.mean(m_raw))
        max_p_center_raw = float((n_win // 2) / e_fold)

        # Reflection padding extends edge distance symmetrically; evaluate valid COI ONLY on central original window
        # Note: Reflection reduces edge amplitude discontinuity but does NOT invent new low-frequency independent cycles;
        # we report BOTH effective padded mask and strict unpadded mask transparently.
        pad = n_win // 2
        m_pad_full = compute_coi_mask(len(periods), n_win + 2 * pad, periods, dt_sec=1.0, e_folding=e_fold)
        m_pad_central = m_pad_full[:, pad:pad + n_win]
        frac_pad_eff = float(np.mean(m_pad_central))

        results.append({
            "window_len_s": n_win,
            "coi_valid_frac_strict_unpadded": round(frac_raw, 4),
            "coi_valid_frac_reflect_padded_eff": round(frac_pad_eff, 4),
            "max_valid_period_center_s": round(max_p_center_raw, 2),
        })
    return results


def fit_temperature_scaling(probs_cal: np.ndarray, y_cal: np.ndarray) -> float:
    p = np.clip(probs_cal, 1e-4, 1.0 - 1e-4)
    z = logit(p)
    def nll(log_t):
        t = np.exp(log_t[0])
        q = np.clip(expit(z / t), 1e-7, 1.0 - 1e-7)
        return -float(np.mean(y_cal * np.log(q) + (1.0 - y_cal) * np.log(1.0 - q)))
    res = minimize(nll, x0=[0.0], method="BFGS")
    return float(np.exp(res.x[0]))


def fit_platt_scaling(probs_cal: np.ndarray, y_cal: np.ndarray) -> tuple[float, float]:
    p = np.clip(probs_cal, 1e-4, 1.0 - 1e-4)
    z = logit(p)
    def nll(params):
        a, b = params
        q = np.clip(expit(a * z + b), 1e-7, 1.0 - 1e-7)
        return -float(np.mean(y_cal * np.log(q) + (1.0 - y_cal) * np.log(1.0 - q)))
    res = minimize(nll, x0=[1.0, 0.0], method="BFGS")
    return float(res.x[0]), float(res.x[1])


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(65536), b""):
            h.update(ch)
    return h.hexdigest()


def main():
    # Confirm static fallback guard still blocks (2.7, -12.0)
    fallback_blocked = False
    try:
        assert_not_static_cosmic_fallback([2.7] * 5, [-12.0] * 5)
    except RuntimeError:
        fallback_blocked = True
    assert fallback_blocked

    # 1. COI Sensitivity Audit
    coi_rows = coi_sensitivity_audit()

    # 2. Separate calibration vs held-out test split (synthetic unit only)
    rng = np.random.default_rng(20261230)
    n_cal, n_test = 160, 160
    n_tot = n_cal + n_test
    mags = rng.uniform(4.0, 6.2, size=n_tot)
    kp = rng.uniform(0.5, 7.5, size=n_tot)
    dst = -rng.uniform(5.0, 160.0, size=n_tot)
    assert_not_static_cosmic_fallback(kp, dst)

    ref = generate_physics_residual_ulf(n_tot, mags, kp, dst, SyntheticULFConfig(seed=101))
    cand = generate_physics_residual_ulf(n_tot, mags, kp, dst, SyntheticULFConfig(seed=202))
    zh_ref = zh_polarization_ratio(ref["Z"], ref["H"], ref["D"])
    zh_cand = zh_polarization_ratio(cand["Z"], cand["H"], cand["D"])
    y_all = ref["label_rare"]

    # Uncalibrated raw score aligned with baseline mapping
    p_raw_all = np.clip((zh_ref - 0.30) / 1.20, 0.01, 0.99)
    p_cal, y_cal = p_raw_all[:n_cal], y_all[:n_cal]
    p_tst, y_tst = p_raw_all[n_cal:], y_all[n_cal:]

    # Baseline (uncalibrated) on test split
    brier_raw, ece_raw = brier_and_ece(y_tst, p_tst, n_bins=5)
    pr_raw = pr_auc_binary(y_tst, p_tst)

    # Temperature scaling fit on cal split, evaluated on test split
    temp = fit_temperature_scaling(p_cal, y_cal)
    p_tst_temp = np.clip(expit(logit(np.clip(p_tst, 1e-4, 1 - 1e-4)) / temp), 1e-6, 1 - 1e-6)
    brier_temp, ece_temp = brier_and_ece(y_tst, p_tst_temp, n_bins=5)
    pr_temp = pr_auc_binary(y_tst, p_tst_temp)

    # Platt scaling fit on cal split, evaluated on test split
    a_pl, b_pl = fit_platt_scaling(p_cal, y_cal)
    p_tst_platt = np.clip(expit(a_pl * logit(np.clip(p_tst, 1e-4, 1 - 1e-4)) + b_pl), 1e-6, 1 - 1e-6)
    brier_platt, ece_platt = brier_and_ece(y_tst, p_tst_platt, n_bins=5)
    pr_platt = pr_auc_binary(y_tst, p_tst_platt)

    # Distributional metrics (synthetic ref vs cand on test split)
    feat_ref = np.column_stack([zh_ref[n_cal:], np.std(ref["H"][n_cal:], axis=1), np.std(ref["Z"][n_cal:], axis=1)])
    feat_cand = np.column_stack([zh_cand[n_cal:], np.std(cand["H"][n_cal:], axis=1), np.std(cand["Z"][n_cal:], axis=1)])
    mmd_val = mmd_rbf(feat_ref, feat_cand)
    wass_val = float(wasserstein_distance(zh_ref[n_cal:], zh_cand[n_cal:]))

    summary = {
        "mode": "SYNTHETIC_UNIT_SELF_TEST_ONLY_NO_POCC_WRITES",
        "static_fallback_guard_blocked_2_7_neg12": fallback_blocked,
        "coi_root_cause": (
            "Baseline n_times=128s, dt=1.0s yields max t_edge=64s -> max COI period = 64/sqrt(2) = 45.25s, "
            "so periods 46-100s in [10, 100]s are masked out (0.1641 valid)."
        ),
        "coi_sensitivity": coi_rows,
        "calibration_split": {"n_cal": n_cal, "n_test": n_test, "rare_cal": int(np.sum(y_cal)), "rare_test": int(np.sum(y_tst))},
        "calibration_results_on_test_split": {
            "uncalibrated": {"pr_auc": round(pr_raw, 4), "brier": round(brier_raw, 4), "ece": round(ece_raw, 4)},
            "temperature_scaling": {"T": round(temp, 4), "pr_auc": round(pr_temp, 4), "brier": round(brier_temp, 4), "ece": round(ece_temp, 4)},
            "platt_scaling": {"a": round(a_pl, 4), "b": round(b_pl, 4), "pr_auc": round(pr_platt, 4), "brier": round(brier_platt, 4), "ece": round(ece_platt, 4)},
        },
        "distributional_ref_vs_cand": {"mmd_rbf": round(mmd_val, 6), "wasserstein_zh": round(wass_val, 6)},
    }

    (OUT / "coi_ece_calibration_report.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    with open(OUT / "coi_ece_calibration_summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["section", "label", "metric_1", "metric_2", "metric_3"])
        for r in coi_rows:
            w.writerow(["COI", f"win={r['window_len_s']}s", f"strict={r['coi_valid_frac_strict_unpadded']}", f"reflect_eff={r['coi_valid_frac_reflect_padded_eff']}", f"maxP={r['max_valid_period_center_s']}s"])
        for k, v in summary["calibration_results_on_test_split"].items():
            w.writerow(["CAL", k, f"pr_auc={v['pr_auc']}", f"brier={v['brier']}", f"ece={v['ece']}"])

    # Render crisp 300 DPI 2-panel figure
    plt.rcParams.update({"font.family": "DejaVu Sans", "axes.edgecolor": "#334155", "axes.linewidth": 0.9})
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.4), dpi=300, facecolor="white")
    fig.subplots_adjust(left=0.07, right=0.96, top=0.80, bottom=0.17, wspace=0.28)
    fig.suptitle(
        "Sandbox Riset Sintetis — Sensitivitas COI & Kalibrasi Probabilitas (ECE / Brier)",
        fontsize=13.2, fontweight="bold", color="#0f172a", y=0.945
    )
    fig.text(0.5, 0.885,
             "SYNTHETIC_UNIT_SELF_TEST_ONLY_NO_POCC_WRITES  |  Split terpisah: n_cal=160, n_test=160  |  Guard fallback (2.7, -12.0): BLOCKED",
             ha="center", fontsize=8.7, color="#475569")

    # Panel A: COI valid fraction
    wl = [str(r["window_len_s"]) + "s" for r in coi_rows]
    f_str = [r["coi_valid_frac_strict_unpadded"] for r in coi_rows]
    f_pad = [r["coi_valid_frac_reflect_padded_eff"] for r in coi_rows]
    x1 = np.arange(len(wl))
    w1 = 0.35
    b1 = ax1.bar(x1 - w1/2, f_str, w1, label="Strict Unpadded COI", color="#2563eb", edgecolor="#1e3a8a", lw=0.7)
    b2 = ax1.bar(x1 + w1/2, f_pad, w1, label="Reflect-Padded (eff., transparan)", color="#0d9488", edgecolor="#134e4a", lw=0.7)
    ax1.set_ylim(0, 1.30)
    ax1.set_xticks(x1)
    ax1.set_xticklabels(wl, fontsize=8.8)
    ax1.set_xlabel("Panjang Jendela Waktu (dt = 1,0 s)", fontsize=9.2, fontweight="bold")
    ax1.set_ylabel("Fraksi Valid COI (periode 10–100 s)", fontsize=9.2, fontweight="bold")
    ax1.set_title("A. Sensitivitas Cakupan Cone of Influence (COI)", fontsize=10.3, fontweight="bold", loc="left", pad=8)
    ax1.grid(axis="y", ls="--", alpha=0.4)
    ax1.legend(loc="upper left", fontsize=8.0, frameon=True, facecolor="#f8fafc")
    for b in list(b1) + list(b2):
        h = b.get_height()
        ax1.text(b.get_x()+b.get_width()/2, h+0.025, f"{h:.3f}", ha="center", va="bottom", fontsize=7.4, fontweight="bold")

    # Panel B: ECE & Brier before vs after calibration
    clbl = ["Uncalibrated\n(Baseline)", f"Temp Scaling\n(T={temp:.2f})", "Platt Scaling\n(a, b)"]
    eces = [ece_raw, ece_temp, ece_platt]
    briers = [brier_raw, brier_temp, brier_platt]
    x2 = np.arange(len(clbl))
    w2 = 0.34
    c1 = ax2.bar(x2 - w2/2, eces, w2, label="ECE (↓ lebih baik)", color="#ea580c", edgecolor="#9a3412", lw=0.7)
    c2 = ax2.bar(x2 + w2/2, briers, w2, label="Brier Score (↓ lebih baik)", color="#0f172a", edgecolor="#0f172a", lw=0.7)
    ax2.set_ylim(0, max(eces + briers) * 1.32)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(clbl, fontsize=8.8)
    ax2.set_ylabel("Galat Kalibrasi", fontsize=9.2, fontweight="bold")
    ax2.set_title("B. Penurunan ECE & Brier Score pada Test Split Sintetis", fontsize=10.3, fontweight="bold", loc="left", pad=8)
    ax2.grid(axis="y", ls="--", alpha=0.4)
    ax2.legend(loc="upper right", fontsize=8.0, frameon=True, facecolor="#f8fafc")
    for b in list(c1) + list(c2):
        h = b.get_height()
        ax2.text(b.get_x()+b.get_width()/2, h+0.006, f"{h:.4f}", ha="center", va="bottom", fontsize=7.6, fontweight="bold")

    fig.text(0.5, 0.032,
             "Catatan: Metrik pada gambar ini murni pengujian unit sintetis (BUKAN performa operasional DB pocc). "
             "Reflection padding hanya memperhalus tepi dan tidak menciptakan informasi siklus frekuensi rendah baru.",
             ha="center", fontsize=7.9, color="#475569")

    png_path = OUT / "diagram_kalibrasi_coi_ece_300dpi.png"
    fig.savefig(png_path, dpi=300, facecolor="white")
    plt.close(fig)

    # Update MANIFES_SANDBOX_SINTETIS.md
    files = sorted(p for p in OUT.iterdir() if p.is_file() and p.name not in ("MANIFES_SANDBOX_SINTETIS.md", "DRAF_BLOK_MANIFES_EVIDEN_DISERTASI.md"))
    lines = [
        "# Manifes Sandbox Riset Sintetis Terisolasi — PIMES V9.5-R",
        "",
        "**Waktu Pembaruan:** `2026-12-30` (pasca-kalibrasi COI/ECE unit sintetis)  ",
        "**Isolasi:** Zero DB writes to `pocc`, zero changes to `M0_QUORUM_THRESHOLD = 4` or `parse_mode: \"HTML\"`.",
        "",
        "| Berkas | Ukuran (Byte) | SHA-256 |",
        "|---|---:|---|",
    ]
    for fp in files:
        lines.append(f"| `{fp.name}` | `{fp.stat().st_size}` | `{sha256(fp)}` |")
    man = OUT / "MANIFES_SANDBOX_SINTETIS.md"
    man.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Draft block for master manifest (Task 3)
    draft_path = OUT / "DRAF_BLOK_MANIFES_EVIDEN_DISERTASI.md"
    draft_lines = [
        "## Sinkronisasi Eviden Tambahan — PIMES V9.5-R (2026-12-30, Draf Siap Tempel)",
        "",
        "> *Draf ini tidak menimpa `d:\\opt\\pimes\\laporan\\MANIFES_EVIDEN_DISERTASI.md` secara otomatis.*",
        "",
        "### Hash Manifes & Laporan Terverifikasi (`[FAKTA TERVERIFIKASI]`)",
        "- Paket Bab IV (`MANIFES_PAKET_BAB4_V95R.md`): `01281326b88739ebe1d1d7cd7996a7db62f5faea0bacfcdfde536de212106eec`",
        "- Revisi Bab IV (`04_revisi_bab4_pimes_v95r_dan_rencana_migrasi.md`): `061c7f07ba361a2df7fd8c9863e880d28add19351d2951d27dfd49dffba36c51`",
        "- Rekonsiliasi P0–P2 (`05_rekonsiliasi_loco_dan_pre_migration_p0_p2.md`): `50a0ce200dfb9c1d01aa07b264b88c8aca8c4234e12a5acaf0674811da9e6aaf`",
        "- Paket Uji A–D (`MANIFES_UJI_PENGUJI_AD.md`): `3bcacbe67dbe0231380ff0a9870eda7dfca0565cfa006aa47843b16310c75e3e`",
        "- Sandbox Sintetis baseline: `5fe8b2b87954eef1e531dfe0a6e8bf627414ecf305ea96c3e1eb3a47a27c0bae`",
        f"- Sandbox Sintetis pasca-kalibrasi COI/ECE (`MANIFES_SANDBOX_SINTETIS.md`): `{sha256(man)}`",
        "",
        "### Item Pasca-Sidang (`[BELUM TERVERIFIKASI / PERLU TINDAKAN MANUAL]`)",
        "- [ ] `pg_dump -Fc` + SHA-256 `public.warning_ground_truth_matches`.",
        "- [ ] Deduplikasi terkendali `PENDING`/`UNMATCHED` dan pemasangan `UNIQUE NULLS NOT DISTINCT` / indeks parsial `WHERE bmkg_event_id IS NULL` (PostgreSQL `16.16`).",
        "- [ ] Ingest `public.geomagnetic_space_weather_daily` (0 baris) dan arsip *waveform* 1 Hz.",
        "- [ ] Perbaikan writer `events.peak_probability` (6 baris `0.0` pada `b1b078` & `d3750a`).",
        "- [ ] Evaluasi TSTR & kalibrasi probabilitas pada *holdout* riil terkalibrasi.",
    ]
    draft_path.write_text("\n".join(draft_lines) + "\n", encoding="utf-8")

    print(json.dumps(summary, indent=2))
    print(f"NEW_MANIFEST_SHA256={sha256(man)}")
    print(f"DRAFT_BLOCK_SHA256={sha256(draft_path)}")


if __name__ == "__main__":
    main()
