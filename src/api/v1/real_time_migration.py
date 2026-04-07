"""
Real-Time Migration API Endpoints
API endpoints for real-time data migration with live API integration
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks, Depends
from fastapi.responses import StreamingResponse
from typing import Dict, Any, List
import asyncio
import json
import logging
from datetime import datetime
from uuid import uuid4

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from core.real_time_migration_engine import RealTimeMigrationEngine, RealTimeMetrics
from config.api_keys import api_key_manager, print_api_setup_instructions

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/real-time-migration", tags=["Real-Time Migration"])

# Store active migrations
active_migrations: Dict[str, RealTimeMigrationEngine] = {}

@router.get("/api-status")
async def get_api_status():
    """Get status of all configured APIs"""
    try:
        free_apis = api_key_manager.get_free_apis()
        configured_apis = api_key_manager.get_configured_apis()
        demo_apis = api_key_manager.get_demo_apis()
        
        return {
            "status": "success",
            "apis": {
                "free_apis": {name: {
                    "name": config.name,
                    "description": config.description,
                    "rate_limit": config.rate_limit,
                    "enabled": config.enabled
                } for name, config in free_apis.items()},
                "configured_apis": {name: {
                    "name": config.name,
                    "description": config.description,
                    "rate_limit": config.rate_limit,
                    "enabled": config.enabled
                } for name, config in configured_apis.items()},
                "demo_apis": {name: {
                    "name": config.name,
                    "description": config.description,
                    "rate_limit": config.rate_limit,
                    "enabled": config.enabled,
                    "note": "Using demo data - get API key for real data"
                } for name, config in demo_apis.items()}
            },
            "total_apis": len(api_key_manager.get_all_configs()),
            "active_migrations": len(active_migrations)
        }
    except Exception as e:
        logger.error(f"Error getting API status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/api-setup-instructions")
async def get_api_setup_instructions():
    """Get instructions for setting up API keys"""
    try:
        instructions = {}
        for service, details in api_key_manager.get_demo_apis().items():
            if service in api_key_manager.get_all_configs():
                config = api_key_manager.get_config(service)
                instructions[service] = {
                    "name": config.name,
                    "description": config.description,
                    "setup_required": True,
                    "note": "Currently using demo data"
                }
        
        return {
            "status": "success",
            "instructions": instructions,
            "setup_guide": "Run 'python config/api_keys.py' for detailed setup instructions"
        }
    except Exception as e:
        logger.error(f"Error getting setup instructions: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/start")
async def start_real_time_migration(background_tasks: BackgroundTasks):
    """Start a new real-time migration"""
    try:
        migration_id = str(uuid4())
        
        # Create migration engine
        migration_engine = RealTimeMigrationEngine(migration_id)
        active_migrations[migration_id] = migration_engine
        
        # Start migration in background
        background_tasks.add_task(run_migration, migration_engine)
        
        return {
            "status": "success",
            "migration_id": migration_id,
            "message": "Real-time migration started",
            "stream_url": f"/api/v1/real-time-migration/{migration_id}/stream"
        }
    except Exception as e:
        logger.error(f"Error starting migration: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{migration_id}/stream")
async def stream_migration_data(migration_id: str):
    """Stream real-time migration data as Server-Sent Events"""
    try:
        if migration_id not in active_migrations:
            raise HTTPException(status_code=404, detail="Migration not found")
        
        migration_engine = active_migrations[migration_id]
        
        async def generate_stream():
            try:
                async for metrics in migration_engine.start_migration():
                    # Convert metrics to JSON
                    metrics_dict = {
                        "migration_id": metrics.migration_id,
                        "timestamp": metrics.timestamp.isoformat(),
                        "source_records": metrics.source_records,
                        "target_records": metrics.target_records,
                        "records_per_second": metrics.records_per_second,
                        "lag_seconds": metrics.lag_seconds,
                        "cpu_usage": metrics.cpu_usage,
                        "memory_usage": metrics.memory_usage,
                        "network_io": metrics.network_io,
                        "errors_count": metrics.errors_count,
                        "warnings_count": metrics.warnings_count,
                        "progress_percentage": metrics.progress_percentage,
                        "estimated_completion": metrics.estimated_completion,
                        "status": metrics.status,
                        "weather_data": metrics.weather_data,
                        "crypto_data": metrics.crypto_data,
                        "news_data": metrics.news_data,
                        "stock_data": metrics.stock_data,
                        "api_response_times": metrics.api_response_times
                    }
                    
                    yield f"data: {json.dumps(metrics_dict)}\n\n"
                    
                    if metrics.status == "completed":
                        # Clean up completed migration
                        if migration_id in active_migrations:
                            del active_migrations[migration_id]
                        break
                        
            except Exception as e:
                logger.error(f"Error in migration stream: {e}")
                error_data = {
                    "error": str(e),
                    "migration_id": migration_id,
                    "timestamp": datetime.now().isoformat()
                }
                yield f"data: {json.dumps(error_data)}\n\n"
        
        return StreamingResponse(
            generate_stream(),
            media_type="text/plain",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Content-Type": "text/event-stream"
            }
        )
    except Exception as e:
        logger.error(f"Error creating stream: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{migration_id}/status")
async def get_migration_status(migration_id: str):
    """Get current status of a migration"""
    try:
        if migration_id not in active_migrations:
            raise HTTPException(status_code=404, detail="Migration not found")
        
        migration_engine = active_migrations[migration_id]
        
        return {
            "status": "success",
            "migration_id": migration_id,
            "is_running": migration_engine.is_running,
            "current_phase": migration_engine.current_phase,
            "progress_percentage": migration_engine.progress_percentage,
            "total_records": migration_engine.total_records,
            "migrated_records": migration_engine.migrated_records,
            "start_time": migration_engine.start_time.isoformat() if migration_engine.start_time else None
        }
    except Exception as e:
        logger.error(f"Error getting migration status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{migration_id}/stop")
async def stop_migration(migration_id: str):
    """Stop a running migration"""
    try:
        if migration_id not in active_migrations:
            raise HTTPException(status_code=404, detail="Migration not found")
        
        migration_engine = active_migrations[migration_id]
        migration_engine.stop_migration()
        
        # Remove from active migrations
        del active_migrations[migration_id]
        
        return {
            "status": "success",
            "migration_id": migration_id,
            "message": "Migration stopped"
        }
    except Exception as e:
        logger.error(f"Error stopping migration: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/active")
async def get_active_migrations():
    """Get list of active migrations"""
    try:
        active_list = []
        for migration_id, engine in active_migrations.items():
            active_list.append({
                "migration_id": migration_id,
                "is_running": engine.is_running,
                "current_phase": engine.current_phase,
                "progress_percentage": engine.progress_percentage,
                "start_time": engine.start_time.isoformat() if engine.start_time else None
            })
        
        return {
            "status": "success",
            "active_migrations": active_list,
            "count": len(active_list)
        }
    except Exception as e:
        logger.error(f"Error getting active migrations: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/demo-data/sample")
async def get_demo_data_sample():
    """Get a sample of demo data from various APIs"""
    try:
        from core.real_time_migration_engine import FreeAPIIntegration
        
        api_integration = FreeAPIIntegration()
        
        # Get sample data from all APIs
        weather_data = await api_integration.get_weather_data()
        crypto_data = await api_integration.get_crypto_data()
        news_data = await api_integration.get_news_data()
        stock_data = await api_integration.get_stock_data()
        users_data = await api_integration.get_random_users(5)
        
        return {
            "status": "success",
            "sample_data": {
                "weather": weather_data,
                "crypto": crypto_data,
                "news": news_data[:3],  # Limit to 3 news items
                "stocks": stock_data,
                "users": users_data
            },
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Error getting demo data sample: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def run_migration(migration_engine: RealTimeMigrationEngine):
    """Background task to run migration"""
    try:
        async for metrics in migration_engine.start_migration():
            # Migration runs in background
            pass
    except Exception as e:
        logger.error(f"Error in background migration: {e}")

# Add router to main app
def include_router(app):
    """Include the real-time migration router in the main app"""
    app.include_router(router)
