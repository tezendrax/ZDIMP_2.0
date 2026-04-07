"""
ZDIMP Modern Migrations API
FastAPI endpoints for migration management with enhanced validation and async support
"""

import asyncio
from typing import List, Optional, Dict, Any
from uuid import UUID, uuid4
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query, Path
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
import structlog

from src.models.base import (
    DatabaseConfig, DatabaseMetrics, MigrationContext, StrategyRecommendation,
    MigrationProgress, MigrationResult, MigrationStatus, MigrationStrategy
)
from src.core.ai_orchestrator_modern import ai_orchestrator
from src.database.connection import get_db_session
from src.services.migration_service import MigrationService, get_migration_service
from src.services.state_service import StateService, get_state_service
from src.middleware.auth import require_authentication
from src.utils.validation import validate_migration_request

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/migrations")


# Request/Response Models
class MigrationRequest(BaseModel):
    """Migration creation request"""
    source: DatabaseConfig = Field(..., description="Source database configuration")
    target: DatabaseConfig = Field(..., description="Target database configuration")
    context: MigrationContext = Field(..., description="Migration context and requirements")
    preferred_strategy: Optional[MigrationStrategy] = Field(None, description="Preferred migration strategy")
    custom_parameters: Optional[Dict[str, Any]] = Field(default={}, description="Custom migration parameters")
    
    class Config:
        schema_extra = {
            "example": {
                "source": {
                    "host": "source-db.example.com",
                    "port": 3306,
                    "username": "admin",
                    "password": "secure_password",
                    "database": "production_db",
                    "engine": "mysql",
                    "account_id": "123456789012",
                    "region": "us-east-1",
                    "db_identifier": "prod-db-source"
                },
                "target": {
                    "host": "target-db.example.com",
                    "port": 3306,
                    "username": "admin",
                    "password": "secure_password",
                    "database": "production_db",
                    "engine": "mysql",
                    "account_id": "210987654321",
                    "region": "us-west-2",
                    "db_identifier": "prod-db-target"
                },
                "context": {
                    "source_region": "us-east-1",
                    "target_region": "us-west-2",
                    "cross_account": True,
                    "downtime_tolerance_minutes": 15,
                    "business_criticality": "high",
                    "compliance_requirements": ["GDPR", "SOX"],
                    "network_bandwidth_mbps": 1000,
                    "data_sensitivity": "confidential"
                }
            }
        }


class MigrationResponse(BaseModel):
    """Migration creation response"""
    migration_id: UUID = Field(..., description="Unique migration identifier")
    status: MigrationStatus = Field(..., description="Current migration status")
    strategy_recommendation: StrategyRecommendation = Field(..., description="AI strategy recommendation")
    estimated_completion: Optional[datetime] = Field(None, description="Estimated completion time")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    
    class Config:
        use_enum_values = True


class MigrationListResponse(BaseModel):
    """Migration list response"""
    migrations: List[Dict[str, Any]] = Field(..., description="List of migrations")
    total: int = Field(..., description="Total number of migrations")
    page: int = Field(..., description="Current page number")
    per_page: int = Field(..., description="Items per page")


class MetricsCollectionRequest(BaseModel):
    """Database metrics collection request"""
    db_identifier: str = Field(..., description="Database identifier")
    connection_config: Optional[DatabaseConfig] = Field(None, description="Custom connection configuration")


