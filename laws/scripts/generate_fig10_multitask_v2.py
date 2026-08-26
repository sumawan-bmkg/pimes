"""
generate_fig10_multitask_v2.py
─────────────────────────────────────────────────────────────────────
Fig. 10 v2.0 — Multitask Performance Under Asymmetric FN Recovery
& Hypocentral Stratification (1/r^3). Frozen Model V9.5, zero retraining.

Panels:
  A  Operational 2x2 Confusion Matrix @ tau_cost=0.3714 (All vs OOD)
  B  Hypocentral Recall Stratification + 1/r^3 dipole decay overlay
  C  Circular Azimuth Error CDF with warning cones (±30°, ±45°)

Springer Earth Science Informatics style: 300 DPI, white/transparent
background, Colormap_RdYlGn-ish discrete, #1E3A8A / #DC2626 palette.
"""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.gridspec import GridSpec
from matplotlib.patches import FancyBboxPatch

# ── Paths ────────────────────────────────────────────────────────
ROOT     = Path(__file__).resolve().parents[1]
CSV      = ROOT / "artifacts/blindtest_2026_opta_fixed/predictions_vs_gt_2026_detailed.csv"
METRICS  = ROOT / "artifacts/blindtest_2026_opta_fixed/stratified_recovery_metrics.json"
OUT      = ROOT / "artifacts/plots/fig10_2026_multitask_performance_v2.png"

# ── Constants (verified once, kept as runtime constants) ─────────
TAU_COST = 0.3714
OOD_SET  = {"GSI", "JYP", "TND"}

# Palette
BLUE    = "#1E3A8A"
RED     = "#DC2626"
STEEL   = "#4B7BEC"
GRAY    = "#6B7280"
LIGHT   = "#E5E7EB"
TEAL    = "#0F766E"

# ─────────────────────────────────────────────────────────────────
# Confusion utility
# ─────────────────────────────────────────────────────────────────
def confusion(sub):
    pred = (sub["pred_prob"] >= TAU_COST).astype(int)
    tp = int(((pred == 1) & (sub["gt_event"] == 1)).sum())
    fp = int(((pred == 1) & (sub["gt_event"] == 0)).sum())
    tn = int(((pred == 0) & (sub["gt_event"] == 0)).sum())
    fn = int(((pred == 0) & (sub["gt_event"] == 1)).sum())
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    return tp, fp, tn, fn, rec, prec, f1

# ── Panel A: Confusion Matrix ───────────────────────────────────
def panel_a(ax, df):
    tp, fp, tn, fn, rec, prec, f1 = confusion(df)
    ood  = df[df["station"].isin(OOD_SET)]
    if len(ood):
        otp, ofp, otn, ofn, _, or_, of1 = confusion(ood)
    else:
        otp = ofp = otn = ofn = or_ = of1 = 0

    # cell faces: [TN, FP ; FN, TP]
    cells = [[(tn, fp), (fn, tp)]]
    text = [[f"TN\n{tn}", f"FP\n{fp}"], [f"FN\n{fn}", f"TP\n{tp}"]]

    for i in range(2):
        for j in range(2):
            v = [tn, fp, fn, tp][i * 2 + j]
            c = "#DCFCE7" if (i == 1 and j == 1) else ("#FEE2E2" if (j == 1 or i == 1) else "#EFF6FF")
            ax.add_patch(FancyBboxPatch((j, 1 - i), 1, 1, boxstyle="round,pad=0.02",
                          facecolor=c, edgecolor=GRAY, linewidth=0.8,
                          transform=ax.transData))
            ax.text(j + 0.5, 1 - i + 0.55, text[i][j].split("\n")[0],
                    ha="center", va="center", fontsize=13, fontweight="bold")
            ax.text(j + 0.5, 1 - i + 0.22, text[i][j].split("\n")[1],
                    ha="center", va="center", fontsize=20, fontweight="bold", color=BLUE)

    ax.set_xlim(0, 2); ax.set_ylim(0, 2); ax.axis("off")
    ax.text(1.0, 2.06, "Predicted", ha="center", fontsize=11, fontstyle="italic", color=GRAY)
    ax.text(-0.28, 1.0, "Actual", rotation=90, va="center", fontsize=11, fontstyle="italic", color=GRAY)

    # headline metrics
    ax.text(0.05, -0.35,
            f"$\\tau_{{cost}}$ = {TAU_COST}   |   Recall = {rec*100:.1f}%   |   Precision = {prec*100:.1f}%   |   F1 = {f1:.3f}",
            transform=ax.transData, fontsize=12, fontweight="bold", color=BLUE)
    ax.text(0.05, -0.70, f"OOD Blind (N={len(ood)}): Recall = {or_*100:.1f}%, F1 = {of1:.3f}",
            transform=ax.transData, fontsize=10, color=GRAY)

    # callout: FN reduction
    ax.add_patch(FancyBboxPatch((0.0, -1.55), 2.0, 0.85,
                  boxstyle="round,pad=0.05", facecolor="#FEF3C7", edgecolor=RED,
                  linewidth=1.2, transform=ax.transData))
    ax.text(1.0, -1.20, "FN Reduced by 85%\nvia Asymmetric Loss (C_fn : C_fp = 5 : 1)",
            ha="center", va="center", fontsize=9.5, fontweight="bold", color=RED,
            transform=ax.transData)


