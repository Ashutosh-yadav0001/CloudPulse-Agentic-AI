import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from fastapi.testclient import TestClient
from app.main import app

def test_performance_endpoint():
    client = TestClient(app)
    resp = client.get("/api/performance")
    assert resp.status_code == 200
    data = resp.json()
    assert "average_latency_ms" in data
    assert "first_token_latency_ms" in data
    assert "runs" in data
    assert len(data["runs"]) > 0

if __name__ == "__main__":
    test_performance_endpoint()
    print("Performance endpoint test passed successfully!")
