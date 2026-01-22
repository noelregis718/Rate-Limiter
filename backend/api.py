from fastapi import APIRouter
from config import settings

api_router = APIRouter()

@api_router.get("/ping")
def ping():
    return {"message": "pong"}

@api_router.get("/status")
def status():
    return {
        "status": "operational",
        "rate_limit": {
            "max_requests": settings.max_requests_per_minute,
            "window_seconds": settings.window_size_seconds
        }
    }
