"""
ZDIMP Production Database Models
SQLAlchemy models for production data persistence
"""

from datetime import datetime, timezone
from typing import Optional, Dict, Any
from uuid import uuid4, UUID

from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, 
    Text, JSON, Enum, ForeignKey, Index, UniqueConstraint
)
from sqlalchemy.dialects.postgresql import UUID as PostgresUUID
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
import enum

Base = declarative_base()


class MigrationStatusEnum(enum.Enum):
    INITIALIZING = "initializing"
    PREPARING = "preparing"
    IN_PROGRESS = "in_progress"
    CUTOVER = "cutover"
    VALIDATING = "validating"
    COMPLETED = "completed"
    FAILED = "failed"
    ROLLING_BACK = "rolling_back"
    ROLLED_BACK = "rolled_back"


class MigrationStrategyEnum(enum.Enum):
    DMS_HYBRID = "dms_hybrid"
    BINARY_LOG_REPLICATION = "binary_log_replication"
    DUAL_WRITE_PATTERN = "dual_write_pattern"
    CHUNKED_MIGRATION = "chunked_migration"


class FailureRiskEnum(enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class BusinessCriticalityEnum(enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Migration(Base):
    """Main migration table"""
    __tablename__ = "migrations"
    
    # Primary Key
    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)
    
    # Basic Information
    name = Column(String(255), nullable=False)
    description = Column(Text)
    created_by = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    # Status and Strategy
    status = Column(Enum(MigrationStatusEnum), nullable=False, default=MigrationStatusEnum.INITIALIZING)
    strategy = Column(Enum(MigrationStrategyEnum), nullable=False)
    
    # Source Database
    source_host = Column(String(255), nullable=False)
    source_port = Column(Integer, nullable=False)
    source_database = Column(String(255), nullable=False)
    source_username = Column(String(255), nullable=False)
    source_engine = Column(String(50), nullable=False)
    source_region = Column(String(50))
    source_account_id = Column(String(12))
    
    # Target Database
    target_host = Column(String(255), nullable=False)
    target_port = Column(Integer, nullable=False)
    target_database = Column(String(255), nullable=False)
    target_username = Column(String(255), nullable=False)
    target_engine = Column(String(50), nullable=False)
    target_region = Column(String(50))
    target_account_id = Column(String(12))
    
    # Migration Context
    downtime_tolerance_minutes = Column(Integer, nullable=False)
    business_criticality = Column(Enum(BusinessCriticalityEnum), nullable=False)
    cross_account = Column(Boolean, default=False)
    network_bandwidth_mbps = Column(Float)
    compliance_requirements = Column(JSON)  # Array of compliance frameworks
    data_sensitivity = Column(String(50))
    
    # AI Recommendation
    ai_confidence = Column(Float)
    estimated_downtime_minutes = Column(Float)
    estimated_duration_hours = Column(Float)
    estimated_cost_usd = Column(Float)
    risk_level = Column(Enum(FailureRiskEnum))
    
    # Execution Details
    started_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))
    failed_at = Column(DateTime(timezone=True))
    
    # Results
    actual_downtime_minutes = Column(Float)
    actual_duration_hours = Column(Float)
    actual_cost_usd = Column(Float)
    
    # Relationships
    progress_entries = relationship("MigrationProgress", back_populates="migration", cascade="all, delete-orphan")
    events = relationship("MigrationEvent", back_populates="migration", cascade="all, delete-orphan")
    metrics = relationship("MigrationMetric", back_populates="migration", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index('idx_migration_status', 'status'),
        Index('idx_migration_created_by', 'created_by'),
        Index('idx_migration_created_at', 'created_at'),
        Index('idx_migration_strategy', 'strategy'),
    )


