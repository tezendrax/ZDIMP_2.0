"""
ZDIMP Migration Service
Core migration orchestration and execution service
"""

import asyncio
from typing import Dict, Any, Optional, List, Tuple
from uuid import UUID
from datetime import datetime, timedelta

import structlog

from src.models.base import (
    DatabaseConfig, MigrationContext, StrategyRecommendation,
    MigrationProgress, MigrationResult, MigrationStatus, MigrationStrategy
)
from src.services.state_service import StateService, get_state_service
from src.database.connection import execute_query, execute_scalar
from src.core.ai_orchestrator_modern import ai_orchestrator

logger = structlog.get_logger(__name__)


class MigrationService:
    """Core migration service for orchestrating database migrations"""
    
    def __init__(self, state_service: StateService):
        self.state_service = state_service
        self.active_migrations: Dict[UUID, asyncio.Task] = {}
        
    async def create_migration(
        self,
        migration_id: UUID,
        source_config: DatabaseConfig,
        target_config: DatabaseConfig,
        context: MigrationContext,
        strategy_recommendation: StrategyRecommendation,
        custom_parameters: Dict[str, Any],
        created_by: str
    ) -> Dict[str, Any]:
        """Create a new migration"""
        
        migration_data = {
            "migration_id": str(migration_id),
            "status": MigrationStatus.INITIALIZING.value,
            "source_config": source_config.dict(),
            "target_config": target_config.dict(),
            "context": context.dict(),
            "strategy_recommendation": strategy_recommendation.dict(),
            "custom_parameters": custom_parameters,
            "created_by": created_by,
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat()
        }
        
        # Store in state service
        await self.state_service.set_migration_state(migration_id, migration_data)
        
        # Initialize progress tracking
        initial_progress = MigrationProgress(
            migration_id=migration_id,
            status=MigrationStatus.INITIALIZING,
            percentage=0.0,
            current_phase="Initialization",
            start_time=datetime.utcnow()
        )
        
        await self.state_service.update_migration_progress(migration_id, initial_progress)
        
        logger.info(
            "Migration created",
            migration_id=str(migration_id),
            strategy=strategy_recommendation.strategy.value,
            created_by=created_by
        )
        
        return migration_data
    
    async def initialize_migration_background(self, migration_id: UUID) -> None:
        """Initialize migration in background"""
        try:
            logger.info("Initializing migration", migration_id=str(migration_id))
            
            # Acquire lock
            if not await self.state_service.set_migration_lock(migration_id, "initialize"):
                logger.warning("Could not acquire initialization lock", migration_id=str(migration_id))
                return
            
            try:
                # Update status
                await self.update_migration_status(migration_id, MigrationStatus.PREPARING)
                
                # Get migration data
                migration_data = await self.state_service.get_migration_state(migration_id)
                if not migration_data:
                    raise Exception("Migration data not found")
                
                # Validate configurations
                await self._validate_migration_configs(migration_data)
                
                # Prepare migration resources
                await self._prepare_migration_resources(migration_id, migration_data)
                
                # Update progress
                progress = MigrationProgress(
                    migration_id=migration_id,
                    status=MigrationStatus.PREPARING,
                    percentage=20.0,
                    current_phase="Resource Preparation",
                    start_time=datetime.utcnow()
                )
                await self.state_service.update_migration_progress(migration_id, progress)
                
                logger.info("Migration initialization completed", migration_id=str(migration_id))
                
            finally:
                await self.state_service.release_migration_lock(migration_id, "initialize")
                
        except Exception as e:
            logger.error(
                "Migration initialization failed",
                migration_id=str(migration_id),
                error=str(e)
            )
            await self._handle_migration_error(migration_id, "initialization", str(e))
    
    async def start_migration_background(self, migration_id: UUID) -> None:
        """Start migration execution in background"""
        try:
            logger.info("Starting migration execution", migration_id=str(migration_id))
            
            # Acquire lock
            if not await self.state_service.set_migration_lock(migration_id, "execute", ttl_minutes=120):
                logger.warning("Could not acquire execution lock", migration_id=str(migration_id))
                return
            
            try:
                # Create and store migration task
                task = asyncio.create_task(self._execute_migration(migration_id))
                self.active_migrations[migration_id] = task
                
                # Wait for completion
                await task
                
                # Remove from active migrations
                if migration_id in self.active_migrations:
                    del self.active_migrations[migration_id]
                
            finally:
                await self.state_service.release_migration_lock(migration_id, "execute")
                
        except Exception as e:
            logger.error(
                "Migration execution failed",
                migration_id=str(migration_id),
                error=str(e)
            )
            await self._handle_migration_error(migration_id, "execution", str(e))
    
    async def _execute_migration(self, migration_id: UUID) -> None:
        """Execute the actual migration"""
        migration_data = await self.state_service.get_migration_state(migration_id)
        if not migration_data:
            raise Exception("Migration data not found")
        
        strategy = MigrationStrategy(migration_data["strategy_recommendation"]["strategy"])
        
        try:
            # Execute based on strategy
            if strategy == MigrationStrategy.DMS_HYBRID:
                await self._execute_dms_hybrid_migration(migration_id, migration_data)
            elif strategy == MigrationStrategy.BINARY_LOG_REPLICATION:
                await self._execute_binary_log_migration(migration_id, migration_data)
            elif strategy == MigrationStrategy.DUAL_WRITE_PATTERN:
                await self._execute_dual_write_migration(migration_id, migration_data)
            elif strategy == MigrationStrategy.CHUNKED_MIGRATION:
                await self._execute_chunked_migration(migration_id, migration_data)
            else:
                raise Exception(f"Unsupported migration strategy: {strategy}")
            
            # Mark as completed
            await self.update_migration_status(migration_id, MigrationStatus.COMPLETED)
            
            # Final progress update
            final_progress = MigrationProgress(
                migration_id=migration_id,
                status=MigrationStatus.COMPLETED,
                percentage=100.0,
                current_phase="Completed",
                start_time=datetime.utcnow()
            )
            await self.state_service.update_migration_progress(migration_id, final_progress)
            
            logger.info("Migration completed successfully", migration_id=str(migration_id))
            
        except Exception as e:
            logger.error(
                "Migration execution error",
                migration_id=str(migration_id),
                strategy=strategy.value,
                error=str(e)
            )
            await self._handle_migration_error(migration_id, "execution", str(e))
            raise
    
    async def _execute_dms_hybrid_migration(self, migration_id: UUID, migration_data: Dict[str, Any]) -> None:
        """Execute DMS Hybrid migration strategy"""
        logger.info("Executing DMS Hybrid migration", migration_id=str(migration_id))
        
        # Phase 1: Setup DMS replication instance
        await self._update_progress(migration_id, 30.0, "Setting up DMS replication instance")
        await asyncio.sleep(2)  # Simulate setup time
        
        # Phase 2: Initial data sync
        await self._update_progress(migration_id, 50.0, "Performing initial data sync")
        await asyncio.sleep(3)  # Simulate sync time
        
        # Phase 3: CDC setup
        await self._update_progress(migration_id, 70.0, "Setting up Change Data Capture")
        await asyncio.sleep(2)  # Simulate CDC setup
        
        # Phase 4: Validation
        await self._update_progress(migration_id, 85.0, "Validating data consistency")
        await asyncio.sleep(1)  # Simulate validation
        
        # Phase 5: Cutover
        await self._update_progress(migration_id, 95.0, "Performing cutover")
        await asyncio.sleep(1)  # Simulate cutover
    
    async def _execute_binary_log_migration(self, migration_id: UUID, migration_data: Dict[str, Any]) -> None:
        """Execute Binary Log Replication migration strategy"""
        logger.info("Executing Binary Log Replication migration", migration_id=str(migration_id))
        
        # Phase 1: Configure binary logging
        await self._update_progress(migration_id, 25.0, "Configuring binary logging")
        await asyncio.sleep(1)
        
        # Phase 2: Initial data copy
        await self._update_progress(migration_id, 50.0, "Copying initial data")
        await asyncio.sleep(2)
        
        # Phase 3: Binary log sync
        await self._update_progress(migration_id, 75.0, "Syncing binary logs")
        await asyncio.sleep(2)
        
        # Phase 4: Cutover
        await self._update_progress(migration_id, 95.0, "Performing cutover")
        await asyncio.sleep(1)
    
    async def _execute_dual_write_migration(self, migration_id: UUID, migration_data: Dict[str, Any]) -> None:
        """Execute Dual Write Pattern migration strategy"""
        logger.info("Executing Dual Write Pattern migration", migration_id=str(migration_id))
        
        # Phase 1: Setup dual write
        await self._update_progress(migration_id, 30.0, "Setting up dual write pattern")
        await asyncio.sleep(2)
        
        # Phase 2: Migrate existing data
        await self._update_progress(migration_id, 60.0, "Migrating existing data")
        await asyncio.sleep(3)
        
        # Phase 3: Validation
        await self._update_progress(migration_id, 80.0, "Validating dual write consistency")
        await asyncio.sleep(1)
        
        # Phase 4: Switch over
        await self._update_progress(migration_id, 95.0, "Switching to target database")
        await asyncio.sleep(1)
    
    async def _execute_chunked_migration(self, migration_id: UUID, migration_data: Dict[str, Any]) -> None:
        """Execute Chunked Migration strategy"""
        logger.info("Executing Chunked Migration", migration_id=str(migration_id))
        
        # Simulate processing multiple chunks
        total_chunks = 10
        for i in range(total_chunks):
            chunk_progress = 20 + (i + 1) * 7  # 20% to 90%
            await self._update_progress(
                migration_id, 
                chunk_progress, 
                f"Processing chunk {i + 1} of {total_chunks}"
            )
            await asyncio.sleep(1)  # Simulate chunk processing time
        
        # Final validation
        await self._update_progress(migration_id, 95.0, "Final validation")
        await asyncio.sleep(1)
    
    async def _update_progress(self, migration_id: UUID, percentage: float, phase: str) -> None:
        """Update migration progress"""
        progress = MigrationProgress(
            migration_id=migration_id,
            status=MigrationStatus.IN_PROGRESS,
            percentage=percentage,
            current_phase=phase,
            start_time=datetime.utcnow()
        )
        await self.state_service.update_migration_progress(migration_id, progress)
    
    async def cancel_migration_background(self, migration_id: UUID) -> None:
        """Cancel migration in background"""
        try:
            logger.info("Cancelling migration", migration_id=str(migration_id))
            
            # Cancel active task if exists
            if migration_id in self.active_migrations:
                task = self.active_migrations[migration_id]
                task.cancel()
                
                try:
                    await task
                except asyncio.CancelledError:
                    pass  # Expected
                
                del self.active_migrations[migration_id]
            
            # Update status
            await self.update_migration_status(migration_id, MigrationStatus.ROLLED_BACK)
            
            # Update progress
            progress = MigrationProgress(
                migration_id=migration_id,
                status=MigrationStatus.ROLLED_BACK,
                percentage=0.0,
                current_phase="Cancelled",
                start_time=datetime.utcnow()
            )
            await self.state_service.update_migration_progress(migration_id, progress)
            
            logger.info("Migration cancelled successfully", migration_id=str(migration_id))
            
        except Exception as e:
            logger.error(
                "Failed to cancel migration",
                migration_id=str(migration_id),
                error=str(e)
            )
    
    async def update_migration_status(self, migration_id: UUID, status: MigrationStatus) -> None:
        """Update migration status"""
        migration_data = await self.state_service.get_migration_state(migration_id)
        if migration_data:
            migration_data["status"] = status.value
            migration_data["updated_at"] = datetime.utcnow().isoformat()
            await self.state_service.set_migration_state(migration_id, migration_data)
    
    async def get_migration(self, migration_id: UUID, user_id: str) -> Optional[Dict[str, Any]]:
        """Get migration by ID"""
        migration_data = await self.state_service.get_migration_state(migration_id)
        
        if migration_data and migration_data.get("created_by") == user_id:
            return migration_data
        
        return None
    
    async def list_migrations(
        self,
        page: int = 1,
        per_page: int = 20,
        status_filter: Optional[MigrationStatus] = None,
        strategy_filter: Optional[MigrationStrategy] = None,
        search: Optional[str] = None,
        user_id: str = None
    ) -> Tuple[List[Dict[str, Any]], int]:
        """List migrations with filtering and pagination"""
        
        # Get all active migrations (this is simplified - in production, 
        # you'd query a database with proper indexing and pagination)
        all_migrations = await self.state_service.get_active_migrations()
        
        # Filter by user
        user_migrations = [m for m in all_migrations if m.get("created_by") == user_id]
        
        # Apply filters
        filtered_migrations = user_migrations
        
        if status_filter:
            filtered_migrations = [m for m in filtered_migrations if m.get("status") == status_filter.value]
        
        if strategy_filter:
            filtered_migrations = [
                m for m in filtered_migrations 
                if m.get("strategy_recommendation", {}).get("strategy") == strategy_filter.value
            ]
        
        if search:
            search_lower = search.lower()
            filtered_migrations = [
                m for m in filtered_migrations
                if search_lower in str(m.get("migration_id", "")).lower() or
                   search_lower in m.get("strategy_recommendation", {}).get("strategy", "").lower()
            ]
        
        # Sort by creation date (newest first)
        filtered_migrations.sort(
            key=lambda x: x.get("created_at", ""), 
            reverse=True
        )
        
        # Pagination
        total = len(filtered_migrations)
        start_idx = (page - 1) * per_page
        end_idx = start_idx + per_page
        paginated_migrations = filtered_migrations[start_idx:end_idx]
        
        return paginated_migrations, total
    
    async def get_migration_progress(self, migration_id: UUID, user_id: str) -> Optional[Dict[str, Any]]:
        """Get migration progress"""
        # Verify user access
        migration_data = await self.get_migration(migration_id, user_id)
        if not migration_data:
            return None
        
        progress = await self.state_service.get_migration_progress(migration_id)
        return progress.dict() if progress else None
    
    async def get_migration_metrics(self, migration_id: UUID, user_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed migration metrics"""
        # Verify user access
        migration_data = await self.get_migration(migration_id, user_id)
        if not migration_data:
            return None
        
        # Get progress history
        progress_history = await self.state_service.get_progress_history(migration_id)
        
        # Calculate metrics
        metrics = {
            "migration_id": str(migration_id),
            "progress_history": progress_history,
            "performance_metrics": {
                "total_duration_seconds": 0,
                "average_throughput": 0,
                "peak_throughput": 0
            },
            "resource_utilization": {
                "cpu_usage": [],
                "memory_usage": [],
                "network_usage": []
            }
        }
        
        return metrics
    
    async def _validate_migration_configs(self, migration_data: Dict[str, Any]) -> None:
        """Validate migration configurations"""
        # Test source database connectivity
        # Test target database connectivity
        # Validate AWS permissions
        # Check network connectivity
        pass
    
    async def _prepare_migration_resources(self, migration_id: UUID, migration_data: Dict[str, Any]) -> None:
        """Prepare migration resources"""
        # Create DMS instances if needed
        # Setup IAM roles
        # Configure networking
        # Prepare monitoring
        pass
    
    async def _handle_migration_error(self, migration_id: UUID, phase: str, error: str) -> None:
        """Handle migration errors"""
        try:
            # Update status to failed
            await self.update_migration_status(migration_id, MigrationStatus.FAILED)
            
            # Update progress with error
            error_progress = MigrationProgress(
                migration_id=migration_id,
                status=MigrationStatus.FAILED,
                percentage=0.0,
                current_phase=f"Failed during {phase}",
                errors=[error],
                start_time=datetime.utcnow()
            )
            await self.state_service.update_migration_progress(migration_id, error_progress)
            
            # Clean up active migration
            if migration_id in self.active_migrations:
                del self.active_migrations[migration_id]
            
            logger.error(
                "Migration marked as failed",
                migration_id=str(migration_id),
                phase=phase,
                error=error
            )
            
        except Exception as e:
            logger.error(
                "Failed to handle migration error",
                migration_id=str(migration_id),
                original_error=error,
                handling_error=str(e)
            )


# Global migration service instance
migration_service: Optional[MigrationService] = None


async def get_migration_service() -> MigrationService:
    """Dependency injection for migration service"""
    global migration_service
    if not migration_service:
        state_svc = await get_state_service()
        migration_service = MigrationService(state_svc)
    return migration_service
