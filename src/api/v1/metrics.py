"""
ZDIMP Metrics API
Performance monitoring and metrics endpoints
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

from fastapi import APIRouter, Query, Depends, HTTPException
import structlog

from src.database.connection import db_manager
from src.core.ai_orchestrator_modern import ai_orchestrator
from src.middleware.auth import require_authentication

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/metrics")


@router.get("/system", response_model=Dict[str, Any])
async def get_system_metrics(
    current_user: Dict[str, Any] = Depends(require_authentication)
):
    """
    Get system-wide performance metrics
    """
    try:
        # Database connection metrics
        db_metrics = await db_manager.get_all_connection_info()
        
        # AI model performance metrics
        ai_metrics = ai_orchestrator.model_performance_metrics
        
        # System metrics
        system_metrics = {
            "timestamp": datetime.utcnow().isoformat(),
            "database": db_metrics,
            "ai_models": ai_metrics,
            "cache": {
                "prediction_cache_size": len(ai_orchestrator.prediction_cache),
                "cache_hit_rate": 0.0  # Would be calculated from actual cache stats
            }
        }
        
        return system_metrics
        
    except Exception as e:
        logger.error("Failed to get system metrics", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to retrieve system metrics")


@router.get("/database/{connection_name}", response_model=Dict[str, Any])
async def get_database_metrics(
    connection_name: str,
    current_user: Dict[str, Any] = Depends(require_authentication)
):
    """
    Get detailed metrics for a specific database connection
    """
    try:
        connection = db_manager.get_connection(connection_name)
        metrics = await connection.get_connection_info()
        health = await connection.health_check()
        
        return {
            "connection_name": connection_name,
            "metrics": metrics,
            "health": health,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(
            "Failed to get database metrics",
            connection_name=connection_name,
            error=str(e)
        )
        raise HTTPException(status_code=500, detail="Failed to retrieve database metrics")


@router.get("/ai/performance", response_model=Dict[str, Any])
async def get_ai_performance_metrics(
    current_user: Dict[str, Any] = Depends(require_authentication)
):
    """
    Get AI model performance metrics
    """
    try:
        metrics = {
            "model_performance": ai_orchestrator.model_performance_metrics,
            "cache_stats": {
                "size": len(ai_orchestrator.prediction_cache),
                "entries": list(ai_orchestrator.prediction_cache.keys())[-10:]  # Last 10 cache keys
            },
            "strategy_characteristics": ai_orchestrator.strategy_characteristics,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        return metrics
        
    except Exception as e:
        logger.error("Failed to get AI metrics", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to retrieve AI metrics")