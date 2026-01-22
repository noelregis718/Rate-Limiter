from config import settings
from fastapi import FastAPI
from middleware import RateLimitMiddleware
from api import api_router

app = FastAPI(
    title="Rate Limiter API : DAITA",
    description="Assignment : A thread-safe rate limiter using sliding window algorithm",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

api_v1 = FastAPI(
    title="API : v1",
    description="Version 1 of the API with rate limiting",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

api_v1.add_middleware(RateLimitMiddleware)

api_v1.include_router(api_router)

app.mount("/api/v1", api_v1)

@app.get("/")
def root():
    return {
        "service": "Rate Limiter API : DAITA",
        "version": "1.0.0",
        "rate_limit": f"{settings.max_requests_per_minute} requests per {settings.window_size_seconds} seconds",
        "available_versions": {
            "v1": "/api/v1/docs"
        },
        "main_docs": "/docs"
    }

@app.get("/health")
def health():
    return {"status": "healthy", "service": "Rate Limiter API : DAITA"}
