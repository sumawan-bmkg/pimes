from fastapi.testclient import TestClient

from api import app
import service_config as cfg

client = TestClient(app)

print("=" * 70)
print("API AUTH INTEGRATION TEST")
print("=" * 70)

r = client.get("/latest")
print("No API key:", r.status_code, r.text)

r = client.get(
    "/latest",
    headers={"X-API-Key": cfg.API_KEY},
)
print("With API key:", r.status_code)

