"""
ZDIMP Modern Base Models
Pydantic-based data models with enhanced validation and type safety
"""

from datetime import datetime, timedelta
from enum import Enum
from typing import Optional, List, Dict, Any, Union
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, validator, root_validator
from pydantic.types import PositiveInt, PositiveFloat, constr


class MigrationStrategy(str, Enum):
    """Available migration strategies"""
    DMS_HYBRID = "dms_hybrid"
    BINARY_LOG_REPLICATION = "binary_log_replication"
    DUAL_WRITE_PATTERN = "dual_write_pattern"
    CHUNKED_MIGRATION = "chunked_migration"


class MigrationStatus(str, Enum):
    """Migration status enumeration"""
    INITIALIZING = "initializing"
    PREPARING = "preparing"
    IN_PROGRESS = "in_progress"
    CUTOVER = "cutover"
    VALIDATING = "validating"
    COMPLETED = "completed"
    FAILED = "failed"
    ROLLING_BACK = "rolling_back"
    ROLLED_BACK = "rolled_back"


class FailureRisk(str, Enum):
    """Failure risk levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class SecurityLevel(str, Enum):
    """Security levels for different operations"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ThreatLevel(str, Enum):
    """Threat assessment levels"""
    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class BaseZDIMPModel(BaseModel):
    """Base model with common configurations"""
    
    class Config:
        use_enum_values = True
        validate_assignment = True
        arbitrary_types_allowed = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            UUID: lambda v: str(v),
        }


class DatabaseConfig(BaseZDIMPModel):
    """Database configuration with enhanced validation"""
    
    host: constr(min_length=3, max_length=255) = Field(..., description="Database host")
    port: PositiveInt = Field(default=3306, ge=1, le=65535, description="Database port")
    username: constr(min_length=1, max_length=63) = Field(..., description="Database username")
    password: constr(min_length=8) = Field(..., description="Database password")
    database: constr(min_length=1, max_length=64) = Field(..., description="Database name")
    engine: str = Field(default="mysql", regex="^(mysql|postgresql)$", description="Database engine")
    
    # AWS-specific fields
    account_id: Optional[constr(regex=r"^\d{12}$")] = Field(None, description="AWS Account ID")
    region: Optional[constr(regex=r"^[a-z]{2}-[a-z]+-\d$")] = Field(None, description="AWS Region")
    db_identifier: Optional[constr(min_length=1, max_length=63)] = Field(None, description="RDS Instance ID")
    
    # Security fields
    ssl_mode: str = Field(default="REQUIRED", description="SSL connection mode")
    kms_key_id: Optional[str] = Field(None, description="KMS key for encryption")
    
    @validator('password')
    def validate_password_strength(cls, v):
        """Validate password meets security requirements"""
        if len(v) < 12:
            raise ValueError('Password must be at least 12 characters long')
        
        checks = [
            any(c.isupper() for c in v),  # uppercase
            any(c.islower() for c in v),  # lowercase  
            any(c.isdigit() for c in v),  # digit
            any(c in "!@#$%^&*()_+-=" for c in v),  # special char
        ]
        
        if sum(checks) < 3:
            raise ValueError('Password must contain at least 3 of: uppercase, lowercase, digits, special characters')
        
        return v


