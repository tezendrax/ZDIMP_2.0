"""
ZDIMP Health Check API
Comprehensive health monitoring endpoints
"""

from typing import Dict, Any
from datetime import datetime

from fastapi import APIRouter, Depends
import structlog

from src.database.connection import database_health_check
from src.core.ai_orchestrator_modern import ai_orchestrator
from src.config.settings import get_settings

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/health")


@router.get("/", response_model=Dict[str, Any])
async def health_check():
    """
    Basic health check endpoint
    Returns overall system health status
    """
    try:
        # Basic health indicators
        health_status = {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "service": "ZDIMP",
            "version": "2.0.0"
        }
        
        return health_status
        
    except Exception as e:
        logger.error("Health check failed", error=str(e))
        return {
            "status": "unhealthy",
            "timestamp": datetime.utcnow().isoformat(),
            "error": str(e)
        }


@router.get("/detailed", response_model=Dict[str, Any])
async def detailed_health_check():
    """
    Detailed health check with component status
    """
    settings = get_settings()
    health_data = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "ZDIMP",
        "version": "2.0.0",
        "environment": settings.app.environment,
        "components": {}
    }
    
    overall_healthy = True
    
    try:
        # Database health
        db_health = await database_health_check()
        health_data["components"]["database"] = db_health
        
        if isinstance(db_health, dict):
            # Multiple database connections
            for db_name, db_status in db_health.items():
                if db_status.get("status") != "healthy":
                    overall_healthy = False
        else:
            # Single database connection
            if db_health.get("status") != "healthy":
                overall_healthy = False
        
    except Exception as e:
        logger.error("Database health check failed", error=str(e))
        health_data["components"]["database"] = {
            "status": "unhealthy",
            "error": str(e)
        }
        overall_healthy = False
    
    try:
        # AI Orchestrator health
        ai_healthy = ai_orchestrator.strategy_model is not None
        health_data["components"]["ai_orchestrator"] = {
            "status": "healthy" if ai_healthy else "degraded",
            "models_loaded": ai_healthy,
            "performance_metrics": ai_orchestrator.model_performance_metrics
        }
        
        if not ai_healthy:
            health_data["components"]["ai_orchestrator"]["warning"] = "Running in fallback mode"
        
    except Exception as e:
        logger.error("AI orchestrator health check failed", error=str(e))
        health_data["components"]["ai_orchestrator"] = {
            "status": "unhealthy",
            "error": str(e)
        }
    
    # Update overall status
    if not overall_healthy:
        health_data["status"] = "degraded"
    
    return health_data


@router.get("/ready", response_model=Dict[str, Any])
async def readiness_check():
    """
    Kubernetes readiness probe endpoint
    Returns whether the service is ready to accept traffic
    """
    try:
        # Check critical dependencies
        db_health = await database_health_check()
        
        # Service is ready if database is accessible
        ready = True
        if isinstance(db_health, dict):
            for db_status in db_health.values():
                if db_status.get("status") == "unhealthy":
                    ready = False
                    break
        else:
            ready = db_health.get("status") != "unhealthy"
        
        return {
            "ready": ready,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error("Readiness check failed", error=str(e))
        return {
            "ready": False,
            "timestamp": datetime.utcnow().isoformat(),
            "error": str(e)
        }


@router.get("/live", response_model=Dict[str, Any])
async def liveness_check():
    """
    Kubernetes liveness probe endpoint
    Returns whether the service is alive and should not be restarted
    """
    return {
        "alive": True,
        "timestamp": datetime.utcnow().isoformat()
    }
