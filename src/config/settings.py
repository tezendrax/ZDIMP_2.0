"""
ZDIMP Modern Configuration Management
Pydantic-based settings with comprehensive validation and environment support
"""

import os
from pathlib import Path
from typing import List, Optional, Dict, Any, Union
from functools import lru_cache

from pydantic import Field, field_validator, model_validator, SecretStr, HttpUrl
from pydantic_settings import BaseSettings
from typing import Annotated


class DatabaseSettings(BaseSettings):
    """Database configuration with enhanced validation"""
    
    # Connection settings
    host: str = Field(..., env='DATABASE_HOST', description="Database host")
    port: int = Field(3306, env='DATABASE_PORT', description="Database port", gt=0)
    username: str = Field(..., env='DATABASE_USERNAME', description="Database username")
    password: SecretStr = Field(..., env='DATABASE_PASSWORD', description="Database password")
    database: str = Field(..., env='DATABASE_NAME', description="Database name")
    engine: str = Field('mysql', env='DATABASE_ENGINE', description="Database engine")
    
    # Connection pool settings
    pool_size: int = Field(20, env='DATABASE_POOL_SIZE', description="Connection pool size", gt=0)
    max_overflow: int = Field(30, env='DATABASE_MAX_OVERFLOW', description="Max overflow connections", gt=0)
    pool_timeout: int = Field(30, env='DATABASE_POOL_TIMEOUT', description="Pool timeout seconds", gt=0)
    pool_recycle: int = Field(3600, env='DATABASE_POOL_RECYCLE', description="Pool recycle seconds", gt=0)
    
    # SSL settings
    ssl_mode: str = Field('REQUIRED', env='DATABASE_SSL_MODE', description="SSL mode")
    ssl_ca: Optional[str] = Field(None, env='DATABASE_SSL_CA', description="SSL CA certificate path")
    
    @field_validator('engine')
    def validate_engine(cls, v):
        if v not in ['mysql', 'postgresql']:
            raise ValueError('Database engine must be mysql or postgresql')
        return v
    
    @field_validator('ssl_mode')
    def validate_ssl_mode(cls, v):
        valid_modes = ['DISABLED', 'PREFERRED', 'REQUIRED', 'VERIFY_CA', 'VERIFY_IDENTITY']
        if v not in valid_modes:
            raise ValueError(f'SSL mode must be one of: {valid_modes}')
        return v
    
    @property
    def connection_url(self) -> str:
        """Generate async database connection URL"""
        driver = 'mysql+aiomysql' if self.engine == 'mysql' else 'postgresql+asyncpg'
        return f"{driver}://{self.username}:{self.password.get_secret_value()}@{self.host}:{self.port}/{self.database}"
    
    class Config:
        env_prefix = 'DATABASE_'
        case_sensitive = False


class AWSSettings(BaseSettings):
    """AWS configuration with enhanced validation"""
    
    # Primary region settings
    region: str = Field('us-east-1', env='AWS_DEFAULT_REGION', description="Primary AWS region")
    secondary_region: str = Field('us-west-2', env='AWS_SECONDARY_REGION', description="Secondary AWS region")
    
    # Account settings
    source_account_id: Optional[str] = Field(None, env='SOURCE_ACCOUNT_ID', description="Source AWS account ID")
    target_account_id: Optional[str] = Field(None, env='TARGET_ACCOUNT_ID', description="Target AWS account ID")
    
    # IAM roles
    migration_role_arn: Optional[str] = Field(None, env='MIGRATION_ROLE_ARN', description="Migration execution role")
    monitoring_role_arn: Optional[str] = Field(None, env='MONITORING_ROLE_ARN', description="Monitoring role")
    
    # KMS settings
    kms_key_id: Optional[str] = Field(None, env='KMS_KEY_ID', description="KMS key for encryption")
    enable_kms_key_rotation: bool = Field(True, env='ENABLE_KMS_KEY_ROTATION', description="Enable KMS key rotation")
    
    # S3 settings
    s3_bucket_prefix: str = Field('zdimp', env='S3_BUCKET_PREFIX', description="S3 bucket prefix")
    enable_s3_encryption: bool = Field(True, env='ENABLE_S3_ENCRYPTION', description="Enable S3 encryption")
    
    @field_validator('region', 'secondary_region')
    def validate_aws_region(cls, v):
        # Basic AWS region format validation
        import re
        if not re.match(r'^[a-z]{2}-[a-z]+-\d$', v):
            raise ValueError('Invalid AWS region format')
        return v
    
    @field_validator('source_account_id', 'target_account_id')
    def validate_account_id(cls, v):
        if v is not None:
            if not v.isdigit() or len(v) != 12:
                raise ValueError('AWS account ID must be 12 digits')
        return v
    
    class Config:
        env_prefix = 'AWS_'
        case_sensitive = False