class DatabaseMetrics(BaseZDIMPModel):
    """Enhanced database performance metrics"""
    
    # Core metrics
    database_size_gb: PositiveFloat = Field(..., description="Database size in GB")
    table_count: PositiveInt = Field(..., description="Number of tables")
    largest_table_size_gb: PositiveFloat = Field(..., description="Largest table size in GB")
    
    # Performance metrics
    avg_query_time_ms: PositiveFloat = Field(..., description="Average query time in milliseconds")
    peak_connections: PositiveInt = Field(..., description="Peak connection count")
    avg_cpu_utilization: float = Field(..., ge=0, le=100, description="Average CPU utilization %")
    avg_memory_utilization: float = Field(..., ge=0, le=100, description="Average memory utilization %")
    
    # I/O metrics
    iops_read: PositiveFloat = Field(..., description="Read IOPS")
    iops_write: PositiveFloat = Field(..., description="Write IOPS")
    network_throughput_mbps: PositiveFloat = Field(..., description="Network throughput in Mbps")
    
    # Replication metrics
    replication_lag_seconds: float = Field(default=0.0, ge=0, description="Replication lag in seconds")
    transaction_rate_per_second: PositiveFloat = Field(..., description="Transaction rate per second")
    
    # Schema metrics
    index_count: PositiveInt = Field(default=0, description="Number of indexes")
    foreign_key_count: PositiveInt = Field(default=0, description="Number of foreign keys")
    
    # Advanced metrics
    buffer_cache_hit_ratio: float = Field(default=95.0, ge=0, le=100, description="Buffer cache hit ratio %")
    lock_wait_time_ms: float = Field(default=0.0, ge=0, description="Average lock wait time in ms")
    deadlock_rate: float = Field(default=0.0, ge=0, description="Deadlock rate per hour")
    
    @validator('largest_table_size_gb')
    def validate_largest_table_size(cls, v, values):
        """Ensure largest table size is not greater than total database size"""
        if 'database_size_gb' in values and v > values['database_size_gb']:
            raise ValueError('Largest table size cannot exceed total database size')
        return v


class MigrationContext(BaseZDIMPModel):
    """Enhanced migration context with comprehensive validation"""
    
    # Regional configuration
    source_region: constr(regex=r"^[a-z]{2}-[a-z]+-\d$") = Field(..., description="Source AWS region")
    target_region: constr(regex=r"^[a-z]{2}-[a-z]+-\d$") = Field(..., description="Target AWS region")
    
    # Migration requirements
    cross_account: bool = Field(default=False, description="Cross-account migration flag")
    downtime_tolerance_minutes: PositiveFloat = Field(..., le=1440, description="Maximum acceptable downtime")
    business_criticality: str = Field(..., regex="^(low|medium|high|critical)$", description="Business criticality level")
    
    # Compliance and security
    compliance_requirements: List[str] = Field(default=[], description="Compliance frameworks (GDPR, HIPAA, SOX)")
    data_sensitivity: str = Field(default="confidential", regex="^(public|internal|confidential|restricted)$")
    
    # Network and performance
    network_bandwidth_mbps: PositiveFloat = Field(..., description="Available network bandwidth")
    maintenance_window_hours: PositiveInt = Field(default=4, ge=1, le=24, description="Maintenance window duration")
    
    # Migration preferences
    rollback_requirement: bool = Field(default=True, description="Rollback capability required")
    parallel_processing: bool = Field(default=True, description="Enable parallel processing")
    
    # Advanced settings
    custom_parameters: Dict[str, Any] = Field(default={}, description="Custom migration parameters")
    notification_endpoints: List[str] = Field(default=[], description="Notification endpoints")
    
    @validator('compliance_requirements')
    def validate_compliance_requirements(cls, v):
        """Validate compliance requirements"""
        valid_frameworks = {'GDPR', 'HIPAA', 'SOX', 'PCI-DSS', 'ISO-27001', 'FedRAMP'}
        invalid = set(v) - valid_frameworks
        if invalid:
            raise ValueError(f'Invalid compliance frameworks: {invalid}')
        return v
    
    @root_validator
    def validate_cross_region_settings(cls, values):
        """Validate cross-region migration settings"""
        source_region = values.get('source_region')
        target_region = values.get('target_region')
        
        if source_region and target_region and source_region == target_region:
            # Same region migration - adjust expectations
            if values.get('network_bandwidth_mbps', 0) < 100:
                values['network_bandwidth_mbps'] = 1000  # High bandwidth for same region
        
        return values


