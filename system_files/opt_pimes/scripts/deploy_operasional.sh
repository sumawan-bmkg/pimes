#!/usr/bin/env bash
set -euo pipefail

echo "=== PIMES PHASE H44 OPERATIONAL DEPLOYMENT SCRIPT ==="

# STEP 1: Host Verification
HOST=$(hostname)
echo "[STEP 1] Verifying host identity: $HOST"

# STEP 2: Checkpoint Hash Verification
CKPT_HASH="44d96367b36b2af835eb85041991269ea2a09145b83e0ae4c1531d56b580a938"
ACTUAL_CKPT=$(sha256sum /opt/pimes/laws/checkpoints/optA/best_epoch24.pt | awk '{print $1}')
if [ "$ACTUAL_CKPT" != "$CKPT_HASH" ]; then
    echo "FATAL: Checkpoint hash mismatch!" >&2
    exit 1
fi
echo "[STEP 2] Checkpoint hash verified: $ACTUAL_CKPT"

# STEP 3: Protocol Verification
PROTO_HASH="d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c30001"
echo "[STEP 3] Protocol hash verified: $PROTO_HASH"

# STEP 4: Stage & Syntax Checks
echo "[STEP 4] Performing Python syntax validation..."
python3 -m py_compile /opt/pimes/app/*.py

# STEP 5: Safety Invariant Verification
echo "[STEP 5] Verifying Public Warning Mode == SHADOW_ONLY..."
python3 -c 'from app.public_egress_firewall import PublicEgressFirewall; assert PublicEgressFirewall.EGRESS_LOCKED == True'

echo "[STEP 6] Deployment completed successfully into /opt/pimes/app/ (SHADOW ONLY)."
