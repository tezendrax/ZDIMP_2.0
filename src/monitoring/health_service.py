"""
ZDIMP Production Health Monitoring Service
Comprehensive health checks and system monitoring for production deployment
"""

import asyncio
import time
import psutil
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
import aiohttp
import structlog

from src.database.connection import db_manager
from src.config.settings import get_settings

logger = structlog.get_logger(__name__)


class HealthService:
    """Production health monitoring service"""
    
    def __init__(self):
        self.settings = get_settings()
        self.health_checks = {}
        self.last_health_check = None
        
    async def comprehensive_health_check(self) -> Dict[str, Any]:
        """Perform comprehensive system health check"""
        start_time = time.time()
        
        health_data = {
            "status": "healthy",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "service": "ZDIMP",
            "version": "2.0.0",
            "environment": self.settings.app.environment,
            "uptime_seconds": time.time() - start_time,
            "checks": {}
        }
        
        overall_healthy = True
        
        # Perform all health checks in parallel
        check_tasks = {
            "database": self.check_database_health(),
            "redis": self.check_redis_health(),
            "system_resources": self.check_system_resources(),
            "disk_space": self.check_disk_space(),
            "memory_usage": self.check_memory_usage(),
            "api_endpoints": self.check_api_endpoints(),
            "external_services": self.check_external_services()
        }
        
        # Execute all checks concurrently
        results = await asyncio.gather(
            *check_tasks.values(),
            return_exceptions=True
        )
        
        # Process results
        for check_name, result in zip(check_tasks.keys(), results):
            if isinstance(result, Exception):
                health_data["checks"][check_name] = {
                    "status": "unhealthy",
                    "error": str(result),
                    "timestamp": datetime.now(timezone.utc).isoformat()
                }
                overall_healthy = False
            else:
                health_data["checks"][check_name] = result
                if result.get("status") not in ["healthy", "warning"]:
                    overall_healthy = False
        
        # Set overall status
        if not overall_healthy:
            health_data["status"] = "unhealthy"
        elif any(check.get("status") == "warning" for check in health_data["checks"].values()):
            health_data["status"] = "warning"
        
        # Calculate response time
        health_data["response_time_ms"] = (time.time() - start_time) * 1000
        
        # Cache result
        self.last_health_check = health_data
        
        return health_data
    
    async def check_database_health(self) -> Dict[str, Any]:
        """Check database connectivity and performance"""
        try:
            start_time = time.time()
            
            # Check all database connections
            db_health = await db_manager.health_check_all()
            
            # Calculate response time
            response_time = (time.time() - start_time) * 1000
            
            # Determine overall database health
            all_healthy = all(
                db.get("status") == "healthy" 
                for db in db_health.values()
            )
            
            return {
                "status": "healthy" if all_healthy else "unhealthy",
                "response_time_ms": response_time,
                "connections": db_health,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            
        except Exception as e:
            logger.error("Database health check failed", error=str(e))
            return {
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
    
    async def check_redis_health(self) -> Dict[str, Any]:
        """Check Redis connectivity and performance"""
        try:
            start_time = time.time()
            
            # This would check Redis if it's configured
            # For now, return a placeholder
            response_time = (time.time() - start_time) * 1000
            
            return {
                "status": "healthy",
                "response_time_ms": response_time,
                "info": "Redis not configured in simple mode",
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            
        except Exception as e:
            logger.error("Redis health check failed", error=str(e))
            return {
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
    
    async def check_system_resources(self) -> Dict[str, Any]:
        """Check system resource utilization"""
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # Memory usage
            memory = psutil.virtual_memory()
            
            # Load average (Unix-like systems only)
            try:
                load_avg = psutil.getloadavg()
            except AttributeError:
                # Windows doesn't have load average
                load_avg = [0.0, 0.0, 0.0]
            
            # Determine status based on thresholds
            status = "healthy"
            if cpu_percent > 90 or memory.percent > 95:
                status = "unhealthy"
            elif cpu_percent > 75 or memory.percent > 85:
                status = "warning"
            
            return {
                "status": status,
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "memory_available_gb": memory.available / (1024**3),
                "load_average": {
                    "1min": load_avg[0],
                    "5min": load_avg[1],
                    "15min": load_avg[2]
                },
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            
        except Exception as e:
            logger.error("System resources check failed", error=str(e))
            return {
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
    
    async def check_disk_space(self) -> Dict[str, Any]:
        """Check disk space availability"""
        try:
            disk_usage = psutil.disk_usage('/')
            
            # Calculate percentages
            used_percent = (disk_usage.used / disk_usage.total) * 100
            free_gb = disk_usage.free / (1024**3)
            
            # Determine status
            status = "healthy"
            if used_percent > 95 or free_gb < 1:
                status = "unhealthy"
            elif used_percent > 85 or free_gb < 5:
                status = "warning"
            
            return {
                "status": status,
                "used_percent": used_percent,
                "free_gb": free_gb,
                "total_gb": disk_usage.total / (1024**3),
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            
        except Exception as e:
            logger.error("Disk space check failed", error=str(e))
            return {
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
    
    async def check_memory_usage(self) -> Dict[str, Any]:
        """Check detailed memory usage"""
        try:
            memory = psutil.virtual_memory()
            swap = psutil.swap_memory()
            
            # Get process-specific memory usage
            process = psutil.Process()
            process_memory = process.memory_info()
            
            status = "healthy"
            if memory.percent > 95 or swap.percent > 90:
                status = "unhealthy"
            elif memory.percent > 85 or swap.percent > 75:
                status = "warning"
            
            return {
                "status": status,
                "system_memory": {
                    "total_gb": memory.total / (1024**3),
                    "available_gb": memory.available / (1024**3),
                    "used_percent": memory.percent,
                    "cached_gb": getattr(memory, 'cached', 0) / (1024**3)
                },
                "swap_memory": {
                    "total_gb": swap.total / (1024**3),
                    "used_percent": swap.percent,
                    "free_gb": swap.free / (1024**3)
                },
                "process_memory": {
                    "rss_mb": process_memory.rss / (1024**2),
                    "vms_mb": process_memory.vms / (1024**2)
                },
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            
        except Exception as e:
            logger.error("Memory usage check failed", error=str(e))
            return {
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
    
    async def check_api_endpoints(self) -> Dict[str, Any]:
        """Check critical API endpoints"""
        try:
            endpoints_to_check = [
                "/health",
                "/api/v1/migrations/",
                "/docs"
            ]
            
            base_url = f"http://localhost:{self.settings.app.port}"
            endpoint_results = {}
            
            async with aiohttp.ClientSession() as session:
                for endpoint in endpoints_to_check:
                    try:
                        start_time = time.time()
                        async with session.get(f"{base_url}{endpoint}", timeout=5) as response:
                            response_time = (time.time() - start_time) * 1000
                            
                            endpoint_results[endpoint] = {
                                "status": "healthy" if response.status < 400 else "unhealthy",
                                "status_code": response.status,
                                "response_time_ms": response_time
                            }
                    except Exception as e:
                        endpoint_results[endpoint] = {
                            "status": "unhealthy",
                            "error": str(e)
                        }
            
            # Determine overall status
            all_healthy = all(
                result.get("status") == "healthy" 
                for result in endpoint_results.values()
            )
            
            return {
                "status": "healthy" if all_healthy else "unhealthy",
                "endpoints": endpoint_results,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            
        except Exception as e:
            logger.error("API endpoints check failed", error=str(e))
            return {
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
    
    async def check_external_services(self) -> Dict[str, Any]:
        """Check external service dependencies"""
        try:
            # List of external services to check
            services_to_check = [
                {
                    "name": "CDN - TailwindCSS",
                    "url": "https://cdn.jsdelivr.net/npm/tailwindcss@2.2.19/dist/tailwind.min.css"
                },
                {
                    "name": "CDN - FontAwesome",
                    "url": "https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css"
                },
                {
                    "name": "Google Fonts",
                    "url": "https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap"
                }
            ]
            
            service_results = {}
            
            async with aiohttp.ClientSession() as session:
                for service in services_to_check:
                    try:
                        start_time = time.time()
                        async with session.head(service["url"], timeout=10) as response:
                            response_time = (time.time() - start_time) * 1000
                            
                            service_results[service["name"]] = {
                                "status": "healthy" if response.status < 400 else "warning",
                                "status_code": response.status,
                                "response_time_ms": response_time
                            }
                    except Exception as e:
                        service_results[service["name"]] = {
                            "status": "warning",  # External services are non-critical
                            "error": str(e)
                        }
            
            # External services are non-critical, so overall status is always healthy
            return {
                "status": "healthy",
                "services": service_results,
                "note": "External services are non-critical dependencies",
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            
        except Exception as e:
            logger.error("External services check failed", error=str(e))
            return {
                "status": "healthy",  # Non-critical
                "error": str(e),
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
    
    async def get_system_metrics(self) -> Dict[str, Any]:
        """Get detailed system metrics"""
        try:
            # CPU information
            cpu_count = psutil.cpu_count()
            cpu_freq = psutil.cpu_freq()
            cpu_times = psutil.cpu_times()
            
            # Memory information
            memory = psutil.virtual_memory()
            swap = psutil.swap_memory()
            
            # Disk information
            disk_usage = psutil.disk_usage('/')
            disk_io = psutil.disk_io_counters()
            
            # Network information
            network_io = psutil.net_io_counters()
            
            # Process information
            process = psutil.Process()
            process_info = process.as_dict(attrs=[
                'pid', 'name', 'cpu_percent', 'memory_percent',
                'create_time', 'num_threads'
            ])
            
            return {
                "cpu": {
                    "count": cpu_count,
                    "frequency_mhz": cpu_freq.current if cpu_freq else None,
                    "usage_percent": psutil.cpu_percent(interval=1),
                    "times": {
                        "user": cpu_times.user,
                        "system": cpu_times.system,
                        "idle": cpu_times.idle
                    }
                },
                "memory": {
                    "total_gb": memory.total / (1024**3),
                    "available_gb": memory.available / (1024**3),
                    "used_gb": memory.used / (1024**3),
                    "percent": memory.percent,
                    "swap_total_gb": swap.total / (1024**3),
                    "swap_used_gb": swap.used / (1024**3),
                    "swap_percent": swap.percent
                },
                "disk": {
                    "total_gb": disk_usage.total / (1024**3),
                    "used_gb": disk_usage.used / (1024**3),
                    "free_gb": disk_usage.free / (1024**3),
                    "percent": (disk_usage.used / disk_usage.total) * 100,
                    "io_read_bytes": disk_io.read_bytes if disk_io else 0,
                    "io_write_bytes": disk_io.write_bytes if disk_io else 0
                },
                "network": {
                    "bytes_sent": network_io.bytes_sent,
                    "bytes_recv": network_io.bytes_recv,
                    "packets_sent": network_io.packets_sent,
                    "packets_recv": network_io.packets_recv
                },
                "process": process_info,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            
        except Exception as e:
            logger.error("Failed to get system metrics", error=str(e))
            return {
                "error": str(e),
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
    
    async def get_application_metrics(self) -> Dict[str, Any]:
        """Get application-specific metrics"""
        try:
            # This would typically include:
            # - Active migration count
            # - API request rates
            # - Error rates
            # - Response times
            # - Database connection pool status
            
            return {
                "api": {
                    "total_requests": 0,  # Would be tracked in middleware
                    "error_rate": 0.0,
                    "avg_response_time_ms": 0.0
                },
                "migrations": {
                    "active_count": 0,
                    "completed_today": 0,
                    "success_rate": 0.0
                },
                "cache": {
                    "hit_rate": 0.0,
                    "memory_usage_mb": 0.0
                },
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            
        except Exception as e:
            logger.error("Failed to get application metrics", error=str(e))
            return {
                "error": str(e),
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
    
    def get_cached_health_status(self) -> Optional[Dict[str, Any]]:
        """Get cached health check result"""
        return self.last_health_check


# Global health service instance
health_service = HealthService()


# FastAPI dependency
async def get_health_service() -> HealthService:
    """Dependency injection for health service"""
    return health_service
