import sys, os, inspect
sys.path = [p for p in [
    "/opt/pimes/laws/preprocessing_bundle/core",
    "/opt/pimes/laws/preprocessing_bundle/data_fetching",
    "/opt/pimes/deployv8/deploy/scripts/preprocessing"
] if p not in sys.path] + sys.path
from tensor_generator import V2TensorGenerator
tg = V2TensorGenerator()
print("has generate_tensor:", hasattr(tg, "generate_tensor"))
print("has generate:", hasattr(tg, "generate"))
print("has __call__:", callable(tg))
if hasattr(tg, "generate_tensor"):
    sig = inspect.signature(tg.generate_tensor)
    print("generate_tensor sig:", sig)
if hasattr(tg, "generate"):
    sig = inspect.signature(tg.generate)
    print("generate sig:", sig)
print("all methods:", [m for m in dir(tg) if not m.startswith("_")])
