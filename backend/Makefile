server:
	uvicorn main:app --reload --host 0.0.0.0 --port 8000

test-rate-limiter:
	pytest test_rate_limiter.py -v

test-concurrency:
	pytest test_concurrency.py -v

test-all:
	pytest test_*.py -v