class StrategyRecommendation(BaseZDIMPModel):
    """AI strategy recommendation with enhanced metrics"""
    
    strategy: MigrationStrategy = Field(..., description="Recommended migration strategy")
    confidence: float = Field(..., ge=0, le=1, description="AI confidence score")
    estimated_downtime_minutes: PositiveFloat = Field(..., description="Estimated downtime")
    risk_level: FailureRisk = Field(..., description="Overall risk assessment")
    
    # Detailed analysis
    reasoning: str = Field(..., min_length=10, description="Human-readable reasoning")
    alternative_strategies: List[tuple] = Field(default=[], description="Alternative strategies with scores")
    
    # Performance predictions
    estimated_duration_hours: PositiveFloat = Field(..., description="Estimated total duration")
    estimated_data_transfer_gb: PositiveFloat = Field(..., description="Estimated data transfer volume")
    estimated_cost_usd: PositiveFloat = Field(default=0.0, description="Estimated migration cost")
    
    # Risk factors
    risk_factors: List[str] = Field(default=[], description="Identified risk factors")
    mitigation_actions: List[str] = Field(default=[], description="Recommended mitigation actions")
    
    # Optimization recommendations
    optimization_suggestions: List[str] = Field(default=[], description="Performance optimization suggestions")
    monitoring_recommendations: List[str] = Field(default=[], description="Monitoring recommendations")


class MigrationProgress(BaseZDIMPModel):
    """Real-time migration progress tracking"""
    
    # Basic progress
    migration_id: UUID = Field(default_factory=uuid4, description="Migration identifier")
    status: MigrationStatus = Field(..., description="Current migration status")
    percentage: float = Field(..., ge=0, le=100, description="Completion percentage")
    
    # Current state
    current_table: Optional[str] = Field(None, description="Currently processing table")
    tables_completed: int = Field(default=0, ge=0, description="Number of completed tables")
    total_tables: int = Field(default=0, ge=0, description="Total number of tables")
    rows_migrated: int = Field(default=0, ge=0, description="Total rows migrated")
    total_rows: int = Field(default=0, ge=0, description="Total rows to migrate")
    
    # Timing
    start_time: datetime = Field(default_factory=datetime.utcnow, description="Migration start time")
    estimated_completion: Optional[datetime] = Field(None, description="Estimated completion time")
    current_phase: str = Field(..., description="Current migration phase")
    
    # Issues and warnings
    errors: List[str] = Field(default=[], description="Error messages")
    warnings: List[str] = Field(default=[], description="Warning messages")
    
    # Performance metrics
    performance_metrics: Dict[str, Any] = Field(default={}, description="Real-time performance data")
    throughput_rows_per_second: float = Field(default=0.0, ge=0, description="Current throughput")
    data_transfer_rate_mbps: float = Field(default=0.0, ge=0, description="Data transfer rate")
    
    @validator('tables_completed')
    def validate_tables_completed(cls, v, values):
        """Ensure completed tables doesn't exceed total"""
        total_tables = values.get('total_tables', 0)
        if v > total_tables:
            raise ValueError('Completed tables cannot exceed total tables')
        return v
    
    @validator('percentage')
    def validate_percentage_consistency(cls, v, values):
        """Ensure percentage is consistent with completed work"""
        tables_completed = values.get('tables_completed', 0)
        total_tables = values.get('total_tables', 1)
        
        if total_tables > 0:
            calculated_percentage = (tables_completed / total_tables) * 100
            # Allow some variance for sub-table progress
            if abs(v - calculated_percentage) > 10:
                raise ValueError('Percentage inconsistent with completed tables')
        
        return v


