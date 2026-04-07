"""
ZDIMP Simple FastAPI Application
Simplified version for testing without external dependencies
"""

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Dict, Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import structlog
import sys
import os
sys.path.append(os.path.dirname(__file__))

# Import demo migration router
from src.api.v1.demo_migration import router as demo_router

# Simple configuration
class SimpleSettings:
    app_name = "ZDIMP"
    app_version = "2.0.0"
    environment = "development"
    debug = True
    host = "0.0.0.0"
    port = 8000

settings = SimpleSettings()

# Configure basic logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.dev.ConsoleRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    logger.info("Starting ZDIMP Simple application")
    yield
    logger.info("Shutting down ZDIMP Simple application")

# Create FastAPI app
app = FastAPI(
    title="ZDIMP - Zero Downtime Intelligent Migration Platform",
    description="AI-Powered Database Migration Platform (Simple Version)",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Include demo migration router
app.include_router(demo_router, prefix="/api/v1")

# Root endpoint - serve the demo migration dashboard
@app.get("/")
async def root():
    """Root endpoint - serve the demo migration dashboard"""
    from fastapi.responses import FileResponse
    import os
    
    # Check if demo migration dashboard exists
    dashboard_path = "templates/demo_migration_dashboard.html"
    if os.path.exists(dashboard_path):
        return FileResponse(dashboard_path)
    elif os.path.exists("templates/quantum_migration_dashboard.html"):
        return FileResponse("templates/quantum_migration_dashboard.html")
    elif os.path.exists("templates/futuristic_dashboard.html"):
        return FileResponse("templates/futuristic_dashboard.html")
    elif os.path.exists("templates/modern_dashboard_improved.html"):
        return FileResponse("templates/modern_dashboard_improved.html")
    elif os.path.exists("templates/modern_dashboard.html"):
        return FileResponse("templates/modern_dashboard.html")
    else:
        return {
            "service": "ZDIMP",
            "version": "2.0.0", 
            "description": "Zero Downtime Intelligent Migration Platform (Simple Version)",
            "status": "operational",
            "docs": "/docs"
        }

# Health check endpoint
@app.get("/health")
async def health_check():
    """Basic health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": "2024-01-01T00:00:00Z",
        "service": "ZDIMP",
        "version": "2.0.0"
    }

# Simple migration endpoint
@app.post("/api/v1/migrations/")
async def create_migration(migration_data: Dict[str, Any]):
    """Create a simple migration (demo endpoint)"""
    logger.info("Creating migration", data=migration_data)
    
    return {
        "success": True,
        "migration_id": "demo-12345",
        "status": "created",
        "message": "Migration created successfully (demo mode)",
        "strategy": "demo_strategy",
        "estimated_duration": "5 minutes"
    }

# List migrations endpoint
@app.get("/api/v1/migrations/")
async def list_migrations():
    """List migrations (demo endpoint)"""
    return {
        "migrations": [
            {
                "migration_id": "demo-12345",
                "status": "completed",
                "strategy": "demo_strategy",
                "created_at": "2024-01-01T00:00:00Z",
                "completed_at": "2024-01-01T00:05:00Z"
            }
        ],
        "total": 1,
        "page": 1,
        "per_page": 20
    }

# Migration progress endpoint
@app.get("/api/v1/migrations/{migration_id}/progress")
async def get_migration_progress(migration_id: str):
    """Get migration progress (demo endpoint)"""
    return {
        "migration_id": migration_id,
        "status": "completed",
        "percentage": 100.0,
        "current_phase": "Completed",
        "start_time": "2024-01-01T00:00:00Z",
        "estimated_completion": "2024-01-01T00:05:00Z"
    }

# System metrics endpoint
@app.get("/api/v1/metrics")
async def get_system_metrics():
    """Get system metrics (demo endpoint)"""
    return {
        "cpu_usage": 23.5,
        "memory_usage": 67.2,
        "network_io": 45.8,
        "disk_usage": 34.1,
        "active_connections": 156,
        "timestamp": "2024-01-01T00:00:00Z"
    }

# System status endpoint
@app.get("/api/v1/status")
async def get_system_status():
    """Get system status (demo endpoint)"""
    return {
        "status": "operational",
        "version": "2.0.0",
        "uptime": "72h 15m 30s",
        "components": {
            "ai_orchestrator": "healthy",
            "ml_models": "healthy", 
            "security_manager": "healthy",
            "monitoring_system": "optimizing",
            "database_connectors": "connected"
        },
        "timestamp": "2024-01-01T00:00:00Z"
    }

# Demo data endpoints
@app.get("/api/v1/demo-migration/demo-data")
async def get_demo_data():
    """Get demo data for migration testing"""
    return {
        "status": "success",
        "demo_data": {
            "users": [
                {"id": 1, "name": "John Doe", "email": "john@example.com", "city": "New York"},
                {"id": 2, "name": "Jane Smith", "email": "jane@example.com", "city": "Los Angeles"},
                {"id": 3, "name": "Bob Johnson", "email": "bob@example.com", "city": "Chicago"},
                {"id": 4, "name": "Alice Brown", "email": "alice@example.com", "city": "Houston"},
                {"id": 5, "name": "Charlie Wilson", "email": "charlie@example.com", "city": "Phoenix"},
            ],
            "products": [
                {"id": 1, "name": "Laptop", "price": 999.99, "category": "Electronics"},
                {"id": 2, "name": "Phone", "price": 699.99, "category": "Electronics"},
                {"id": 3, "name": "Book", "price": 19.99, "category": "Education"},
                {"id": 4, "name": "Chair", "price": 149.99, "category": "Furniture"},
                {"id": 5, "name": "Table", "price": 299.99, "category": "Furniture"},
            ],
            "orders": [
                {"id": 1, "user_id": 1, "product_id": 1, "quantity": 1, "total": 999.99},
                {"id": 2, "user_id": 2, "product_id": 2, "quantity": 2, "total": 1399.98},
                {"id": 3, "user_id": 3, "product_id": 3, "quantity": 5, "total": 99.95},
                {"id": 4, "user_id": 4, "product_id": 4, "quantity": 1, "total": 149.99},
                {"id": 5, "user_id": 5, "product_id": 5, "quantity": 1, "total": 299.99},
            ],
            "weather": [
                {"city": "New York", "temperature": 72, "humidity": 65, "condition": "Sunny"},
                {"city": "Los Angeles", "temperature": 78, "humidity": 45, "condition": "Clear"},
                {"city": "Chicago", "temperature": 68, "humidity": 70, "condition": "Cloudy"},
                {"city": "Houston", "temperature": 85, "humidity": 80, "condition": "Hot"},
                {"city": "Phoenix", "temperature": 95, "humidity": 25, "condition": "Very Hot"},
            ],
            "crypto": [
                {"symbol": "BTC", "name": "Bitcoin", "price": 45000.00, "change": 2.5},
                {"symbol": "ETH", "name": "Ethereum", "price": 3200.00, "change": 1.8},
                {"symbol": "ADA", "name": "Cardano", "price": 0.45, "change": -0.5},
                {"symbol": "SOL", "name": "Solana", "price": 95.00, "change": 3.2},
                {"symbol": "DOT", "name": "Polkadot", "price": 25.00, "change": 1.1},
            ]
        },
        "total_records": 25,
        "data_types": ["users", "products", "orders", "weather", "crypto"],
        "timestamp": "2024-01-01T00:00:00Z"
    }

@app.post("/api/v1/demo-migration/create")
async def create_demo_migration():
    """Create a new demo migration"""
    import uuid
    from datetime import datetime
    
    migration_id = str(uuid.uuid4())
    
    return {
        "status": "success",
        "migration_id": migration_id,
        "message": "Demo migration created successfully",
        "migration_data": {
            "migration_id": migration_id,
            "status": "created",
            "progress_percentage": 0.0,
            "source_records": 25,
            "target_records": 0,
            "records_per_second": 0.0,
            "start_time": datetime.now().isoformat(),
            "is_running": False,
            "current_phase": "ready",
            "total_records": 25,
            "migrated_records": 0,
            "cpu_usage": 0.0,
            "memory_usage": 0.0,
            "network_io": 0.0,
            "errors_count": 0,
            "warnings_count": 0,
            "data_transfer_rate": 0.0,
            "current_data_type": "users"
        }
    }

# Exception handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc: HTTPException):
    """Handle HTTP exceptions"""
    logger.warning(
        "HTTP exception occurred",
        status_code=exc.status_code,
        detail=exc.detail,
        path=str(request.url.path)
    )
    
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": {
                "code": exc.status_code,
                "message": exc.detail,
                "type": "http_error"
            },
            "timestamp": "2024-01-01T00:00:00Z"
        }
    )

@app.exception_handler(Exception)
async def general_exception_handler(request, exc: Exception):
    """Handle general exceptions"""
    logger.error(
        "Unhandled exception occurred",
        error=str(exc),
        error_type=type(exc).__name__,
        path=str(request.url.path)
    )
    
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": {
                "code": 500,
                "message": "Internal server error",
                "type": "internal_error"
            },
            "timestamp": "2024-01-01T00:00:00Z"
        }
    )

if __name__ == "__main__":
    import uvicorn
    
    logger.info("Starting ZDIMP Simple application")
    
    # Run the application
    uvicorn.run(
        "src.main_simple:app",
        host=settings.host,
        port=settings.port,
        log_level="info",
        reload=settings.debug,
        access_log=True
    )
