"""
ZDIMP Production Database Initialization
Creates database schema and initial data for production deployment
"""

import asyncio
import os
from datetime import datetime, timezone
from typing import Optional
import hashlib
import secrets

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
import structlog

from src.database.models import (
    Base, User, SystemConfiguration, DatabaseConnection,
    MigrationStatusEnum, BusinessCriticalityEnum
)
from src.config.settings import get_settings

logger = structlog.get_logger(__name__)


class DatabaseInitializer:
    """Production database initialization and setup"""
    
    def __init__(self, database_url: Optional[str] = None):
        self.settings = get_settings()
        self.database_url = database_url or self.settings.get_database_url()
        self.engine = None
        self.session_factory = None
    
    async def initialize(self):
        """Initialize database with schema and default data"""
        try:
            logger.info("Starting database initialization")
            
            # Create engine
            self.engine = create_async_engine(
                self.database_url,
                echo=self.settings.app.debug,
                pool_pre_ping=True,
                pool_size=5,
                max_overflow=10
            )
            
            # Create session factory
            self.session_factory = sessionmaker(
                bind=self.engine,
                class_=AsyncSession,
                expire_on_commit=False
            )
            
            # Create all tables
            await self.create_tables()
            
            # Create default data
            await self.create_default_data()
            
            logger.info("Database initialization completed successfully")
            
        except Exception as e:
            logger.error("Database initialization failed", error=str(e))
            raise
    
    async def create_tables(self):
        """Create database tables"""
        try:
            logger.info("Creating database tables")
            
            async with self.engine.begin() as conn:
                # Create all tables
                await conn.run_sync(Base.metadata.create_all)
            
            logger.info("Database tables created successfully")
            
        except Exception as e:
            logger.error("Failed to create database tables", error=str(e))
            raise
    
    async def create_default_data(self):
        """Create default system data"""
        try:
            logger.info("Creating default system data")
            
            async with self.session_factory() as session:
                # Create default admin user
                await self.create_default_admin(session)
                
                # Create default system configurations
                await self.create_default_configurations(session)
                
                # Create sample database connections
                await self.create_sample_connections(session)
                
                await session.commit()
            
            logger.info("Default system data created successfully")
            
        except Exception as e:
            logger.error("Failed to create default data", error=str(e))
            raise
    
    async def create_default_admin(self, session: AsyncSession):
        """Create default admin user"""
        try:
            # Check if admin user already exists
            from sqlalchemy import select
            result = await session.execute(
                select(User).where(User.email == "admin@zdimp.local")
            )
            existing_user = result.scalar_one_or_none()
            
            if existing_user:
                logger.info("Default admin user already exists")
                return
            
            # Generate secure password
            password = os.getenv('ADMIN_PASSWORD', 'ZDIMPAdmin2024!')
            salt = secrets.token_hex(32)
            password_hash = hashlib.pbkdf2_hmac(
                'sha256', 
                password.encode('utf-8'), 
                salt.encode('utf-8'), 
                100000
            ).hex()
            
            # Create admin user
            admin_user = User(
                email="admin@zdimp.local",
                username="admin",
                full_name="ZDIMP Administrator",
                password_hash=password_hash,
                salt=salt,
                is_active=True,
                email_verified=True,
                roles=["admin", "operator", "viewer"],
                permissions=[
                    "migration:create", "migration:read", "migration:update", "migration:delete",
                    "user:create", "user:read", "user:update", "user:delete",
                    "system:configure", "system:monitor", "system:audit"
                ],
                created_at=datetime.now(timezone.utc),
                password_changed_at=datetime.now(timezone.utc)
            )
            
            session.add(admin_user)
            logger.info("Default admin user created", email="admin@zdimp.local")
            
        except Exception as e:
            logger.error("Failed to create default admin user", error=str(e))
            raise
    
    async def create_default_configurations(self, session: AsyncSession):
        """Create default system configurations"""
        try:
            default_configs = [
                # AI/ML Settings
                {
                    "config_key": "ai.model_confidence_threshold",
                    "config_value": "0.8",
                    "config_type": "float",
                    "category": "ai_settings",
                    "description": "Minimum confidence threshold for AI recommendations"
                },
                {
                    "config_key": "ai.enable_online_learning",
                    "config_value": "true",
                    "config_type": "boolean",
                    "category": "ai_settings",
                    "description": "Enable online learning for AI models"
                },
                {
                    "config_key": "ai.prediction_cache_ttl_minutes",
                    "config_value": "60",
                    "config_type": "integer",
                    "category": "ai_settings",
                    "description": "TTL for AI prediction cache in minutes"
                },
                
                # Performance Settings
                {
                    "config_key": "performance.max_concurrent_migrations",
                    "config_value": "10",
                    "config_type": "integer",
                    "category": "performance",
                    "description": "Maximum number of concurrent migrations"
                },
                {
                    "config_key": "performance.default_timeout_seconds",
                    "config_value": "3600",
                    "config_type": "integer",
                    "category": "performance",
                    "description": "Default operation timeout in seconds"
                },
                {
                    "config_key": "performance.slow_query_threshold_ms",
                    "config_value": "1000",
                    "config_type": "integer",
                    "category": "performance",
                    "description": "Slow query threshold in milliseconds"
                },
                
                # Security Settings
                {
                    "config_key": "security.session_timeout_minutes",
                    "config_value": "120",
                    "config_type": "integer",
                    "category": "security",
                    "description": "User session timeout in minutes"
                },
                {
                    "config_key": "security.max_login_attempts",
                    "config_value": "5",
                    "config_type": "integer",
                    "category": "security",
                    "description": "Maximum failed login attempts before lockout"
                },
                {
                    "config_key": "security.lockout_duration_minutes",
                    "config_value": "15",
                    "config_type": "integer",
                    "category": "security",
                    "description": "Account lockout duration in minutes"
                },
                
                # Monitoring Settings
                {
                    "config_key": "monitoring.health_check_interval_seconds",
                    "config_value": "30",
                    "config_type": "integer",
                    "category": "monitoring",
                    "description": "Health check interval in seconds"
                },
                {
                    "config_key": "monitoring.metrics_retention_days",
                    "config_value": "90",
                    "config_type": "integer",
                    "category": "monitoring",
                    "description": "Metrics retention period in days"
                },
                {
                    "config_key": "monitoring.enable_alerting",
                    "config_value": "true",
                    "config_type": "boolean",
                    "category": "monitoring",
                    "description": "Enable system alerting"
                },
                
                # System Settings
                {
                    "config_key": "system.default_migration_strategy",
                    "config_value": "ai_recommended",
                    "config_type": "string",
                    "category": "system",
                    "description": "Default migration strategy when not specified"
                },
                {
                    "config_key": "system.enable_audit_logging",
                    "config_value": "true",
                    "config_type": "boolean",
                    "category": "system",
                    "description": "Enable comprehensive audit logging"
                },
                {
                    "config_key": "system.data_retention_days",
                    "config_value": "365",
                    "config_type": "integer",
                    "category": "system",
                    "description": "Data retention period in days"
                }
            ]
            
            # Check existing configurations to avoid duplicates
            from sqlalchemy import select
            
            for config in default_configs:
                result = await session.execute(
                    select(SystemConfiguration).where(
                        SystemConfiguration.config_key == config["config_key"]
                    )
                )
                existing_config = result.scalar_one_or_none()
                
                if not existing_config:
                    system_config = SystemConfiguration(
                        created_by="system",
                        **config
                    )
                    session.add(system_config)
            
            logger.info("Default system configurations created")
            
        except Exception as e:
            logger.error("Failed to create default configurations", error=str(e))
            raise
    
    async def create_sample_connections(self, session: AsyncSession):
        """Create sample database connections for demonstration"""
        try:
            sample_connections = [
                {
                    "name": "demo-mysql-source",
                    "host": "demo-mysql.example.com",
                    "port": 3306,
                    "database": "production_db",
                    "username": "app_user",
                    "engine": "mysql",
                    "region": "us-east-1",
                    "account_id": "123456789012",
                    "db_identifier": "prod-mysql-01",
                    "database_size_gb": 150.5,
                    "table_count": 25,
                    "avg_cpu_utilization": 65.0,
                    "avg_memory_utilization": 70.0
                },
                {
                    "name": "demo-postgres-target",
                    "host": "demo-aurora.cluster-abc123.us-west-2.rds.amazonaws.com",
                    "port": 5432,
                    "database": "production_db",
                    "username": "postgres",
                    "engine": "postgresql",
                    "region": "us-west-2",
                    "account_id": "210987654321",
                    "db_identifier": "aurora-postgres-cluster",
                    "database_size_gb": 0.0,
                    "table_count": 0,
                    "avg_cpu_utilization": 0.0,
                    "avg_memory_utilization": 0.0
                }
            ]
            
            # Check existing connections to avoid duplicates
            from sqlalchemy import select
            
            for conn_data in sample_connections:
                result = await session.execute(
                    select(DatabaseConnection).where(
                        DatabaseConnection.name == conn_data["name"]
                    )
                )
                existing_conn = result.scalar_one_or_none()
                
                if not existing_conn:
                    db_connection = DatabaseConnection(
                        created_by="system",
                        **conn_data
                    )
                    session.add(db_connection)
            
            logger.info("Sample database connections created")
            
        except Exception as e:
            logger.error("Failed to create sample connections", error=str(e))
            raise
    
    async def drop_tables(self):
        """Drop all database tables (for testing/reset)"""
        try:
            logger.warning("Dropping all database tables")
            
            async with self.engine.begin() as conn:
                await conn.run_sync(Base.metadata.drop_all)
            
            logger.warning("All database tables dropped")
            
        except Exception as e:
            logger.error("Failed to drop database tables", error=str(e))
            raise
    
    async def close(self):
        """Close database connections"""
        if self.engine:
            await self.engine.dispose()


async def initialize_production_database(database_url: Optional[str] = None, reset: bool = False):
    """Initialize production database"""
    initializer = DatabaseInitializer(database_url)
    
    try:
        if reset:
            await initializer.initialize()
            await initializer.drop_tables()
        
        await initializer.initialize()
        
    finally:
        await initializer.close()


async def main():
    """CLI entry point for database initialization"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Initialize ZDIMP production database")
    parser.add_argument("--reset", action="store_true", help="Reset database (drop and recreate)")
    parser.add_argument("--database-url", help="Database connection URL")
    
    args = parser.parse_args()
    
    # Configure logging
    import structlog
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.dev.ConsoleRenderer()
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    
    try:
        await initialize_production_database(
            database_url=args.database_url,
            reset=args.reset
        )
        
        print("✅ Database initialization completed successfully!")
        
        if not args.database_url:
            print("\n🔑 Default Admin Credentials:")
            print("   Email: admin@zdimp.local")
            print("   Password: ZDIMPAdmin2024!")
            print("\n⚠️  Please change the admin password after first login!")
        
    except Exception as e:
        print(f"❌ Database initialization failed: {e}")
        exit(1)


if __name__ == "__main__":
    asyncio.run(main())