class MigrationResult(BaseZDIMPModel):
    """Comprehensive migration execution result"""
    
    # Basic result
    success: bool = Field(..., description="Migration success status")
    migration_id: UUID = Field(..., description="Migration identifier")
    strategy_used: MigrationStrategy = Field(..., description="Strategy that was used")
    
    # Timing metrics
    total_duration_seconds: PositiveFloat = Field(..., description="Total migration duration")
    downtime_seconds: PositiveFloat = Field(..., description="Actual downtime experienced")
    preparation_time_seconds: PositiveFloat = Field(default=0.0, description="Preparation phase duration")
    cutover_time_seconds: PositiveFloat = Field(default=0.0, description="Cutover phase duration")
    validation_time_seconds: PositiveFloat = Field(default=0.0, description="Validation phase duration")
    
    # Data metrics
    tables_migrated: int = Field(..., ge=0, description="Number of tables migrated")
    rows_migrated: int = Field(..., ge=0, description="Total rows migrated")
    data_size_gb: PositiveFloat = Field(..., description="Total data migrated in GB")
    
    # Quality metrics
    data_consistency_check: bool = Field(default=False, description="Data consistency verified")
    performance_baseline_met: bool = Field(default=False, description="Performance baseline achieved")
    
    # Performance metrics
    performance_metrics: Dict[str, Any] = Field(default={}, description="Detailed performance data")
    average_throughput_rows_per_second: float = Field(default=0.0, description="Average migration throughput")
    peak_throughput_rows_per_second: float = Field(default=0.0, description="Peak migration throughput")
    
    # Issues
    errors: List[str] = Field(default=[], description="Error messages encountered")
    warnings: List[str] = Field(default=[], description="Warning messages")
    
    # Rollback capability
    rollback_available: bool = Field(default=False, description="Rollback option available")
    rollback_time_estimate_seconds: Optional[PositiveFloat] = Field(None, description="Estimated rollback time")
    
    # Cost tracking
    estimated_cost_usd: PositiveFloat = Field(default=0.0, description="Estimated migration cost")
    actual_cost_usd: PositiveFloat = Field(default=0.0, description="Actual migration cost")
    
    @validator('downtime_seconds')
    def validate_downtime(cls, v, values):
        """Ensure downtime doesn't exceed total duration"""
        total_duration = values.get('total_duration_seconds', 0)
        if v > total_duration:
            raise ValueError('Downtime cannot exceed total duration')
        return v


class SecurityEvent(BaseZDIMPModel):
    """Security event for audit logging"""
    
    event_id: str = Field(..., description="Unique event identifier")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Event timestamp")
    event_type: str = Field(..., description="Type of security event")
    severity: str = Field(..., regex="^(info|warning|error|critical)$", description="Event severity")
    
    # Event details
    source: str = Field(..., description="Event source")
    target: str = Field(..., description="Event target")
    principal: str = Field(..., description="Principal (user/service) involved")
    action: str = Field(..., description="Action performed")
    resource: str = Field(..., description="Resource affected")
    result: str = Field(..., description="Event result")
    
    # Risk assessment
    risk_score: int = Field(..., ge=0, le=100, description="Risk score (0-100)")
    
    # Additional context
    details: Dict[str, Any] = Field(default={}, description="Additional event details")
    ip_address: Optional[str] = Field(None, description="Source IP address")
    user_agent: Optional[str] = Field(None, description="User agent string")
    
    # Correlation
    correlation_id: Optional[str] = Field(None, description="Correlation ID for related events")
    session_id: Optional[str] = Field(None, description="Session identifier")


class PerformanceRecommendation(BaseZDIMPModel):
    """AI-generated performance recommendation"""
    
    recommendation_id: str = Field(..., description="Unique recommendation identifier")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Recommendation timestamp")
    
    # Classification
    category: str = Field(..., description="Recommendation category")
    priority: str = Field(..., regex="^(low|medium|high|critical)$", description="Priority level")
    
    # Content
    title: str = Field(..., min_length=5, max_length=100, description="Recommendation title")
    description: str = Field(..., min_length=10, description="Detailed description")
    
    # Impact assessment
    impact_estimate: str = Field(..., description="Expected impact")
    implementation_effort: str = Field(..., description="Implementation effort required")
    
    # Actions
    actions: List[str] = Field(..., min_items=1, description="Recommended actions")
    metrics_affected: List[str] = Field(default=[], description="Metrics this affects")
    
    # AI confidence
    confidence: float = Field(..., ge=0, le=1, description="AI confidence in recommendation")
    
    # Implementation tracking
    status: str = Field(default="pending", regex="^(pending|implementing|completed|dismissed)$")
    implemented_at: Optional[datetime] = Field(None, description="Implementation timestamp")
    results: Optional[Dict[str, Any]] = Field(None, description="Implementation results")