class RedisSettings(BaseSettings):
    """Redis configuration for caching and state management"""
    
    host: str = Field('localhost', env='REDIS_HOST', description="Redis host")
    port: int = Field(6379, env='REDIS_PORT', description="Redis port")
    database: int = Field(0, env='REDIS_DATABASE', description="Redis database number")
    password: Optional[SecretStr] = Field(None, env='REDIS_PASSWORD', description="Redis password")
    
    # Connection settings
    socket_timeout: int = Field(5, env='REDIS_SOCKET_TIMEOUT', description="Socket timeout")
    socket_connect_timeout: int = Field(5, env='REDIS_CONNECT_TIMEOUT', description="Connect timeout")
    health_check_interval: int = Field(30, env='REDIS_HEALTH_CHECK_INTERVAL', description="Health check interval")
    
    # Pool settings
    max_connections: int = Field(100, env='REDIS_MAX_CONNECTIONS', description="Max connections")
    retry_on_timeout: bool = Field(True, env='REDIS_RETRY_ON_TIMEOUT', description="Retry on timeout")
    
    # SSL settings
    ssl: bool = Field(False, env='REDIS_SSL', description="Enable SSL")
    ssl_cert_reqs: str = Field('required', env='REDIS_SSL_CERT_REQS', description="SSL certificate requirements")
    
    @property
    def connection_url(self) -> str:
        """Generate Redis connection URL"""
        scheme = 'rediss' if self.ssl else 'redis'
        auth = f":{self.password.get_secret_value()}@" if self.password else ""
        return f"{scheme}://{auth}{self.host}:{self.port}/{self.database}"
    
    class Config:
        env_prefix = 'REDIS_'
        case_sensitive = False


class SecuritySettings(BaseSettings):
    """Security configuration with best practices"""
    
    # JWT settings
    secret_key: SecretStr = Field(..., env='SECRET_KEY', description="Application secret key")
    algorithm: str = Field('HS256', env='JWT_ALGORITHM', description="JWT algorithm")
    access_token_expire_minutes: int = Field(30, env='ACCESS_TOKEN_EXPIRE_MINUTES', description="Access token expiry")
    refresh_token_expire_days: int = Field(7, env='REFRESH_TOKEN_EXPIRE_DAYS', description="Refresh token expiry")
    
    # Password settings
    password_min_length: int = Field(12, env='PASSWORD_MIN_LENGTH', description="Minimum password length")
    password_require_uppercase: bool = Field(True, env='PASSWORD_REQUIRE_UPPERCASE', description="Require uppercase")
    password_require_numbers: bool = Field(True, env='PASSWORD_REQUIRE_NUMBERS', description="Require numbers")
    password_require_special: bool = Field(True, env='PASSWORD_REQUIRE_SPECIAL', description="Require special chars")
    
    # Session settings
    session_timeout_minutes: int = Field(120, env='SESSION_TIMEOUT_MINUTES', description="Session timeout")
    max_login_attempts: int = Field(5, env='MAX_LOGIN_ATTEMPTS', description="Max login attempts")
    lockout_duration_minutes: int = Field(15, env='LOCKOUT_DURATION_MINUTES', description="Lockout duration")
    
    # CORS settings
    cors_origins: List[str] = Field(['*'], env='CORS_ORIGINS', description="CORS allowed origins")
    cors_methods: List[str] = Field(['GET', 'POST', 'PUT', 'DELETE'], env='CORS_METHODS', description="CORS allowed methods")
    
    # Rate limiting
    rate_limit_requests: int = Field(100, env='RATE_LIMIT_REQUESTS', description="Rate limit requests per window")
    rate_limit_window_seconds: int = Field(60, env='RATE_LIMIT_WINDOW', description="Rate limit window")
    
    # Encryption
    encryption_key: Optional[SecretStr] = Field(None, env='ENCRYPTION_KEY', description="Data encryption key")
    
    @field_validator('secret_key')
    def validate_secret_key(cls, v):
        secret = v.get_secret_value()
        if len(secret) < 32:
            raise ValueError('Secret key must be at least 32 characters long')
        return v
    
    @field_validator('cors_origins')
    def validate_cors_origins(cls, v):
        # Convert comma-separated string to list if needed
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(',')]
        return v
    
    class Config:
        env_prefix = 'SECURITY_'
        case_sensitive = False