class MigrationProgress(Base):
    """Migration progress tracking"""
    __tablename__ = "migration_progress"
    
    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)
    migration_id = Column(PostgresUUID(as_uuid=True), ForeignKey('migrations.id'), nullable=False)
    
    # Progress Information
    percentage = Column(Float, nullable=False, default=0.0)
    current_phase = Column(String(255), nullable=False)
    current_table = Column(String(255))
    tables_completed = Column(Integer, default=0)
    total_tables = Column(Integer, default=0)
    rows_migrated = Column(Integer, default=0)
    total_rows = Column(Integer, default=0)
    
    # Performance Metrics
    throughput_rows_per_second = Column(Float, default=0.0)
    data_transfer_rate_mbps = Column(Float, default=0.0)
    
    # Status
    errors = Column(JSON)  # Array of error messages
    warnings = Column(JSON)  # Array of warning messages
    
    # Timing
    timestamp = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    estimated_completion = Column(DateTime(timezone=True))
    
    # Relationship
    migration = relationship("Migration", back_populates="progress_entries")
    
    # Indexes
    __table_args__ = (
        Index('idx_progress_migration_id', 'migration_id'),
        Index('idx_progress_timestamp', 'timestamp'),
    )


class MigrationEvent(Base):
    """Migration event log"""
    __tablename__ = "migration_events"
    
    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)
    migration_id = Column(PostgresUUID(as_uuid=True), ForeignKey('migrations.id'), nullable=False)
    
    # Event Information
    event_type = Column(String(100), nullable=False)  # start, progress, error, completion, etc.
    severity = Column(String(20), nullable=False)  # info, warning, error, critical
    message = Column(Text, nullable=False)
    details = Column(JSON)  # Additional event details
    
    # Context
    source_component = Column(String(100))  # Which component generated the event
    correlation_id = Column(String(100))  # For tracking related events
    
    # Timing
    timestamp = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    
    # Relationship
    migration = relationship("Migration", back_populates="events")
    
    # Indexes
    __table_args__ = (
        Index('idx_events_migration_id', 'migration_id'),
        Index('idx_events_timestamp', 'timestamp'),
        Index('idx_events_event_type', 'event_type'),
        Index('idx_events_severity', 'severity'),
    )


class MigrationMetric(Base):
    """Migration performance metrics"""
    __tablename__ = "migration_metrics"
    
    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)
    migration_id = Column(PostgresUUID(as_uuid=True), ForeignKey('migrations.id'), nullable=False)
    
    # Metric Information
    metric_name = Column(String(100), nullable=False)
    metric_value = Column(Float, nullable=False)
    metric_unit = Column(String(50))  # rows/sec, MB/sec, etc.
    
    # Context
    source_component = Column(String(100))
    phase = Column(String(100))  # initialization, data_copy, cutover, etc.
    
    # Timing
    timestamp = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    
    # Additional Data
    metadata = Column(JSON)
    
    # Relationship
    migration = relationship("Migration", back_populates="metrics")
    
    # Indexes
    __table_args__ = (
        Index('idx_metrics_migration_id', 'migration_id'),
        Index('idx_metrics_timestamp', 'timestamp'),
        Index('idx_metrics_name', 'metric_name'),
    )


class DatabaseConnection(Base):
    """Database connection configurations"""
    __tablename__ = "database_connections"
    
    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)
    
    # Connection Details
    name = Column(String(255), nullable=False, unique=True)
    host = Column(String(255), nullable=False)
    port = Column(Integer, nullable=False)
    database = Column(String(255), nullable=False)
    username = Column(String(255), nullable=False)
    engine = Column(String(50), nullable=False)
    
    # Cloud Context
    region = Column(String(50))
    account_id = Column(String(12))
    db_identifier = Column(String(255))
    
    # Security
    ssl_mode = Column(String(50), default='REQUIRED')
    kms_key_id = Column(String(255))
    
    # Metadata
    created_by = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    last_tested = Column(DateTime(timezone=True))
    is_active = Column(Boolean, default=True)
    
    # Performance Metrics Cache
    database_size_gb = Column(Float)
    table_count = Column(Integer)
    avg_cpu_utilization = Column(Float)
    avg_memory_utilization = Column(Float)
    metrics_updated_at = Column(DateTime(timezone=True))
    
    # Indexes
    __table_args__ = (
        Index('idx_db_conn_name', 'name'),
        Index('idx_db_conn_created_by', 'created_by'),
        Index('idx_db_conn_active', 'is_active'),
    )


