import time
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_missing_api_key():
    response = client.get("/api/v1/ping")
    assert response.status_code == 400
    assert "Missing X-API-Key" in response.json()["detail"]


def test_allows_requests_under_limit():
    headers = {"X-API-Key": "user1"}

    for _ in range(5):
        response = client.get("/api/v1/ping", headers=headers)
        assert response.status_code == 200

    response = client.get("/api/v1/ping", headers=headers)
    assert response.status_code == 429
    assert "Rate limit exceeded" in response.json()["detail"]


def test_resets_after_window():
    headers = {"X-API-Key": "user2"}

    for _ in range(5):
        response = client.get("/api/v1/ping", headers=headers)
        assert response.status_code == 200

    response = client.get("/api/v1/ping", headers=headers)
    assert response.status_code == 429

    time.sleep(61)

    response = client.get("/api/v1/ping", headers=headers)
    assert response.status_code == 200


def test_isolated_users():
    headers1 = {"X-API-Key": "userA"}
    headers2 = {"X-API-Key": "userB"}

    for _ in range(5):
        assert client.get("/api/v1/ping", headers=headers1).status_code == 200

    assert client.get("/api/v1/ping", headers=headers1).status_code == 429

    assert client.get("/api/v1/ping", headers=headers2).status_code == 200


def test_sliding_window_behavior():
    headers = {"X-API-Key": "user3"}

    for _ in range(3):
        response = client.get("/api/v1/ping", headers=headers)
        assert response.status_code == 200

    time.sleep(30)

    for _ in range(2):
        response = client.get("/api/v1/ping", headers=headers)
        assert response.status_code == 200

    response = client.get("/api/v1/ping", headers=headers)
    assert response.status_code == 429


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    assert "service" in response.json()
    assert "rate_limit" in response.json()


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_status_endpoint():
    headers = {"X-API-Key": "status_user"}
    response = client.get("/api/v1/status", headers=headers)
    assert response.status_code == 200
    assert "status" in response.json()
    assert "rate_limit" in response.json()


def test_concurrent_requests_safety():
    import concurrent.futures
    
    headers = {"X-API-Key": "concurrent_user"}
    
    def make_request():
        return client.get("/api/v1/ping", headers=headers)
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(make_request) for _ in range(10)]
        responses = [f.result() for f in futures]
    
    success_count = sum(1 for r in responses if r.status_code == 200)
    blocked_count = sum(1 for r in responses if r.status_code == 429)
    
    assert success_count == 5
    assert blocked_count == 5