class MonitoringSettings(BaseSettings):
    """Monitoring and observability configuration"""
    
    # Logging
    log_level: str = Field('INFO', env='LOG_LEVEL', description="Logging level")
    log_format: str = Field('json', env='LOG_FORMAT', description="Log format (json|text)")
    log_file: Optional[str] = Field(None, env='LOG_FILE', description="Log file path")
    
    # Metrics
    enable_metrics: bool = Field(True, env='ENABLE_METRICS', description="Enable metrics collection")
    metrics_port: int = Field(8000, env='METRICS_PORT', description="Metrics server port")
    metrics_path: str = Field('/metrics', env='METRICS_PATH', description="Metrics endpoint path")
    
    # Tracing
    enable_tracing: bool = Field(True, env='ENABLE_TRACING', description="Enable distributed tracing")
    jaeger_endpoint: Optional[HttpUrl] = Field(None, env='JAEGER_ENDPOINT', description="Jaeger endpoint")
    trace_sample_rate: float = Field(0.1, env='TRACE_SAMPLE_RATE', ge=0, le=1, description="Trace sampling rate")
    
    # Health checks
    health_check_interval: int = Field(30, env='HEALTH_CHECK_INTERVAL', description="Health check interval")
    health_check_timeout: int = Field(10, env='HEALTH_CHECK_TIMEOUT', description="Health check timeout")
    
    # Alerting
    enable_alerting: bool = Field(True, env='ENABLE_ALERTING', description="Enable alerting")
    alert_webhook_url: Optional[HttpUrl] = Field(None, env='ALERT_WEBHOOK_URL', description="Alert webhook URL")
    slack_webhook_url: Optional[HttpUrl] = Field(None, env='SLACK_WEBHOOK_URL', description="Slack webhook URL")
    
    # Performance monitoring
    enable_profiling: bool = Field(False, env='ENABLE_PROFILING', description="Enable performance profiling")
    slow_query_threshold_ms: int = Field(1000, env='SLOW_QUERY_THRESHOLD_MS', description="Slow query threshold")
    
    @field_validator('log_level')
    def validate_log_level(cls, v):
        valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if v.upper() not in valid_levels:
            raise ValueError(f'Log level must be one of: {valid_levels}')
        return v.upper()
    
    @field_validator('log_format')
    def validate_log_format(cls, v):
        if v not in ['json', 'text']:
            raise ValueError('Log format must be json or text')
        return v
    
    class Config:
        env_prefix = 'MONITORING_'
        case_sensitive = False


class ApplicationSettings(BaseSettings):
    """Main application configuration"""
    
    # Application info
    app_name: str = Field('ZDIMP', env='APP_NAME', description="Application name")
    app_version: str = Field('2.0.0', env='APP_VERSION', description="Application version")
    environment: str = Field('development', env='ENVIRONMENT', description="Environment name")
    debug: bool = Field(False, env='DEBUG', description="Debug mode")
    
    # Server settings
    host: str = Field('0.0.0.0', env='HOST', description="Server host")
    port: int = Field(8000, env='PORT', description="Server port")
    workers: int = Field(1, env='WORKERS', description="Number of workers")
    
    # API settings
    api_prefix: str = Field('/api/v1', env='API_PREFIX', description="API prefix")
    docs_url: Optional[str] = Field('/docs', env='DOCS_URL', description="OpenAPI docs URL")
    redoc_url: Optional[str] = Field('/redoc', env='REDOC_URL', description="ReDoc URL")
    
    # File paths
    data_dir: Path = Field(Path('data'), env='DATA_DIR', description="Data directory")
    models_dir: Path = Field(Path('models'), env='MODELS_DIR', description="ML models directory")
    logs_dir: Path = Field(Path('logs'), env='LOGS_DIR', description="Logs directory")
    temp_dir: Path = Field(Path('temp'), env='TEMP_DIR', description="Temporary files directory")
    
    # Feature flags
    enable_ai_optimization: bool = Field(True, env='ENABLE_AI_OPTIMIZATION', description="Enable AI optimization")
    enable_real_time_monitoring: bool = Field(True, env='ENABLE_REAL_TIME_MONITORING', description="Enable real-time monitoring")
    enable_predictive_analytics: bool = Field(True, env='ENABLE_PREDICTIVE_ANALYTICS', description="Enable predictive analytics")
    enable_auto_scaling: bool = Field(True, env='ENABLE_AUTO_SCALING', description="Enable auto-scaling")
    
    # Performance settings
    max_concurrent_migrations: int = Field(10, env='MAX_CONCURRENT_MIGRATIONS', description="Max concurrent migrations")
    default_timeout_seconds: int = Field(3600, env='DEFAULT_TIMEOUT_SECONDS', description="Default operation timeout")
    
    @field_validator('environment')
    def validate_environment(cls, v):
        valid_envs = ['development', 'staging', 'production']
        if v not in valid_envs:
            raise ValueError(f'Environment must be one of: {valid_envs}')
        return v
    
    @field_validator('data_dir', 'models_dir', 'logs_dir', 'temp_dir')
    def create_directories(cls, v):
        """Ensure directories exist"""
        if isinstance(v, str):
            v = Path(v)
        v.mkdir(parents=True, exist_ok=True)
        return v
    
    @model_validator(mode='before')
    def validate_production_settings(cls, values):
        """Ensure production-safe settings"""
        env = values.get('environment')
        debug = values.get('debug')
        
        if env == 'production':
            if debug:
                raise ValueError('Debug mode must be disabled in production')
            
            # Ensure docs are disabled in production for security
            if values.get('docs_url') or values.get('redoc_url'):
                values['docs_url'] = None
                values['redoc_url'] = None
        
        return values
    
    class Config:
        env_file = '.env'
        env_file_encoding = 'utf-8'
        case_sensitive = False


