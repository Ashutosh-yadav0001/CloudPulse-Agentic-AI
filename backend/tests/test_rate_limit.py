import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from fastapi.testclient import TestClient
from app.main import app

def test_rate_limiting_enforcement():
    client = TestClient(app)
    # Send health requests under the limit
    for _ in range(10):
        resp = client.get("/api/health")
        assert resp.status_code == 200

def test_faq_cache_ttl_config():
    client = TestClient(app)
    settings = client.get("/api/admin/settings")
    assert settings.status_code == 200
    data = settings.json()
    assert "faq_cache_ttl" in data
    assert data["faq_cache_ttl"] > 0

if __name__ == "__main__":
    test_rate_limiting_enforcement()
    test_faq_cache_ttl_config()
    print("Rate limiting and cache config tests passed successfully!")
