import hashlib, sys
ckpt_expected = "44d96367b36b2af835eb85041991269ea2a09145b83e0ae4c1531d56b580a938"
with open("/opt/pimes/laws/checkpoints/optA/best_epoch24.pt", "rb") as f:
    h = hashlib.sha256(f.read()).hexdigest()
assert h == ckpt_expected, f"Mismatch: {h}"
print(f"Checkpoint Verified Bit-Exact: {h}")
