"""API middleware"""

from fastapi import Request
from fastapi.middleware.cors import CORSMiddleware

async def logging_middleware(request: Request, call_next):
    """Logging middleware"""
    print(f"Request: {request.method} {request.url}")
    response = await call_next(request)
    print(f"Response status: {response.status_code}")
    return response

def setup_middleware(app):
    """Setup middleware"""
    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Logging middleware
    app.middleware("http")(logging_middleware)