# API Endpoints
@router.post("/", response_model=MigrationResponse, status_code=201)
async def create_migration(
    request: MigrationRequest,
    background_tasks: BackgroundTasks,
    migration_service: MigrationService = Depends(get_migration_service),
    current_user: Dict[str, Any] = Depends(require_authentication)
):
    """
    Create a new migration with AI-powered strategy recommendation
    
    This endpoint:
    1. Validates the migration request
    2. Collects source database metrics
    3. Generates AI-powered strategy recommendation
    4. Creates and initializes the migration
    5. Returns the migration details with recommendations
    """
    logger.info(
        "Creating new migration",
        user_id=current_user.get("user_id"),
        source_db=request.source.db_identifier,
        target_db=request.target.db_identifier
    )
    
    try:
        # Validate the migration request
        validation_errors = await validate_migration_request(request)
        if validation_errors:
            raise HTTPException(
                status_code=400,
                detail={
                    "message": "Migration request validation failed",
                    "errors": validation_errors
                }
            )
        
        # Generate migration ID
        migration_id = uuid4()
        
        # Collect database metrics
        db_metrics = await ai_orchestrator.collect_database_metrics(
            request.source.db_identifier
        )
        
        # Generate AI strategy recommendation
        strategy_recommendation = await ai_orchestrator.recommend_migration_strategy(
            db_metrics, request.context
        )
        
        # Use preferred strategy if provided and valid
        if request.preferred_strategy:
            logger.info(
                "Using preferred strategy",
                migration_id=str(migration_id),
                preferred_strategy=request.preferred_strategy.value,
                ai_recommended=strategy_recommendation.strategy.value
            )
            strategy_recommendation.strategy = request.preferred_strategy
            strategy_recommendation.reasoning += f" (User preferred {request.preferred_strategy.value})"
        
        # Create migration in the service
        migration = await migration_service.create_migration(
            migration_id=migration_id,
            source_config=request.source,
            target_config=request.target,
            context=request.context,
            strategy_recommendation=strategy_recommendation,
            custom_parameters=request.custom_parameters,
            created_by=current_user.get("user_id")
        )
        
        # Schedule background initialization
        background_tasks.add_task(
            migration_service.initialize_migration_background,
            migration_id
        )
        
        logger.info(
            "Migration created successfully",
            migration_id=str(migration_id),
            strategy=strategy_recommendation.strategy.value,
            confidence=strategy_recommendation.confidence
        )
        
        return MigrationResponse(
            migration_id=migration_id,
            status=MigrationStatus.INITIALIZING,
            strategy_recommendation=strategy_recommendation,
            estimated_completion=datetime.utcnow().replace(
                hour=datetime.utcnow().hour + int(strategy_recommendation.estimated_duration_hours)
            )
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "Failed to create migration",
            error=str(e),
            error_type=type(e).__name__
        )
        raise HTTPException(
            status_code=500,
            detail="Failed to create migration. Please try again."
        )


@router.get("/", response_model=MigrationListResponse)
async def list_migrations(
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(20, ge=1, le=100, description="Items per page"),
    status_filter: Optional[MigrationStatus] = Query(None, description="Filter by status"),
    strategy_filter: Optional[MigrationStrategy] = Query(None, description="Filter by strategy"),
    search: Optional[str] = Query(None, description="Search term"),
    migration_service: MigrationService = Depends(get_migration_service),
    current_user: Dict[str, Any] = Depends(require_authentication)
):
    """
    List migrations with filtering and pagination
    """
    try:
        migrations, total = await migration_service.list_migrations(
            page=page,
            per_page=per_page,
            status_filter=status_filter,
            strategy_filter=strategy_filter,
            search=search,
            user_id=current_user.get("user_id")
        )
        
        return MigrationListResponse(
            migrations=migrations,
            total=total,
            page=page,
            per_page=per_page
        )
        
    except Exception as e:
        logger.error("Failed to list migrations", error=str(e))
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve migrations"
        )


@router.get("/{migration_id}", response_model=Dict[str, Any])
async def get_migration(
    migration_id: UUID = Path(..., description="Migration ID"),
    migration_service: MigrationService = Depends(get_migration_service),
    current_user: Dict[str, Any] = Depends(require_authentication)
):
    """
    Get detailed migration information
    """
    try:
        migration = await migration_service.get_migration(migration_id, current_user.get("user_id"))
        
        if not migration:
            raise HTTPException(
                status_code=404,
                detail="Migration not found"
            )
        
        return migration
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "Failed to get migration",
            migration_id=str(migration_id),
            error=str(e)
        )
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve migration details"
        )


@router.post("/{migration_id}/start")
async def start_migration(
    migration_id: UUID = Path(..., description="Migration ID"),
    background_tasks: BackgroundTasks,
    migration_service: MigrationService = Depends(get_migration_service),
    current_user: Dict[str, Any] = Depends(require_authentication)
):
    """
    Start an initialized migration
    """
    logger.info(
        "Starting migration",
        migration_id=str(migration_id),
        user_id=current_user.get("user_id")
    )
    
    try:
        # Validate migration can be started
        migration = await migration_service.get_migration(migration_id, current_user.get("user_id"))
        
        if not migration:
            raise HTTPException(status_code=404, detail="Migration not found")
        
        if migration["status"] not in [MigrationStatus.PREPARING.value, MigrationStatus.INITIALIZING.value]:
            raise HTTPException(
                status_code=400,
                detail=f"Migration cannot be started in {migration['status']} state"
            )
        
        # Start migration in background
        background_tasks.add_task(
            migration_service.start_migration_background,
            migration_id
        )
        
        # Update status immediately
        await migration_service.update_migration_status(migration_id, MigrationStatus.IN_PROGRESS)
        
        logger.info(
            "Migration start initiated",
            migration_id=str(migration_id)
        )
        
        return {
            "success": True,
            "message": "Migration started successfully",
            "migration_id": str(migration_id),
            "status": MigrationStatus.IN_PROGRESS.value
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "Failed to start migration",
            migration_id=str(migration_id),
            error=str(e)
        )
        raise HTTPException(
            status_code=500,
            detail="Failed to start migration"
        )