class SystemConfiguration(Base):
    """System configuration settings"""
    __tablename__ = "system_configurations"
    
    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)
    
    # Configuration Key-Value
    config_key = Column(String(255), nullable=False, unique=True)
    config_value = Column(Text, nullable=False)
    config_type = Column(String(50), nullable=False)  # string, integer, float, boolean, json
    description = Column(Text)
    
    # Metadata
    category = Column(String(100))  # ai_settings, security, performance, etc.
    is_sensitive = Column(Boolean, default=False)  # For passwords, keys, etc.
    
    # Management
    created_by = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_by = Column(String(255))
    updated_at = Column(DateTime(timezone=True), onupdate=lambda: datetime.now(timezone.utc))
    
    # Validation
    validation_regex = Column(String(500))  # For input validation
    allowed_values = Column(JSON)  # For enum-like values
    
    # Indexes
    __table_args__ = (
        Index('idx_config_key', 'config_key'),
        Index('idx_config_category', 'category'),
    )


class AuditLog(Base):
    """Comprehensive audit logging"""
    __tablename__ = "audit_logs"
    
    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)
    
    # Audit Information
    action = Column(String(100), nullable=False)  # CREATE, UPDATE, DELETE, LOGIN, etc.
    resource_type = Column(String(100), nullable=False)  # migration, user, configuration
    resource_id = Column(String(255))  # ID of the affected resource
    
    # User Context
    user_id = Column(String(255), nullable=False)
    user_email = Column(String(255))
    session_id = Column(String(255))
    
    # Request Context
    ip_address = Column(String(45))  # IPv6 support
    user_agent = Column(Text)
    request_id = Column(String(255))
    
    # Change Details
    old_values = Column(JSON)  # Previous state
    new_values = Column(JSON)  # New state
    details = Column(JSON)  # Additional context
    
    # Status
    success = Column(Boolean, nullable=False)
    error_message = Column(Text)
    
    # Timing
    timestamp = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    
    # Indexes
    __table_args__ = (
        Index('idx_audit_timestamp', 'timestamp'),
        Index('idx_audit_user_id', 'user_id'),
        Index('idx_audit_action', 'action'),
        Index('idx_audit_resource', 'resource_type', 'resource_id'),
    )


class User(Base):
    """User management table"""
    __tablename__ = "users"
    
    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)
    
    # Basic Information
    email = Column(String(255), nullable=False, unique=True)
    username = Column(String(100), nullable=False, unique=True)
    full_name = Column(String(255), nullable=False)
    
    # Authentication
    password_hash = Column(String(255), nullable=False)
    salt = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    email_verified = Column(Boolean, default=False)
    
    # Authorization
    roles = Column(JSON)  # Array of role names
    permissions = Column(JSON)  # Array of permission names
    
    # Security
    failed_login_attempts = Column(Integer, default=0)
    locked_until = Column(DateTime(timezone=True))
    last_login = Column(DateTime(timezone=True))
    password_changed_at = Column(DateTime(timezone=True))
    
    # Preferences
    preferences = Column(JSON)  # User preferences and settings
    
    # Metadata
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    created_by = Column(String(255))
    
    # Indexes
    __table_args__ = (
        Index('idx_user_email', 'email'),
        Index('idx_user_username', 'username'),
        Index('idx_user_active', 'is_active'),
    )


class APIKey(Base):
    """API key management"""
    __tablename__ = "api_keys"
    
    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)
    
    # Key Information
    name = Column(String(255), nullable=False)
    key_hash = Column(String(255), nullable=False, unique=True)
    key_prefix = Column(String(20), nullable=False)  # First few chars for identification
    
    # Ownership
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey('users.id'), nullable=False)
    
    # Permissions
    permissions = Column(JSON)  # Array of allowed permissions
    ip_restrictions = Column(JSON)  # Array of allowed IP addresses/ranges
    
    # Usage
    last_used = Column(DateTime(timezone=True))
    usage_count = Column(Integer, default=0)
    
    # Lifecycle
    is_active = Column(Boolean, default=True)
    expires_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    revoked_at = Column(DateTime(timezone=True))
    revoked_by = Column(String(255))
    
    # Relationship
    user = relationship("User", backref="api_keys")
    
    # Indexes
    __table_args__ = (
        Index('idx_api_key_hash', 'key_hash'),
        Index('idx_api_key_prefix', 'key_prefix'),
        Index('idx_api_key_user', 'user_id'),
        Index('idx_api_key_active', 'is_active'),
    )
