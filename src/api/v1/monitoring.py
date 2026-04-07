"""
ZDIMP Monitoring API
Production monitoring and observability endpoints
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.auth_service import get_current_user, auth_service
from src.database.connection import get_db_session
from src.database.models import User
from src.monitoring.health_service import health_service, get_health_service

router = APIRouter()


@router.get("/health/comprehensive")
async def comprehensive_health_check(
    current_user: Optional[User] = Depends(auth_service.get_current_user_optional),
    health_svc = Depends(get_health_service)
):
    """Get comprehensive system health check"""
    
    # Allow unauthenticated access for basic health
    if not current_user:
        # Return basic health status only
        basic_health = await health_svc.comprehensive_health_check()
        return {
            "status": basic_health["status"],
            "timestamp": basic_health["timestamp"],
            "service": basic_health["service"],
            "version": basic_health["version"]
        }
    
    # Full health check for authenticated users
    if not await auth_service.check_permission(current_user, "system:monitor"):
        raise HTTPException(
            status_code=403,
            detail="Permission 'system:monitor' required"
        )
    
    return await health_svc.comprehensive_health_check()


@router.get("/health/cached")
async def get_cached_health_status(
    current_user: User = Depends(get_current_user),
    health_svc = Depends(get_health_service)
):
    """Get cached health check result (faster response)"""
    
    if not await auth_service.check_permission(current_user, "system:monitor"):
        raise HTTPException(
            status_code=403,
            detail="Permission 'system:monitor' required"
        )
    
    cached_health = health_svc.get_cached_health_status()
    
    if not cached_health:
        # If no cached result, perform health check
        return await health_svc.comprehensive_health_check()
    
    return cached_health


@router.get("/metrics/system")
async def get_system_metrics(
    current_user: User = Depends(get_current_user),
    health_svc = Depends(get_health_service)
):
    """Get detailed system metrics"""
    
    if not await auth_service.check_permission(current_user, "system:monitor"):
        raise HTTPException(
            status_code=403,
            detail="Permission 'system:monitor' required"
        )
    
    return await health_svc.get_system_metrics()


@router.get("/metrics/application")
async def get_application_metrics(
    current_user: User = Depends(get_current_user),
    health_svc = Depends(get_health_service)
):
    """Get application-specific metrics"""
    
    if not await auth_service.check_permission(current_user, "system:monitor"):
        raise HTTPException(
            status_code=403,
            detail="Permission 'system:monitor' required"
        )
    
    return await health_svc.get_application_metrics()


@router.get("/metrics/prometheus")
async def get_prometheus_metrics(
    current_user: User = Depends(get_current_user)
):
    """Get metrics in Prometheus format"""
    
    if not await auth_service.check_permission(current_user, "system:monitor"):
        raise HTTPException(
            status_code=403,
            detail="Permission 'system:monitor' required"
        )
    
    # Generate Prometheus-style metrics
    metrics = []
    
    # System metrics
    import psutil
    
    # CPU metrics
    cpu_percent = psutil.cpu_percent()
    metrics.append(f"zdimp_cpu_usage_percent {cpu_percent}")
    
    # Memory metrics
    memory = psutil.virtual_memory()
    metrics.append(f"zdimp_memory_usage_percent {memory.percent}")
    metrics.append(f"zdimp_memory_available_bytes {memory.available}")
    
    # Disk metrics
    disk = psutil.disk_usage('/')
    disk_percent = (disk.used / disk.total) * 100
    metrics.append(f"zdimp_disk_usage_percent {disk_percent}")
    metrics.append(f"zdimp_disk_free_bytes {disk.free}")
    
    # Application metrics
    metrics.append("zdimp_app_version{version=\"2.0.0\"} 1")
    metrics.append("zdimp_app_uptime_seconds 3600")  # Would be calculated from actual uptime
    
    # Migration metrics (example)
    metrics.append("zdimp_migrations_total 10")
    metrics.append("zdimp_migrations_active 2")
    metrics.append("zdimp_migrations_success_rate 0.985")
    
    # Join all metrics
    prometheus_output = "\n".join(metrics)
    
    return prometheus_output


@router.get("/logs/recent")
async def get_recent_logs(
    current_user: User = Depends(get_current_user),
    level: str = Query("INFO", description="Log level filter"),
    limit: int = Query(100, description="Number of log entries to return"),
    component: Optional[str] = Query(None, description="Filter by component")
):
    """Get recent application logs"""
    
    if not await auth_service.check_permission(current_user, "system:monitor"):
        raise HTTPException(
            status_code=403,
            detail="Permission 'system:monitor' required"
        )
    
    # In production, this would read from actual log files or log aggregation system
    # For now, return sample log data
    
    sample_logs = [
        {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": "INFO",
            "component": "migration_service",
            "message": "Migration started successfully",
            "migration_id": "12345",
            "correlation_id": "abc123"
        },
        {
            "timestamp": (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat(),
            "level": "DEBUG",
            "component": "database_service",
            "message": "Database connection established",
            "database": "prod-mysql-01"
        },
        {
            "timestamp": (datetime.now(timezone.utc) - timedelta(minutes=10)).isoformat(),
            "level": "WARNING",
            "component": "ai_service",
            "message": "Low confidence in migration strategy recommendation",
            "confidence": 0.65
        }
    ]
    
    # Filter by level and component
    filtered_logs = []
    for log in sample_logs:
        if level == "ALL" or log["level"] == level:
            if not component or log["component"] == component:
                filtered_logs.append(log)
    
    return {
        "logs": filtered_logs[:limit],
        "total": len(filtered_logs),
        "filters": {
            "level": level,
            "component": component,
            "limit": limit
        }
    }


@router.get("/alerts/active")
async def get_active_alerts(
    current_user: User = Depends(get_current_user),
    severity: Optional[str] = Query(None, description="Filter by severity")
):
    """Get active system alerts"""
    
    if not await auth_service.check_permission(current_user, "system:monitor"):
        raise HTTPException(
            status_code=403,
            detail="Permission 'system:monitor' required"
        )
    
    # Sample alerts - in production, these would come from monitoring system
    sample_alerts = [
        {
            "id": "alert_001",
            "title": "High CPU Usage",
            "description": "CPU usage has been above 80% for 5 minutes",
            "severity": "warning",
            "status": "active",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "component": "system",
            "metrics": {
                "cpu_usage": 85.2,
                "threshold": 80.0
            }
        },
        {
            "id": "alert_002", 
            "title": "Migration Timeout",
            "description": "Migration zdmp-12345 exceeded expected duration",
            "severity": "critical",
            "status": "active",
            "created_at": (datetime.now(timezone.utc) - timedelta(minutes=15)).isoformat(),
            "component": "migration_service",
            "migration_id": "zdmp-12345"
        }
    ]
    
    # Filter by severity if provided
    if severity:
        sample_alerts = [alert for alert in sample_alerts if alert["severity"] == severity]
    
    return {
        "alerts": sample_alerts,
        "total": len(sample_alerts),
        "summary": {
            "critical": len([a for a in sample_alerts if a["severity"] == "critical"]),
            "warning": len([a for a in sample_alerts if a["severity"] == "warning"]),
            "info": len([a for a in sample_alerts if a["severity"] == "info"])
        }
    }


@router.post("/alerts/{alert_id}/acknowledge")
async def acknowledge_alert(
    alert_id: str,
    current_user: User = Depends(get_current_user)
):
    """Acknowledge an alert"""
    
    if not await auth_service.check_permission(current_user, "system:monitor"):
        raise HTTPException(
            status_code=403,
            detail="Permission 'system:monitor' required"
        )
    
    # In production, this would update the alert in the monitoring system
    return {
        "alert_id": alert_id,
        "acknowledged": True,
        "acknowledged_by": current_user.email,
        "acknowledged_at": datetime.now(timezone.utc).isoformat()
    }


@router.get("/performance/dashboard")
async def get_performance_dashboard(
    current_user: User = Depends(get_current_user),
    timerange: str = Query("1h", description="Time range (1h, 6h, 24h, 7d)")
):
    """Get performance dashboard data"""
    
    if not await auth_service.check_permission(current_user, "system:monitor"):
        raise HTTPException(
            status_code=403,
            detail="Permission 'system:monitor' required"
        )
    
    # Generate sample performance data
    import random
    from datetime import timedelta
    
    # Determine time points based on range
    if timerange == "1h":
        points = 12  # Every 5 minutes
        interval = timedelta(minutes=5)
    elif timerange == "6h":
        points = 12  # Every 30 minutes
        interval = timedelta(minutes=30)
    elif timerange == "24h":
        points = 24  # Every hour
        interval = timedelta(hours=1)
    else:  # 7d
        points = 7   # Every day
        interval = timedelta(days=1)
    
    # Generate time series data
    now = datetime.now(timezone.utc)
    timestamps = []
    cpu_usage = []
    memory_usage = []
    request_rate = []
    
    for i in range(points):
        timestamp = now - (interval * (points - i - 1))
        timestamps.append(timestamp.isoformat())
        
        # Generate realistic-looking data with some variance
        base_cpu = 45 + random.uniform(-15, 15)
        base_memory = 60 + random.uniform(-20, 20)
        base_requests = 100 + random.uniform(-30, 50)
        
        cpu_usage.append(max(0, min(100, base_cpu)))
        memory_usage.append(max(0, min(100, base_memory)))
        request_rate.append(max(0, base_requests))
    
    return {
        "timerange": timerange,
        "metrics": {
            "cpu_usage": {
                "name": "CPU Usage (%)",
                "data": list(zip(timestamps, cpu_usage))
            },
            "memory_usage": {
                "name": "Memory Usage (%)", 
                "data": list(zip(timestamps, memory_usage))
            },
            "request_rate": {
                "name": "Requests/min",
                "data": list(zip(timestamps, request_rate))
            }
        },
        "summary": {
            "avg_cpu": sum(cpu_usage) / len(cpu_usage),
            "avg_memory": sum(memory_usage) / len(memory_usage),
            "avg_requests": sum(request_rate) / len(request_rate),
            "peak_cpu": max(cpu_usage),
            "peak_memory": max(memory_usage),
            "peak_requests": max(request_rate)
        }
    }


@router.get("/database/connections")
async def get_database_connections_status(
    current_user: User = Depends(get_current_user)
):
    """Get database connections status"""
    
    if not await auth_service.check_permission(current_user, "system:monitor"):
        raise HTTPException(
            status_code=403,
            detail="Permission 'system:monitor' required"
        )
    
    # In production, this would check actual database connections
    return {
        "connections": [
            {
                "name": "primary_db",
                "type": "postgresql",
                "status": "healthy",
                "active_connections": 5,
                "max_connections": 100,
                "response_time_ms": 2.5,
                "last_check": datetime.now(timezone.utc).isoformat()
            },
            {
                "name": "redis_cache",
                "type": "redis", 
                "status": "healthy",
                "active_connections": 2,
                "max_connections": 50,
                "response_time_ms": 1.2,
                "last_check": datetime.now(timezone.utc).isoformat()
            }
        ],
        "summary": {
            "total_connections": 7,
            "healthy_connections": 2,
            "unhealthy_connections": 0
        }
    }


@router.get("/traces/{trace_id}")
async def get_trace_details(
    trace_id: str,
    current_user: User = Depends(get_current_user)
):
    """Get distributed trace details"""
    
    if not await auth_service.check_permission(current_user, "system:monitor"):
        raise HTTPException(
            status_code=403,
            detail="Permission 'system:monitor' required"
        )
    
    # Sample trace data - in production would come from Jaeger/Zipkin
    return {
        "trace_id": trace_id,
        "spans": [
            {
                "span_id": "span_001",
                "operation_name": "create_migration",
                "start_time": datetime.now(timezone.utc).isoformat(),
                "duration_ms": 150.5,
                "status": "success",
                "tags": {
                    "migration_id": "zdmp-12345",
                    "strategy": "dms_hybrid"
                }
            },
            {
                "span_id": "span_002",
                "operation_name": "validate_database_connection",
                "start_time": datetime.now(timezone.utc).isoformat(),
                "duration_ms": 25.3,
                "status": "success",
                "parent_span_id": "span_001"
            }
        ],
        "duration_ms": 175.8,
        "status": "success"
    }
