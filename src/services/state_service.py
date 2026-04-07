"""
ZDIMP State Management Service
Redis-based distributed state management for migration tracking
"""

import json
import asyncio
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from uuid import UUID

import aioredis
import structlog

from src.config.settings import get_settings
from src.models.base import MigrationProgress, MigrationStatus

logger = structlog.get_logger(__name__)


class StateService:
    """Distributed state management using Redis"""
    
    def __init__(self):
        self.settings = get_settings()
        self.redis: Optional[aioredis.Redis] = None
        self._connection_pool: Optional[aioredis.ConnectionPool] = None
        
    async def initialize(self) -> None:
        """Initialize Redis connection"""
        try:
            # Create connection pool
            self._connection_pool = aioredis.ConnectionPool.from_url(
                self.settings.redis.connection_url,
                max_connections=self.settings.redis.max_connections,
                socket_timeout=self.settings.redis.socket_timeout,
                socket_connect_timeout=self.settings.redis.socket_connect_timeout,
                health_check_interval=self.settings.redis.health_check_interval,
                retry_on_timeout=self.settings.redis.retry_on_timeout
            )
            
            # Create Redis client
            self.redis = aioredis.Redis(connection_pool=self._connection_pool)
            
            # Test connection
            await self.redis.ping()
            
            logger.info("Redis state service initialized successfully")
            
        except Exception as e:
            logger.error("Failed to initialize Redis state service", error=str(e))
            raise
    
    async def close(self) -> None:
        """Close Redis connections"""
        if self.redis:
            await self.redis.close()
        if self._connection_pool:
            await self._connection_pool.disconnect()
        logger.info("Redis state service closed")
    
    async def set_migration_state(
        self, 
        migration_id: UUID, 
        state: Dict[str, Any],
        ttl_hours: int = 24
    ) -> None:
        """Set migration state with TTL"""
        try:
            key = f"migration:state:{migration_id}"
            state_data = {
                **state,
                "updated_at": datetime.utcnow().isoformat(),
                "migration_id": str(migration_id)
            }
            
            await self.redis.setex(
                key,
                timedelta(hours=ttl_hours),
                json.dumps(state_data, default=str)
            )
            
            logger.debug(
                "Migration state updated",
                migration_id=str(migration_id),
                status=state.get("status")
            )
            
        except Exception as e:
            logger.error(
                "Failed to set migration state",
                migration_id=str(migration_id),
                error=str(e)
            )
            raise
    
    async def get_migration_state(self, migration_id: UUID) -> Optional[Dict[str, Any]]:
        """Get migration state"""
        try:
            key = f"migration:state:{migration_id}"
            state_data = await self.redis.get(key)
            
            if state_data:
                return json.loads(state_data)
            
            return None
            
        except Exception as e:
            logger.error(
                "Failed to get migration state",
                migration_id=str(migration_id),
                error=str(e)
            )
            return None
    
    async def update_migration_progress(
        self, 
        migration_id: UUID, 
        progress: MigrationProgress
    ) -> None:
        """Update migration progress with real-time broadcasting"""
        try:
            # Update progress in state
            await self.set_migration_state(migration_id, progress.dict())
            
            # Publish progress update to subscribers
            channel = f"migration:progress:{migration_id}"
            await self.redis.publish(
                channel,
                json.dumps(progress.dict(), default=str)
            )
            
            # Store in progress history
            history_key = f"migration:progress_history:{migration_id}"
            await self.redis.lpush(
                history_key,
                json.dumps({
                    "timestamp": datetime.utcnow().isoformat(),
                    "progress": progress.dict()
                }, default=str)
            )
            
            # Keep only last 100 progress updates
            await self.redis.ltrim(history_key, 0, 99)
            
            # Set TTL on history
            await self.redis.expire(history_key, timedelta(days=7))
            
            logger.debug(
                "Migration progress updated",
                migration_id=str(migration_id),
                percentage=progress.percentage,
                status=progress.status.value
            )
            
        except Exception as e:
            logger.error(
                "Failed to update migration progress",
                migration_id=str(migration_id),
                error=str(e)
            )
            raise
    
    async def get_migration_progress(self, migration_id: UUID) -> Optional[MigrationProgress]:
        """Get current migration progress"""
        try:
            state = await self.get_migration_state(migration_id)
            
            if state:
                return MigrationProgress(**state)
            
            return None
            
        except Exception as e:
            logger.error(
                "Failed to get migration progress",
                migration_id=str(migration_id),
                error=str(e)
            )
            return None
    
    async def get_progress_history(
        self, 
        migration_id: UUID, 
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Get migration progress history"""
        try:
            history_key = f"migration:progress_history:{migration_id}"
            history_data = await self.redis.lrange(history_key, 0, limit - 1)
            
            history = []
            for item in history_data:
                try:
                    history.append(json.loads(item))
                except json.JSONDecodeError:
                    continue
            
            return history
            
        except Exception as e:
            logger.error(
                "Failed to get progress history",
                migration_id=str(migration_id),
                error=str(e)
            )
            return []
    
    async def subscribe_to_progress(self, migration_id: UUID):
        """Subscribe to real-time progress updates"""
        try:
            pubsub = self.redis.pubsub()
            channel = f"migration:progress:{migration_id}"
            
            await pubsub.subscribe(channel)
            
            logger.info(
                "Subscribed to migration progress",
                migration_id=str(migration_id),
                channel=channel
            )
            
            return pubsub
            
        except Exception as e:
            logger.error(
                "Failed to subscribe to progress",
                migration_id=str(migration_id),
                error=str(e)
            )
            raise
    
    async def set_migration_lock(
        self, 
        migration_id: UUID, 
        operation: str,
        ttl_minutes: int = 30
    ) -> bool:
        """Acquire distributed lock for migration operation"""
        try:
            lock_key = f"migration:lock:{migration_id}:{operation}"
            lock_value = f"{datetime.utcnow().isoformat()}:{operation}"
            
            # Try to acquire lock with NX (not exists) and EX (expiry)
            result = await self.redis.set(
                lock_key,
                lock_value,
                nx=True,
                ex=ttl_minutes * 60
            )
            
            if result:
                logger.debug(
                    "Migration lock acquired",
                    migration_id=str(migration_id),
                    operation=operation
                )
                return True
            else:
                logger.warning(
                    "Migration lock already exists",
                    migration_id=str(migration_id),
                    operation=operation
                )
                return False
                
        except Exception as e:
            logger.error(
                "Failed to acquire migration lock",
                migration_id=str(migration_id),
                operation=operation,
                error=str(e)
            )
            return False
    
    async def release_migration_lock(
        self, 
        migration_id: UUID, 
        operation: str
    ) -> None:
        """Release distributed lock"""
        try:
            lock_key = f"migration:lock:{migration_id}:{operation}"
            await self.redis.delete(lock_key)
            
            logger.debug(
                "Migration lock released",
                migration_id=str(migration_id),
                operation=operation
            )
            
        except Exception as e:
            logger.error(
                "Failed to release migration lock",
                migration_id=str(migration_id),
                operation=operation,
                error=str(e)
            )
    
    async def cache_set(
        self, 
        key: str, 
        value: Any, 
        ttl_minutes: int = 60
    ) -> None:
        """Set cached value with TTL"""
        try:
            cache_key = f"cache:{key}"
            await self.redis.setex(
                cache_key,
                timedelta(minutes=ttl_minutes),
                json.dumps(value, default=str)
            )
            
        except Exception as e:
            logger.error("Failed to set cache", key=key, error=str(e))
    
    async def cache_get(self, key: str) -> Optional[Any]:
        """Get cached value"""
        try:
            cache_key = f"cache:{key}"
            value = await self.redis.get(cache_key)
            
            if value:
                return json.loads(value)
            
            return None
            
        except Exception as e:
            logger.error("Failed to get cache", key=key, error=str(e))
            return None
    
    async def cache_delete(self, key: str) -> None:
        """Delete cached value"""
        try:
            cache_key = f"cache:{key}"
            await self.redis.delete(cache_key)
            
        except Exception as e:
            logger.error("Failed to delete cache", key=key, error=str(e))
    
    async def get_active_migrations(self) -> List[Dict[str, Any]]:
        """Get all active migrations"""
        try:
            # Scan for all migration state keys
            active_migrations = []
            async for key in self.redis.scan_iter(match="migration:state:*"):
                state_data = await self.redis.get(key)
                if state_data:
                    state = json.loads(state_data)
                    status = state.get("status")
                    
                    # Only include active migrations
                    if status in [
                        MigrationStatus.INITIALIZING.value,
                        MigrationStatus.PREPARING.value,
                        MigrationStatus.IN_PROGRESS.value,
                        MigrationStatus.CUTOVER.value,
                        MigrationStatus.VALIDATING.value,
                        MigrationStatus.ROLLING_BACK.value
                    ]:
                        active_migrations.append(state)
            
            return active_migrations
            
        except Exception as e:
            logger.error("Failed to get active migrations", error=str(e))
            return []
    
    async def cleanup_expired_states(self) -> int:
        """Cleanup expired migration states and return count"""
        try:
            cleaned = 0
            
            # Find expired keys (this is a simplified approach)
            async for key in self.redis.scan_iter(match="migration:*"):
                ttl = await self.redis.ttl(key)
                if ttl == -1:  # No TTL set, might be expired
                    # Get the data and check if it's old
                    data = await self.redis.get(key)
                    if data:
                        try:
                            parsed = json.loads(data)
                            updated_at = datetime.fromisoformat(parsed.get("updated_at", ""))
                            if datetime.utcnow() - updated_at > timedelta(days=7):
                                await self.redis.delete(key)
                                cleaned += 1
                        except (json.JSONDecodeError, ValueError):
                            # Delete malformed data
                            await self.redis.delete(key)
                            cleaned += 1
            
            if cleaned > 0:
                logger.info("Cleaned up expired migration states", count=cleaned)
            
            return cleaned
            
        except Exception as e:
            logger.error("Failed to cleanup expired states", error=str(e))
            return 0
    
    async def health_check(self) -> Dict[str, Any]:
        """Redis health check"""
        try:
            start_time = datetime.utcnow()
            
            # Test basic operations
            await self.redis.ping()
            
            # Test set/get
            test_key = f"health_check:{start_time.timestamp()}"
            await self.redis.setex(test_key, timedelta(seconds=10), "test")
            test_value = await self.redis.get(test_key)
            await self.redis.delete(test_key)
            
            duration = (datetime.utcnow() - start_time).total_seconds()
            
            return {
                "status": "healthy",
                "response_time_ms": duration * 1000,
                "test_success": test_value == b"test",
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }


# Global state service instance
state_service = StateService()


async def get_state_service() -> StateService:
    """Dependency injection for state service"""
    return state_service


# Initialize state service for FastAPI startup
async def initialize_state_service() -> None:
    """Initialize state service on application startup"""
    await state_service.initialize()
    logger.info("State service initialization completed")


async def cleanup_state_service() -> None:
    """Cleanup state service on application shutdown"""
    await state_service.close()
    logger.info("State service cleanup completed")
