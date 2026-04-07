"""
ZDIMP Modern Database Layer
Async database connections with advanced pooling and monitoring
"""

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Dict, Any, Optional, List
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import (
    create_async_engine, 
    AsyncEngine, 
    AsyncSession, 
    async_sessionmaker
)
from sqlalchemy.pool import NullPool, QueuePool
from sqlalchemy import text, event
from sqlalchemy.exc import SQLAlchemyError, DisconnectionError
from sqlalchemy.engine.events import PoolEvents
import structlog

from src.config.settings import get_settings
from src.models.base import DatabaseConfig

logger = structlog.get_logger(__name__)


class DatabaseConnectionManager:
    """Advanced async database connection manager with monitoring"""
    
    def __init__(self, config: DatabaseConfig):
        self.config = config
        self.settings = get_settings()
        self._engine: Optional[AsyncEngine] = None
        self._session_factory: Optional[async_sessionmaker] = None
        self._connection_stats = {
            'total_connections': 0,
            'active_connections': 0,
            'failed_connections': 0,
            'last_health_check': None,
            'avg_query_time': 0.0,
            'slow_queries': 0
        }
        
    async def initialize(self) -> None:
        """Initialize database engine and connection pool"""
        try:
            logger.info(
                "Initializing database connection",
                host=self.config.host,
                database=self.config.database,
                engine=self.config.engine
            )
            
            # Create async engine with optimized settings
            self._engine = create_async_engine(
                self.config.connection_url,
                
                # Connection pool settings
                poolclass=QueuePool,
                pool_size=self.settings.database.pool_size,
                max_overflow=self.settings.database.max_overflow,
                pool_timeout=self.settings.database.pool_timeout,
                pool_recycle=self.settings.database.pool_recycle,
                pool_pre_ping=True,  # Validate connections before use
                
                # Performance settings
                connect_args={
                    "server_side_cursors": True,
                    "prepared_statement_cache_size": 100,
                    "statement_cache_size": 100,
                },
                
                # Monitoring and debugging
                echo=self.settings.app.debug,
                echo_pool=self.settings.app.debug,
                
                # Error handling
                pool_reset_on_return='commit',
                isolation_level="READ_COMMITTED"
            )
            
            # Set up event listeners for monitoring
            self._setup_event_listeners()
            
            # Create session factory
            self._session_factory = async_sessionmaker(
                bind=self._engine,
                class_=AsyncSession,
                expire_on_commit=False,
                autoflush=True,
                autocommit=False
            )
            
            # Perform initial health check
            await self.health_check()
            
            logger.info("Database connection initialized successfully")
            
        except Exception as e:
            logger.error("Failed to initialize database connection", error=str(e))
            raise
    
    def _setup_event_listeners(self) -> None:
        """Setup SQLAlchemy event listeners for monitoring"""
        
        @event.listens_for(self._engine.sync_engine, "connect")
        def on_connect(dbapi_connection, connection_record):
            """Track new connections"""
            self._connection_stats['total_connections'] += 1
            self._connection_stats['active_connections'] += 1
            
            logger.debug(
                "Database connection established",
                total_connections=self._connection_stats['total_connections'],
                active_connections=self._connection_stats['active_connections']
            )
        
        @event.listens_for(self._engine.sync_engine, "close")
        def on_close(dbapi_connection, connection_record):
            """Track closed connections"""
            self._connection_stats['active_connections'] -= 1
            
            logger.debug(
                "Database connection closed",
                active_connections=self._connection_stats['active_connections']
            )
        
        @event.listens_for(self._engine.sync_engine, "handle_error")
        def on_error(exception_context):
            """Track connection errors"""
            self._connection_stats['failed_connections'] += 1
            
            logger.error(
                "Database connection error",
                error=str(exception_context.original_exception),
                failed_connections=self._connection_stats['failed_connections']
            )
    
    @asynccontextmanager
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        """Get async database session with automatic cleanup"""
        if not self._session_factory:
            raise RuntimeError("Database not initialized. Call initialize() first.")
        
        session = self._session_factory()
        start_time = datetime.utcnow()
        
        try:
            logger.debug("Database session created")
            yield session
            await session.commit()
            
        except Exception as e:
            logger.error("Database session error, rolling back", error=str(e))
            await session.rollback()
            raise
            
        finally:
            # Track session duration
            duration = (datetime.utcnow() - start_time).total_seconds()
            self._update_query_stats(duration)
            
            await session.close()
            logger.debug("Database session closed", duration_seconds=duration)
    
    async def execute_query(
        self, 
        query: str, 
        parameters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Execute a query and return results"""
        start_time = datetime.utcnow()
        
        try:
            async with self.get_session() as session:
                result = await session.execute(text(query), parameters or {})
                rows = result.fetchall()
                
                # Convert to dict format
                columns = result.keys()
                results = [dict(zip(columns, row)) for row in rows]
                
                duration = (datetime.utcnow() - start_time).total_seconds()
                
                logger.debug(
                    "Query executed successfully",
                    query=query[:100] + "..." if len(query) > 100 else query,
                    rows_returned=len(results),
                    duration_seconds=duration
                )
                
                return results
                
        except Exception as e:
            duration = (datetime.utcnow() - start_time).total_seconds()
            logger.error(
                "Query execution failed",
                query=query[:100] + "..." if len(query) > 100 else query,
                error=str(e),
                duration_seconds=duration
            )
            raise
    
    async def execute_scalar(
        self, 
        query: str, 
        parameters: Optional[Dict[str, Any]] = None
    ) -> Any:
        """Execute a query and return single scalar value"""
        try:
            async with self.get_session() as session:
                result = await session.execute(text(query), parameters or {})
                value = result.scalar()
                
                logger.debug(
                    "Scalar query executed",
                    query=query[:100] + "..." if len(query) > 100 else query,
                    result=str(value)[:100] if value else None
                )
                
                return value
                
        except Exception as e:
            logger.error(
                "Scalar query execution failed",
                query=query[:100] + "..." if len(query) > 100 else query,
                error=str(e)
            )
            raise
    
    async def execute_many(
        self, 
        query: str, 
        parameters_list: List[Dict[str, Any]]
    ) -> None:
        """Execute a query multiple times with different parameters"""
        start_time = datetime.utcnow()
        
        try:
            async with self.get_session() as session:
                for parameters in parameters_list:
                    await session.execute(text(query), parameters)
                
                duration = (datetime.utcnow() - start_time).total_seconds()
                
                logger.debug(
                    "Batch query executed",
                    query=query[:100] + "..." if len(query) > 100 else query,
                    batch_size=len(parameters_list),
                    duration_seconds=duration
                )
                
        except Exception as e:
            duration = (datetime.utcnow() - start_time).total_seconds()
            logger.error(
                "Batch query execution failed",
                query=query[:100] + "..." if len(query) > 100 else query,
                batch_size=len(parameters_list),
                error=str(e),
                duration_seconds=duration
            )
            raise
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform database health check"""
        start_time = datetime.utcnow()
        
        try:
            # Simple connectivity test
            result = await self.execute_scalar("SELECT 1")
            
            if result != 1:
                raise Exception("Health check query returned unexpected result")
            
            # Update stats
            self._connection_stats['last_health_check'] = datetime.utcnow()
            duration = (datetime.utcnow() - start_time).total_seconds()
            
            health_status = {
                'status': 'healthy',
                'response_time_ms': duration * 1000,
                'timestamp': datetime.utcnow().isoformat(),
                'connection_stats': self._connection_stats.copy()
            }
            
            logger.info("Database health check passed", **health_status)
            return health_status
            
        except Exception as e:
            duration = (datetime.utcnow() - start_time).total_seconds()
            
            health_status = {
                'status': 'unhealthy',
                'error': str(e),
                'response_time_ms': duration * 1000,
                'timestamp': datetime.utcnow().isoformat(),
                'connection_stats': self._connection_stats.copy()
            }
            
            logger.error("Database health check failed", **health_status)
            return health_status
    
    async def get_connection_info(self) -> Dict[str, Any]:
        """Get detailed connection information"""
        if not self._engine:
            return {'status': 'not_initialized'}
        
        pool = self._engine.pool
        
        return {
            'pool_size': pool.size(),
            'checked_in_connections': pool.checkedin(),
            'checked_out_connections': pool.checkedout(),
            'overflow_connections': pool.overflow(),
            'invalid_connections': pool.invalid(),
            'total_connections': self._connection_stats['total_connections'],
            'active_connections': self._connection_stats['active_connections'],
            'failed_connections': self._connection_stats['failed_connections'],
            'last_health_check': self._connection_stats['last_health_check'],
            'avg_query_time': self._connection_stats['avg_query_time'],
            'slow_queries': self._connection_stats['slow_queries']
        }
    
    def _update_query_stats(self, duration: float) -> None:
        """Update query performance statistics"""
        # Update average query time (simple moving average)
        if self._connection_stats['avg_query_time'] == 0:
            self._connection_stats['avg_query_time'] = duration
        else:
            # Weighted average with decay
            alpha = 0.1
            self._connection_stats['avg_query_time'] = (
                alpha * duration + 
                (1 - alpha) * self._connection_stats['avg_query_time']
            )
        
        # Track slow queries
        slow_query_threshold = self.settings.monitoring.slow_query_threshold_ms / 1000
        if duration > slow_query_threshold:
            self._connection_stats['slow_queries'] += 1
    
    async def close(self) -> None:
        """Close database connections and cleanup"""
        if self._engine:
            logger.info("Closing database connections")
            await self._engine.dispose()
            self._engine = None
            self._session_factory = None
            logger.info("Database connections closed")


class DatabaseManager:
    """Global database manager with multiple connection support"""
    
    def __init__(self):
        self._connections: Dict[str, DatabaseConnectionManager] = {}
        self._primary_connection: Optional[str] = None
    
    async def add_connection(
        self, 
        name: str, 
        config: DatabaseConfig, 
        is_primary: bool = False
    ) -> None:
        """Add a new database connection"""
        if name in self._connections:
            raise ValueError(f"Connection '{name}' already exists")
        
        connection = DatabaseConnectionManager(config)
        await connection.initialize()
        
        self._connections[name] = connection
        
        if is_primary or not self._primary_connection:
            self._primary_connection = name
        
        logger.info(
            "Database connection added",
            name=name,
            is_primary=is_primary,
            host=config.host,
            database=config.database
        )
    
    def get_connection(self, name: Optional[str] = None) -> DatabaseConnectionManager:
        """Get database connection by name or primary"""
        connection_name = name or self._primary_connection
        
        if not connection_name:
            raise RuntimeError("No database connections available")
        
        if connection_name not in self._connections:
            raise ValueError(f"Connection '{connection_name}' not found")
        
        return self._connections[connection_name]
    
    async def health_check_all(self) -> Dict[str, Dict[str, Any]]:
        """Perform health check on all connections"""
        results = {}
        
        for name, connection in self._connections.items():
            try:
                results[name] = await connection.health_check()
            except Exception as e:
                results[name] = {
                    'status': 'error',
                    'error': str(e),
                    'timestamp': datetime.utcnow().isoformat()
                }
        
        return results
    
    async def get_all_connection_info(self) -> Dict[str, Dict[str, Any]]:
        """Get connection info for all connections"""
        results = {}
        
        for name, connection in self._connections.items():
            try:
                results[name] = await connection.get_connection_info()
            except Exception as e:
                results[name] = {
                    'status': 'error',
                    'error': str(e)
                }
        
        return results
    
    async def close_all(self) -> None:
        """Close all database connections"""
        logger.info("Closing all database connections")
        
        for name, connection in self._connections.items():
            try:
                await connection.close()
                logger.info(f"Closed connection: {name}")
            except Exception as e:
                logger.error(f"Error closing connection {name}: {e}")
        
        self._connections.clear()
        self._primary_connection = None
        logger.info("All database connections closed")


# Global database manager instance
db_manager = DatabaseManager()


# Convenience functions
async def get_db_session(connection_name: Optional[str] = None):
    """Get database session (dependency injection for FastAPI)"""
    connection = db_manager.get_connection(connection_name)
    async with connection.get_session() as session:
        yield session


async def execute_query(
    query: str, 
    parameters: Optional[Dict[str, Any]] = None,
    connection_name: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Execute query on specified or primary connection"""
    connection = db_manager.get_connection(connection_name)
    return await connection.execute_query(query, parameters)


async def execute_scalar(
    query: str, 
    parameters: Optional[Dict[str, Any]] = None,
    connection_name: Optional[str] = None
) -> Any:
    """Execute scalar query on specified or primary connection"""
    connection = db_manager.get_connection(connection_name)
    return await connection.execute_scalar(query, parameters)


async def database_health_check(connection_name: Optional[str] = None) -> Dict[str, Any]:
    """Perform health check on specified or primary connection"""
    if connection_name:
        connection = db_manager.get_connection(connection_name)
        return await connection.health_check()
    else:
        return await db_manager.health_check_all()


# Database initialization for FastAPI startup
async def initialize_database() -> None:
    """Initialize database connections on application startup"""
    settings = get_settings()
    
    # Create primary database connection
    primary_config = DatabaseConfig(
        host=settings.database.host,
        port=settings.database.port,
        username=settings.database.username,
        password=settings.database.password.get_secret_value(),
        database=settings.database.database,
        engine=settings.database.engine
    )
    
    await db_manager.add_connection("primary", primary_config, is_primary=True)
    
    logger.info("Database initialization completed")


async def cleanup_database() -> None:
    """Cleanup database connections on application shutdown"""
    await db_manager.close_all()
    logger.info("Database cleanup completed")