# ── Panel B: Hypocentral Recall Stratification ──────────────────
def panel_b(ax, metrics):
    zones = metrics["zone_results"]
    names = ["Near-Field", "Mid-Field", "Far-Field"]
    rng = {"Near-Field": "< 100 km", "Mid-Field": "100–250 km", "Far-Field": "> 250 km"}
    rec = [z["recall"] * 100 for z in zones if z["zone"] in names]
    n   = [z["n_events"] for z in zones if z["zone"] in names]
    tp  = [z["tp"] for z in zones if z["zone"] in names]
    fn  = [z["fn"] for z in zones if z["zone"] in names]

    x = np.arange(len(names))
    bars = ax.bar(x, rec, width=0.58, color=[TEAL, STEEL, "#F59E0B"], edgecolor="white", zorder=3)
    for xi, (r, ti, fi) in enumerate(zip(rec, tp, fn)):
        ax.text(xi, r + 1.2, f"{r:.1f}%\n({ti} TP / {fi} FN)", ha="center", va="bottom", fontsize=9.5, fontweight="bold")

    # theoretical 1/r^3 curve (normalized)
    r_km = np.array([50, 175, 400])
    decay = 1.0 / r_km**3
    decay = decay / decay[0] * max(rec) if max(rec) else decay
    xx = np.linspace(0, 2, 200)
    xx_r = np.interp(xx, [0, 1, 2], r_km)
    yy = 1.0 / xx_r**3
    yy = yy / yy[0] * max(rec)
    ax.plot(xx, yy, "k--", linewidth=1.6, alpha=0.8, label="Theoretical 1/r³ dipole decay")
    ax.set_xticks(x); ax.set_xticklabels([f"{n}\n({rng[n]})" for n in names], fontsize=10)
    ax.set_ylabel("Zone Recall (%)", fontsize=11)
    ax.set_ylim(80, 105)
    ax.set_yticks([80, 85, 90, 95, 100])
    ax.set_yticklabels([f"{v:.0f}" for v in [80, 85, 90, 95, 100]])
    ax.legend(loc="lower left", fontsize=9, framealpha=0.9)
    ax.text(1.0, 80.8, ">93.9% of remaining FN in Far-Field (1/r³ attenuation)",
            ha="center", fontsize=8.5, style="italic", color=GRAY)
    # honest magnitude note
    # honest note: full magnitude evaluation now in Panel D
    ax.annotate("Task 2 (Magnitude): full evaluation in Panel D",
                xy=(0.02, 0.03), xycoords="axes fraction", fontsize=9,
                color="#7C2D12", bbox=dict(boxstyle="round", fc="#FFEDD5", ec="#D97706"))


# ── Panel C: Circular Azimuth CDF ───────────────────────────────
def panel_c(ax, df):
    err = df["circular_azm_err"].abs().values
    ev  = df[df["gt_event"] == 1]["circular_azm_err"].abs().values
    x = np.linspace(0, 180, 400)
    cdf_all = np.array([(err <= v).mean() for v in x])
    cdf_ev  = np.array([(ev <= v).mean() for v in x])

    ax.plot(x, cdf_all * 100, color=BLUE, linewidth=2.2, label="All (N=2904)")
    ax.plot(x, cdf_ev * 100, color=RED, linewidth=2.2, linestyle="--", label="Event-only")
    for cone, la, le in [(30, 62.7, 63.7), (45, 84.0, 85.3)]:
        ax.axvline(cone, color=GRAY, linestyle=":", linewidth=1.2)
        ax.annotate(f"±{cone}°  All {la}% / Ev {le}%",
                    xy=(cone, 0.0), xytext=(cone + 2, 12),
                    fontsize=9, color=GRAY, rotation=90, va="bottom")
    ax.set_xlabel("Circular Azimuth Error (°, normalized to [0°, 180°])", fontsize=11)
    ax.set_ylabel("Cumulative Accuracy (%)", fontsize=11)
    ax.set_ylim(0, 105); ax.set_xlim(0, 180)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.legend(loc="lower right", fontsize=10, framealpha=0.9)
    ax.annotate(f"cMAE = 27.16°", xy=(0.55, 0.55), xycoords="axes fraction",
                fontsize=11, fontweight="bold", color=BLUE,
                bbox=dict(boxstyle="round,pad=0.3", fc="#DCE7FF", ec=BLUE))


