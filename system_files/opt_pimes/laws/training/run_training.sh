#!/bin/bash
# ============================================================
# V9.5 Detection Head Recovery — Training Launcher
# ============================================================
# Steps:
#   1. Generate label catalog (REQUIRED first run)
#   2. Train detection head (freeze backbone)
#   3. Evaluate on test set
# ============================================================

set -e

# ── Paths ────────────────────────────────────────────────────────
PIMES_ROOT="d:/opt/pimes/laws"
cd "$PIMES_ROOT" || exit 1

# ── Conda / Environment ─────────────────────────────────────────
# Uncomment if using conda:
# source /opt/conda/etc/profile.d/conda.sh
# conda activate pimes-prod

export CUDA_VISIBLE_DEVICES=0

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
LOG_DIR="logs/training_v95_${TIMESTAMP}"
mkdir -p "$LOG_DIR" checkpoints/retrained training/metrics

# ── Step 1: Generate label catalog ──────────────────────────────
echo "═══════════════════════════════════════════════════════════════"
echo "STEP 1: Generating label catalog..."
echo "═══════════════════════════════════════════════════════════════"

python training/label_catalog.py \
    --data_root "$PIMES_ROOT/h5" \
    --output "$PIMES_ROOT/training/labels_catalog.csv" \
    --force \
    2>&1 | tee "${LOG_DIR}/catalog_${TIMESTAMP}.log"

echo ""
echo "Step 1 complete. Catalog at training/labels_catalog.csv"
echo ""

# ── Step 2: Train detection head ────────────────────────────────
echo "═══════════════════════════════════════════════════════════════"
echo "STEP 2: Training detection head (freeze backbone, focal loss)"
echo "═══════════════════════════════════════════════════════════════"

python training/train_v95.py \
    --config training/config_v95.py \
    --log_dir "$LOG_DIR" \
    2>&1 | tee "${LOG_DIR}/training_${TIMESTAMP}.log"

echo ""
echo "Step 2 complete. Checkpoints at checkpoints/retrained/"
echo ""

# ── Step 3: Evaluate ────────────────────────────────────────────
echo "═══════════════════════════════════════════════════════════════"
echo "STEP 3: Evaluating best checkpoint on test set"
echo "═══════════════════════════════════════════════════════════════"

# Find the best checkpoint (lowest val_loss)
BEST_CKPT=$(ls -t checkpoints/retrained/best_epoch*.pt 2>/dev/null | head -1)

if [ -z "$BEST_CKPT" ]; then
    echo "ERROR: No best checkpoint found in checkpoints/retrained/"
    echo "Falling back to latest.pt"
    BEST_CKPT="checkpoints/retrained/latest.pt"
fi

echo "Using checkpoint: $BEST_CKPT"

python training/evaluate_v95.py \
    --checkpoint "$BEST_CKPT" \
    --split test \
    --save_dir training/metrics \
    2>&1 | tee "${LOG_DIR}/eval_${TIMESTAMP}.log"

echo ""
echo "═══════════════════════════════════════════════════════════════"
echo "COMPLETE"
echo "  Catalog:   training/labels_catalog.csv"
echo "  Models:    checkpoints/retrained/"
echo "  Metrics:   training/metrics/metrics_v95.json"
echo "  Plots:     training/metrics/*.png"
echo "  Logs:      ${LOG_DIR}/"
echo "═══════════════════════════════════════════════════════════════"
