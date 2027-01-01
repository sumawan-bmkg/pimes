from auth import verify_api_key
import service_config as cfg


print("=" * 70)
print("AUTH TEST")
print("=" * 70)

try:
    verify_api_key(cfg.API_KEY)
    print("Valid API key: PASSED")
except Exception as exc:
    print(f"Unexpected failure: {exc}")
    raise

try:
    verify_api_key("invalid-key")
except Exception:
    print("Invalid API key rejected: PASSED")
else:
    raise RuntimeError("Invalid API key should have been rejected")

print("\nAuthentication test PASSED")

