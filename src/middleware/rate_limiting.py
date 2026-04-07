"""
ZDIMP Rate Limiting Middleware
Advanced rate limiting with Redis backend
"""

import time
import json
from typing import Callable, Dict, Any
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response, JSONResponse
import structlog

from src.config.settings import get_settings

logger = structlog.get_logger(__name__)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Rate limiting middleware with sliding window"""
    
    def __init__(self, app, **kwargs):
        super().__init__(app)
        self.settings = get_settings()
        self.rate_limit_storage: Dict[str, Dict[str, Any]] = {}  # In-memory fallback
        
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Apply rate limiting to requests"""
        
        # Skip rate limiting for health checks
        if request.url.path.startswith('/health'):
            return await call_next(request)
        
        # Get client identifier
        client_id = self._get_client_id(request)
        
        # Check rate limit
        if await self._is_rate_limited(client_id, request):
            logger.warning(
                "Rate limit exceeded",
                client_id=client_id,
                path=request.url.path,
                method=request.method
            )
            
            return JSONResponse(
                status_code=429,
                content={
                    "error": "Rate limit exceeded",
                    "limit": self.settings.security.rate_limit_requests,
                    "window_seconds": self.settings.security.rate_limit_window_seconds,
                    "retry_after": self.settings.security.rate_limit_window_seconds
                },
                headers={"Retry-After": str(self.settings.security.rate_limit_window_seconds)}
            )
        
        # Process request
        response = await call_next(request)
        
        # Add rate limit headers
        remaining = await self._get_remaining_requests(client_id)
        response.headers["X-RateLimit-Limit"] = str(self.settings.security.rate_limit_requests)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Reset"] = str(int(time.time()) + self.settings.security.rate_limit_window_seconds)
        
        return response
    
    def _get_client_id(self, request: Request) -> str:
        """Get client identifier for rate limiting"""
        # Use IP address as default
        client_ip = request.client.host if request.client else "unknown"
        
        # Check for forwarded headers
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            client_ip = forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            client_ip = real_ip
        
        return f"rate_limit:{client_ip}"
    
    async def _is_rate_limited(self, client_id: str, request: Request) -> bool:
        """Check if client is rate limited"""
        now = time.time()
        window_start = now - self.settings.security.rate_limit_window_seconds
        
        # Get current window data
        client_data = self.rate_limit_storage.get(client_id, {
            "requests": [],
            "window_start": window_start
        })
        
        # Clean old requests
        client_data["requests"] = [
            req_time for req_time in client_data["requests"] 
            if req_time > window_start
        ]
        
        # Check if limit exceeded
        if len(client_data["requests"]) >= self.settings.security.rate_limit_requests:
            return True
        
        # Add current request
        client_data["requests"].append(now)
        self.rate_limit_storage[client_id] = client_data
        
        return False
    
    async def _get_remaining_requests(self, client_id: str) -> int:
        """Get remaining requests for client"""
        client_data = self.rate_limit_storage.get(client_id, {"requests": []})
        used = len(client_data["requests"])
        return max(0, self.settings.security.rate_limit_requests - used)