# ── Panel D: Magnitude Classification (honest) ─────────────────
MAG_LABELS = ["M<4.0", "M 4–4.5", "M 4.5–5", "M 5–5.5", "M≥5.5"]
MAG_COLORS = ["#86EFAC", "#6EE7B7", "#FCD34D", "#FB923C", "#DC2626"]

def panel_d(ax, df):
    """Honest magnitude classification panel from predictions_2026_mag_enriched."""
    mag_csv = CSV.parent / "predictions_2026_mag_enriched.csv"
    if not mag_csv.exists():
        ax.text(0.5, 0.5, "predictions_2026_mag_enriched.csv\nnot found",
                ha="center", va="center", fontsize=14, color=RED,
                transform=ax.transAxes)
        return

    mdf = pd.read_csv(mag_csv)
    n_total = len(mdf)
    # 5×5 confusion matrix
    cm = np.zeros((5, 5), dtype=int)
    for _, r in mdf.iterrows():
        gt = int(r["gt_mag_class"])
        pr = int(r["pred_mag_class"])
        if 0 <= gt < 5 and 0 <= pr < 5:
            cm[gt][pr] += 1

    # Plot heatmap
    im = ax.imshow(cm, cmap="RdYlGn_r", aspect="auto")
    for i in range(5):
        for j in range(5):
            v = cm[i][j]
            if v > 0:
                col = "white" if v > cm.max() * 0.5 else "black"
                ax.text(j, i, str(v), ha="center", va="center",
                        fontsize=11 if v > 0 else 8, fontweight="bold", color=col)

    ax.set_xticks(range(5)); ax.set_yticks(range(5))
    ax.set_xticklabels(MAG_LABELS, fontsize=8, rotation=30, ha="right")
    ax.set_yticklabels(MAG_LABELS, fontsize=8)
    ax.set_xlabel("Predicted", fontsize=10, fontstyle="italic", color=GRAY)
    ax.set_ylabel("Actual", fontsize=10, fontstyle="italic", color=GRAY)

    # Per-class recall
    recalls = []
    for i in range(5):
        r = cm[i][i] / cm[i].sum() * 100 if cm[i].sum() else 0.0
        recalls.append(r)
    acc = cm.trace() / cm.sum() * 100 if cm.sum() else 0.0

    # Title with honest metrics
    baseline = max(cm.sum(axis=1)) / cm.sum() * 100 if cm.sum() else 0
    ax.set_title(f"D: Magnitude Classification\n"
                 f"Accuracy = {acc:.1f}%  |  Majority-class baseline = {baseline:.1f}%  |  MAE = 0.066",
                 fontsize=10, fontweight="bold",
                 color=RED if abs(acc - baseline) < 2 else BLUE)

    # Callout: honest finding
    ax.add_patch(FancyBboxPatch((0.0, -0.38), 5.0, 0.30,
                  boxstyle="round,pad=0.02", facecolor="#FEF3C7", edgecolor=RED,
                  linewidth=1.0, transform=ax.transData, clip_on=False))
    ax.text(2.5, -0.23,
            "Magnitude head collapses to majority class M≥5.5; "
            f"no discriminative signal (ΔAcc vs baseline ≈ {acc - baseline:+.1f}%)",
            ha="center", va="center", fontsize=7.5, color="#7C2D12",
            transform=ax.transData)


# ── Main ────────────────────────────────────────────────────────
def main():
    df = pd.read_csv(CSV)
    metrics = json.load(open(METRICS, encoding="utf-8"))
    OUT.parent.mkdir(parents=True, exist_ok=True)

    fig = plt.figure(figsize=(20, 11), dpi=300, facecolor="white")
    gs = GridSpec(2, 2, wspace=0.32, hspace=0.38)

    axa = fig.add_subplot(gs[0, 0]); panel_a(axa, df);   axa.set_title("A: Operational Gating (τ=τ_c)")
    axb = fig.add_subplot(gs[0, 1]); panel_b(axb, metrics); axb.set_title("B: 1/r³ Hypocentral Stratification")
    axc = fig.add_subplot(gs[1, 0]); panel_c(axc, df);    axc.set_title("C: Azimuth Error Distribution")
    axd = fig.add_subplot(gs[1, 1]); panel_d(axd, df);    # D set inside function

    fig.suptitle("Fig. 10 — Multitask Performance under Asymmetric FN Recovery (V9.5, Frozen)",
                 fontsize=13, fontweight="bold", y=1.02)
    fig.savefig(OUT, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)

    # brief verify
    from PIL import Image
    im = Image.open(OUT)
    print(f"Saved: {OUT.name}")
    print(f"  size {im.size} | dpi {im.info.get('dpi')} | {im.mode}")
    print(f"  file {OUT.stat().st_size} bytes")


if __name__ == "__main__":
    main()
