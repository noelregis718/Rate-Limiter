import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_extreme_concurrency_same_user():
    headers = {"X-API-Key": "stress_user_1"}
    
    def make_request():
        return client.get("/api/v1/ping", headers=headers)
    
    with ThreadPoolExecutor(max_workers=100) as executor:
        futures = [executor.submit(make_request) for _ in range(100)]
        responses = [f.result() for f in futures]
    
    success_count = sum(1 for r in responses if r.status_code == 200)
    blocked_count = sum(1 for r in responses if r.status_code == 429)
    
    assert success_count == 5, f"Expected 5 successes, got {success_count}"
    assert blocked_count == 95, f"Expected 95 blocked, got {blocked_count}"
    print(f"Extreme concurrency: {success_count} allowed, {blocked_count} blocked")


def test_multiple_users_high_concurrency():
    num_users = 50
    requests_per_user = 10
    
    def make_requests_for_user(user_id):
        headers = {"X-API-Key": f"concurrent_user_{user_id}"}
        results = []
        for _ in range(requests_per_user):
            response = client.get("/api/v1/ping", headers=headers)
            results.append(response.status_code)
        return user_id, results
    
    with ThreadPoolExecutor(max_workers=50) as executor:
        futures = [executor.submit(make_requests_for_user, i) for i in range(num_users)]
        all_results = [f.result() for f in as_completed(futures)]
    
    for user_id, statuses in all_results:
        success = sum(1 for s in statuses if s == 200)
        blocked = sum(1 for s in statuses if s == 429)
        assert success == 5, f"User {user_id}: expected 5 successes, got {success}"
        assert blocked == 5, f"User {user_id}: expected 5 blocked, got {blocked}"
    
    print(f"Multiple users ({num_users}): Each got exactly 5 allowed, 5 blocked")


def test_burst_attack_microsecond_timing():
    headers = {"X-API-Key": "burst_attacker"}
    
    responses = []
    for _ in range(20):
        responses.append(client.get("/api/v1/ping", headers=headers))
    
    success_count = sum(1 for r in responses if r.status_code == 200)
    blocked_count = sum(1 for r in responses if r.status_code == 429)
    
    assert success_count == 5, f"Burst attack: expected 5 allowed, got {success_count}"
    assert blocked_count == 15, f"Burst attack: expected 15 blocked, got {blocked_count}"
    print(f"Burst attack defense: {success_count} allowed, {blocked_count} blocked")


def test_alternating_pattern_multiple_threads():
    headers = {"X-API-Key": "alternating_user"}
    results = []
    lock = threading.Lock()
    
    def make_alternating_requests(thread_id):
        local_results = []
        for i in range(10):
            response = client.get("/api/v1/ping", headers=headers)
            local_results.append((thread_id, i, response.status_code))
            time.sleep(0.001)
        
        with lock:
            results.extend(local_results)
    
    threads = [threading.Thread(target=make_alternating_requests, args=(i,)) for i in range(5)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    
    success_count = sum(1 for _, _, status in results if status == 200)
    blocked_count = sum(1 for _, _, status in results if status == 429)
    
    assert success_count == 5, f"Alternating pattern: expected 5, got {success_count}"
    assert blocked_count == 45, f"Alternating pattern: expected 45, got {blocked_count}"
    print(f"Alternating pattern: {success_count} allowed, {blocked_count} blocked")


def test_window_boundary_concurrent():
    headers = {"X-API-Key": "boundary_user"}
    
    for _ in range(5):
        client.get("/api/v1/ping", headers=headers)
    
    response = client.get("/api/v1/ping", headers=headers)
    assert response.status_code == 429
    
    time.sleep(61)
    
    with ThreadPoolExecutor(max_workers=20) as executor:
        futures = [executor.submit(lambda: client.get("/api/v1/ping", headers=headers)) for _ in range(20)]
        responses = [f.result() for f in futures]
    
    success_count = sum(1 for r in responses if r.status_code == 200)
    assert success_count == 5, f"After window reset: expected 5, got {success_count}"
    print(f"Window boundary concurrent: {success_count} allowed after reset")


def test_lock_contention_stress():
    headers = {"X-API-Key": "contention_user"}
    errors = []
    
    def rapid_fire():
        try:
            for _ in range(100):
                client.get("/api/v1/ping", headers=headers)
        except Exception as e:
            errors.append(str(e))
    
    threads = [threading.Thread(target=rapid_fire) for _ in range(10)]
    start = time.time()
    
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    
    duration = time.time() - start
    
    assert len(errors) == 0, f"Lock contention caused errors: {errors}"
    print(f"Lock contention stress: 1000 requests across 10 threads in {duration:.2f}s, no errors")


def test_same_timestamp_collision():
    headers = {"X-API-Key": "timestamp_user"}
    
    responses = []
    for _ in range(100):
        responses.append(client.get("/api/v1/ping", headers=headers))
    
    success_count = sum(1 for r in responses if r.status_code == 200)
    
    assert success_count == 5, f"Timestamp collision: expected 5, got {success_count}"
    print(f"Timestamp collision handling: Correctly limited to 5")


if __name__ == "__main__":
    print("\n" + "="*60)
    print("CONCURRENCY & EDGE CASE TESTS")
    print("="*60 + "\n")
    
    tests = [
        test_extreme_concurrency_same_user,
        test_multiple_users_high_concurrency,
        test_burst_attack_microsecond_timing,
        test_alternating_pattern_multiple_threads,
        test_lock_contention_stress,
        test_same_timestamp_collision,
    ]
    
    for test_func in tests:
        try:
            test_func()
        except AssertionError as e:
            print(f"✗ {test_func.__name__}: {e}")
        except Exception as e:
            print(f"✗ {test_func.__name__}: ERROR - {e}")
    
    print("\n" + "="*60)
    print("ALL CONCURRENCY TESTS COMPLETED")
    print("="*60)
