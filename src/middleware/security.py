"""
ZDIMP Security Middleware
Enhanced security middleware with modern best practices
"""

import time
from typing import Callable
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response, JSONResponse
import structlog

logger = structlog.get_logger(__name__)


class SecurityMiddleware(BaseHTTPMiddleware):
    """Security middleware with comprehensive protection"""
    
    def __init__(self, app, **kwargs):
        super().__init__(app)
        self.max_request_size = kwargs.get('max_request_size', 10 * 1024 * 1024)  # 10MB
        
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request with security checks"""
        
        # Check request size
        if hasattr(request, 'headers') and 'content-length' in request.headers:
            content_length = int(request.headers['content-length'])
            if content_length > self.max_request_size:
                return JSONResponse(
                    status_code=413,
                    content={"error": "Request entity too large"}
                )
        
        # Add security headers to response
        response = await call_next(request)
        
        # Security headers
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['X-XSS-Protection'] = '1; mode=block'
        response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        response.headers['Permissions-Policy'] = 'geolocation=(), microphone=(), camera=()'
        
        # Remove server information
        if 'server' in response.headers:
            del response.headers['server']
        
        return response