@router.post("/{migration_id}/cancel")
async def cancel_migration(
    migration_id: UUID = Path(..., description="Migration ID"),
    background_tasks: BackgroundTasks,
    migration_service: MigrationService = Depends(get_migration_service),
    current_user: Dict[str, Any] = Depends(require_authentication)
):
    """
    Cancel a running migration
    """
    logger.info(
        "Cancelling migration",
        migration_id=str(migration_id),
        user_id=current_user.get("user_id")
    )
    
    try:
        migration = await migration_service.get_migration(migration_id, current_user.get("user_id"))
        
        if not migration:
            raise HTTPException(status_code=404, detail="Migration not found")
        
        if migration["status"] not in [
            MigrationStatus.IN_PROGRESS.value,
            MigrationStatus.PREPARING.value,
            MigrationStatus.CUTOVER.value
        ]:
            raise HTTPException(
                status_code=400,
                detail=f"Migration cannot be cancelled in {migration['status']} state"
            )
        
        # Cancel migration in background
        background_tasks.add_task(
            migration_service.cancel_migration_background,
            migration_id
        )
        
        # Update status immediately
        await migration_service.update_migration_status(migration_id, MigrationStatus.ROLLING_BACK)
        
        logger.info(
            "Migration cancellation initiated",
            migration_id=str(migration_id)
        )
        
        return {
            "success": True,
            "message": "Migration cancellation initiated",
            "migration_id": str(migration_id),
            "status": MigrationStatus.ROLLING_BACK.value
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "Failed to cancel migration",
            migration_id=str(migration_id),
            error=str(e)
        )
        raise HTTPException(
            status_code=500,
            detail="Failed to cancel migration"
        )


@router.get("/{migration_id}/progress")
async def get_migration_progress(
    migration_id: UUID = Path(..., description="Migration ID"),
    migration_service: MigrationService = Depends(get_migration_service),
    current_user: Dict[str, Any] = Depends(require_authentication)
):
    """
    Get real-time migration progress
    """
    try:
        progress = await migration_service.get_migration_progress(migration_id, current_user.get("user_id"))
        
        if not progress:
            raise HTTPException(status_code=404, detail="Migration not found")
        
        return progress
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "Failed to get migration progress",
            migration_id=str(migration_id),
            error=str(e)
        )
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve migration progress"
        )


@router.get("/{migration_id}/progress/stream")
async def stream_migration_progress(
    migration_id: UUID = Path(..., description="Migration ID"),
    migration_service: MigrationService = Depends(get_migration_service),
    current_user: Dict[str, Any] = Depends(require_authentication)
):
    """
    Stream real-time migration progress using Server-Sent Events
    """
    async def generate_progress_stream():
        """Generate SSE stream of migration progress"""
        try:
            while True:
                progress = await migration_service.get_migration_progress(
                    migration_id, 
                    current_user.get("user_id")
                )
                
                if not progress:
                    yield f"data: {{'error': 'Migration not found'}}\n\n"
                    break
                
                # Convert progress to JSON
                import json
                progress_json = json.dumps(progress, default=str)
                yield f"data: {progress_json}\n\n"
                
                # Check if migration is complete
                if progress.get("status") in [
                    MigrationStatus.COMPLETED.value,
                    MigrationStatus.FAILED.value,
                    MigrationStatus.ROLLED_BACK.value
                ]:
                    break
                
                # Wait before next update
                await asyncio.sleep(2)
                
        except Exception as e:
            logger.error(
                "Error in progress stream",
                migration_id=str(migration_id),
                error=str(e)
            )
            yield f"data: {{'error': '{str(e)}'}}\n\n"
    
    return StreamingResponse(
        generate_progress_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


@router.get("/{migration_id}/metrics")
async def get_migration_metrics(
    migration_id: UUID = Path(..., description="Migration ID"),
    migration_service: MigrationService = Depends(get_migration_service),
    current_user: Dict[str, Any] = Depends(require_authentication)
):
    """
    Get detailed migration metrics and performance data
    """
    try:
        metrics = await migration_service.get_migration_metrics(migration_id, current_user.get("user_id"))
        
        if not metrics:
            raise HTTPException(status_code=404, detail="Migration not found")
        
        return metrics
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "Failed to get migration metrics",
            migration_id=str(migration_id),
            error=str(e)
        )
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve migration metrics"
        )


