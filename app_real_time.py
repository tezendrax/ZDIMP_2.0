"""
ZDIMP Real-Time Migration Application
Main application for real-time data migration with live API integration
"""

import asyncio
import logging
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
import uvicorn
from contextlib import asynccontextmanager

# Import our modules
import sys
import os
sys.path.append(os.path.dirname(__file__))

from src.api.v1.real_time_migration import router as real_time_router
from config.api_keys import print_api_setup_instructions

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    logger.info("Starting ZDIMP Real-Time Migration Application")
    print_api_setup_instructions()
    
    yield
    
    # Shutdown
    logger.info("Shutting down ZDIMP Real-Time Migration Application")

# Create FastAPI application
app = FastAPI(
    title="ZDIMP Real-Time Migration",
    description="Zero Downtime Intelligent Migration Platform with Real-Time API Integration",
    version="1.0.0",
    lifespan=lifespan
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Setup templates
templates = Jinja2Templates(directory="templates")

# Include routers
app.include_router(real_time_router)

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    """Main dashboard page"""
    return templates.TemplateResponse("real_time_migration_dashboard.html", {"request": request})

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "ZDIMP Real-Time Migration",
        "version": "1.0.0"
    }

@app.get("/api-info")
async def api_info():
    """API information endpoint"""
    return {
        "name": "ZDIMP Real-Time Migration API",
        "version": "1.0.0",
        "description": "Real-time data migration with live API integration",
        "endpoints": {
            "dashboard": "/",
            "health": "/health",
            "api_status": "/api/v1/real-time-migration/api-status",
            "start_migration": "/api/v1/real-time-migration/start",
            "stream_data": "/api/v1/real-time-migration/{migration_id}/stream",
            "stop_migration": "/api/v1/real-time-migration/{migration_id}/stop",
            "demo_data": "/api/v1/real-time-migration/demo-data/sample"
        },
        "features": [
            "Real-time data migration",
            "Live API integration (Weather, Crypto, News, Stocks)",
            "Real-time progress monitoring",
            "System resource monitoring",
            "Interactive dashboard",
            "Server-Sent Events streaming"
        ]
    }

if __name__ == "__main__":
    print("="*60)
    print("ZDIMP Real-Time Migration Application")
    print("="*60)
    print("Starting server...")
    print("Dashboard: http://localhost:8000")
    print("API Docs: http://localhost:8000/docs")
    print("Health Check: http://localhost:8000/health")
    print("="*60)
    
    uvicorn.run(
        "app_real_time:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