class MLSettings(BaseSettings):
    """Machine Learning configuration"""
    
    # Model settings
    model_cache_size: int = Field(10, env='ML_MODEL_CACHE_SIZE', description="ML model cache size")
    model_update_interval_hours: int = Field(24, env='ML_MODEL_UPDATE_INTERVAL', description="Model update interval")
    
    # Training settings
    enable_online_learning: bool = Field(True, env='ML_ENABLE_ONLINE_LEARNING', description="Enable online learning")
    training_batch_size: int = Field(1000, env='ML_TRAINING_BATCH_SIZE', description="Training batch size")
    max_training_samples: int = Field(100000, env='ML_MAX_TRAINING_SAMPLES', description="Max training samples")
    
    # Prediction settings
    prediction_confidence_threshold: float = Field(0.7, env='ML_PREDICTION_CONFIDENCE_THRESHOLD', ge=0, le=1)
    enable_prediction_caching: bool = Field(True, env='ML_ENABLE_PREDICTION_CACHING', description="Enable prediction caching")
    prediction_cache_ttl_minutes: int = Field(60, env='ML_PREDICTION_CACHE_TTL', description="Prediction cache TTL")
    
    # Feature engineering
    feature_window_size: int = Field(100, env='ML_FEATURE_WINDOW_SIZE', description="Feature window size")
    feature_update_interval_minutes: int = Field(5, env='ML_FEATURE_UPDATE_INTERVAL', description="Feature update interval")
    
    class Config:
        env_prefix = 'ML_'
        case_sensitive = False


class Settings(BaseSettings):
    """Combined application settings"""
    
    # Sub-configurations
    app: ApplicationSettings = ApplicationSettings()
    database: DatabaseSettings = DatabaseSettings()
    aws: AWSSettings = AWSSettings()
    redis: RedisSettings = RedisSettings()
    security: SecuritySettings = SecuritySettings()
    monitoring: MonitoringSettings = MonitoringSettings()
    ml: MLSettings = MLSettings()
    
    # Global overrides
    testing: bool = Field(False, env='TESTING', description="Testing mode")
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        # Initialize sub-configurations
        self.app = ApplicationSettings()
        self.database = DatabaseSettings()
        self.aws = AWSSettings()
        self.redis = RedisSettings()
        self.security = SecuritySettings()
        self.monitoring = MonitoringSettings()
        self.ml = MLSettings()
    
    @field_validator('testing')
    def override_for_testing(cls, v, values):
        """Override settings for testing"""
        if v:
            # Override dangerous settings for testing
            if hasattr(values.get('app'), 'debug'):
                values['app'].debug = True
            if hasattr(values.get('monitoring'), 'log_level'):
                values['monitoring'].log_level = 'DEBUG'
        return v
    
    def get_database_url(self, async_driver: bool = True) -> str:
        """Get database connection URL"""
        return self.database.connection_url
    
    def get_redis_url(self) -> str:
        """Get Redis connection URL"""
        return self.redis.connection_url
    
    def is_production(self) -> bool:
        """Check if running in production"""
        return self.app.environment == 'production'
    
    def is_development(self) -> bool:
        """Check if running in development"""
        return self.app.environment == 'development'
    
    class Config:
        env_file = '.env'
        env_file_encoding = 'utf-8'
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()


# Export commonly used settings
settings = get_settings()