@router.post("/analyze-database", response_model=Dict[str, Any])
async def analyze_database(
    request: MetricsCollectionRequest,
    current_user: Dict[str, Any] = Depends(require_authentication)
):
    """
    Analyze a database and collect metrics for migration planning
    """
    logger.info(
        "Analyzing database",
        db_identifier=request.db_identifier,
        user_id=current_user.get("user_id")
    )
    
    try:
        # Collect database metrics
        metrics = await ai_orchestrator.collect_database_metrics(request.db_identifier)
        
        # Generate basic analysis
        analysis = {
            "database_identifier": request.db_identifier,
            "metrics": metrics.dict(),
            "analysis": {
                "size_category": _categorize_database_size(metrics.database_size_gb),
                "performance_rating": _rate_performance(metrics),
                "complexity_score": _calculate_complexity_score(metrics),
                "migration_readiness": _assess_migration_readiness(metrics)
            },
            "recommendations": await _generate_pre_migration_recommendations(metrics),
            "collected_at": datetime.utcnow()
        }
        
        logger.info(
            "Database analysis completed",
            db_identifier=request.db_identifier,
            size_gb=metrics.database_size_gb,
            performance_rating=analysis["analysis"]["performance_rating"]
        )
        
        return analysis
        
    except Exception as e:
        logger.error(
            "Failed to analyze database",
            db_identifier=request.db_identifier,
            error=str(e)
        )
        raise HTTPException(
            status_code=500,
            detail="Failed to analyze database"
        )


@router.post("/strategy-recommendation", response_model=StrategyRecommendation)
async def get_strategy_recommendation(
    db_metrics: DatabaseMetrics,
    migration_context: MigrationContext,
    current_user: Dict[str, Any] = Depends(require_authentication)
):
    """
    Get AI-powered migration strategy recommendation without creating a migration
    """
    try:
        recommendation = await ai_orchestrator.recommend_migration_strategy(
            db_metrics, migration_context
        )
        
        logger.info(
            "Strategy recommendation generated",
            strategy=recommendation.strategy.value,
            confidence=recommendation.confidence,
            user_id=current_user.get("user_id")
        )
        
        return recommendation
        
    except Exception as e:
        logger.error(
            "Failed to generate strategy recommendation",
            error=str(e)
        )
        raise HTTPException(
            status_code=500,
            detail="Failed to generate strategy recommendation"
        )


# Helper functions
def _categorize_database_size(size_gb: float) -> str:
    """Categorize database size"""
    if size_gb < 10:
        return "small"
    elif size_gb < 100:
        return "medium"
    elif size_gb < 1000:
        return "large"
    else:
        return "very_large"


def _rate_performance(metrics: DatabaseMetrics) -> str:
    """Rate database performance"""
    score = 0
    
    if metrics.avg_cpu_utilization < 70:
        score += 1
    if metrics.avg_memory_utilization < 80:
        score += 1
    if metrics.buffer_cache_hit_ratio > 90:
        score += 1
    if metrics.avg_query_time_ms < 50:
        score += 1
    
    if score >= 3:
        return "excellent"
    elif score >= 2:
        return "good"
    elif score >= 1:
        return "fair"
    else:
        return "poor"


def _calculate_complexity_score(metrics: DatabaseMetrics) -> int:
    """Calculate database complexity score (0-100)"""
    score = 0
    
    # Table count factor
    score += min(metrics.table_count * 2, 40)
    
    # Foreign key factor
    score += min(metrics.foreign_key_count * 3, 30)
    
    # Index factor
    score += min(metrics.index_count // 5, 20)
    
    # Size factor
    if metrics.database_size_gb > 1000:
        score += 10
    
    return min(score, 100)


def _assess_migration_readiness(metrics: DatabaseMetrics) -> str:
    """Assess migration readiness"""
    issues = []
    
    if metrics.avg_cpu_utilization > 80:
        issues.append("high_cpu")
    if metrics.avg_memory_utilization > 85:
        issues.append("high_memory")
    if metrics.replication_lag_seconds > 30:
        issues.append("replication_lag")
    if metrics.lock_wait_time_ms > 100:
        issues.append("lock_contention")
    
    if not issues:
        return "ready"
    elif len(issues) <= 2:
        return "needs_optimization"
    else:
        return "not_ready"


async def _generate_pre_migration_recommendations(metrics: DatabaseMetrics) -> List[str]:
    """Generate pre-migration recommendations"""
    recommendations = []
    
    if metrics.avg_cpu_utilization > 80:
        recommendations.append("Consider scaling up the database instance before migration")
    
    if metrics.buffer_cache_hit_ratio < 90:
        recommendations.append("Optimize database buffer cache configuration")
    
    if metrics.avg_query_time_ms > 100:
        recommendations.append("Review and optimize slow-running queries")
    
    if metrics.foreign_key_count > 50:
        recommendations.append("Review foreign key constraints and consider temporary removal during migration")
    
    if metrics.database_size_gb > 1000:
        recommendations.append("Consider using parallel processing strategies for large database")
    
    return recommendations
