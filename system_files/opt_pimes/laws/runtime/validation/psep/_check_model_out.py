import sys, os, torch, numpy as np
sys.path = [p for p in ["/opt/pimes/v8_operational/models"] if p not in sys.path] + sys.path
from V3_Model_v8 import MultiTaskScalogramV3_v8

model = MultiTaskScalogramV3_v8(pretrained=False)
model.eval()
# Create dummy input
x = torch.randn(1, 3, 128, 1440)
c = torch.randn(1, 2)
with torch.no_grad():
    out = model(x, c)
print("Output type:", type(out))
if isinstance(out, tuple):
    print("Tuple len:", len(out))
    for i, v in enumerate(out):
        print("  [%d] shape=%s" % (i, v.shape if hasattr(v, 'shape') else "N/A"))
elif hasattr(out, 'shape'):
    print("Tensor shape:", out.shape)
print("Forward pass OK")
