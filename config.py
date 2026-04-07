"""
ZDIMP Configuration Management
Centralized configuration for Zero Downtime Intelligent Migration Platform
"""

import os
from dataclasses import dataclass
from typing import Dict, List, Optional
from dotenv import load_dotenv

load_dotenv()

@dataclass
class AWSConfig:
    """AWS Configuration"""
    source_region: str = os.getenv('SOURCE_REGION', 'us-east-1')
    target_region: str = os.getenv('TARGET_REGION', 'us-west-2')
    source_account_id: str = os.getenv('SOURCE_ACCOUNT_ID', '')
    target_account_id: str = os.getenv('TARGET_ACCOUNT_ID', '')
    
    # Cross-account role ARNs
    source_role_arn: str = os.getenv('SOURCE_ROLE_ARN', '')
    target_role_arn: str = os.getenv('TARGET_ROLE_ARN', '')
    
    # KMS Keys
    source_kms_key: str = os.getenv('SOURCE_KMS_KEY', '')
    target_kms_key: str = os.getenv('TARGET_KMS_KEY', '')

@dataclass
class DatabaseConfig:
    """Database Configuration"""
    source_db_identifier: str = os.getenv('SOURCE_DB_IDENTIFIER', '')
    target_db_identifier: str = os.getenv('TARGET_DB_IDENTIFIER', '')
    
    # Connection details
    source_host: str = os.getenv('SOURCE_DB_HOST', '')
    target_host: str = os.getenv('TARGET_DB_HOST', '')
    
    source_port: int = int(os.getenv('SOURCE_DB_PORT', '3306'))
    target_port: int = int(os.getenv('TARGET_DB_PORT', '3306'))
    
    source_username: str = os.getenv('SOURCE_DB_USERNAME', '')
    target_username: str = os.getenv('TARGET_DB_USERNAME', '')
    
    source_password: str = os.getenv('SOURCE_DB_PASSWORD', '')
    target_password: str = os.getenv('TARGET_DB_PASSWORD', '')
    
    database_engine: str = os.getenv('DB_ENGINE', 'mysql')  # mysql or postgresql

@dataclass
class MigrationConfig:
    """Migration Strategy Configuration"""
    # AI Model Configuration
    strategy_model_path: str = 'models/strategy_selector.pkl'
    failure_prediction_model_path: str = 'models/failure_predictor.pkl'
    
    # Migration Strategies
    available_strategies: List[str] = None
    chunk_size: int = int(os.getenv('CHUNK_SIZE', '10000'))
    parallel_workers: int = int(os.getenv('PARALLEL_WORKERS', '4'))
    
    # Monitoring
    monitoring_interval: int = int(os.getenv('MONITORING_INTERVAL', '5'))  # seconds
    health_check_interval: int = int(os.getenv('HEALTH_CHECK_INTERVAL', '30'))  # seconds
    
    # Cutover Configuration
    cutover_timeout: int = int(os.getenv('CUTOVER_TIMEOUT', '300'))  # seconds
    rollback_timeout: int = int(os.getenv('ROLLBACK_TIMEOUT', '600'))  # seconds
    
    def __post_init__(self):
        if self.available_strategies is None:
            self.available_strategies = [
                'dms_hybrid',
                'binary_log_replication',
                'dual_write_pattern',
                'chunked_migration'
            ]

@dataclass
class SecurityConfig:
    """Security Configuration"""
    # VPC Configuration
    source_vpc_id: str = os.getenv('SOURCE_VPC_ID', '')
    target_vpc_id: str = os.getenv('TARGET_VPC_ID', '')
    
    source_subnet_ids: List[str] = None
    target_subnet_ids: List[str] = None
    
    # Security Groups
    source_security_group_id: str = os.getenv('SOURCE_SG_ID', '')
    target_security_group_id: str = os.getenv('TARGET_SG_ID', '')
    
    # Encryption
    encryption_in_transit: bool = True
    encryption_at_rest: bool = True
    
    # Network Configuration
    vpc_peering_connection_id: str = os.getenv('VPC_PEERING_ID', '')
    transit_gateway_id: str = os.getenv('TRANSIT_GATEWAY_ID', '')
    
    def __post_init__(self):
        if self.source_subnet_ids is None:
            self.source_subnet_ids = os.getenv('SOURCE_SUBNET_IDS', '').split(',')
        if self.target_subnet_ids is None:
            self.target_subnet_ids = os.getenv('TARGET_SUBNET_IDS', '').split(',')

@dataclass
class MonitoringConfig:
    """Monitoring and Alerting Configuration"""
    # CloudWatch Configuration
    log_group_name: str = '/aws/zdimp/migration'
    metric_namespace: str = 'ZDIMP/Migration'
    
    # Alerting
    sns_topic_arn: str = os.getenv('SNS_TOPIC_ARN', '')
    slack_webhook_url: str = os.getenv('SLACK_WEBHOOK_URL', '')
    
    # Performance Thresholds
    cpu_threshold: float = 80.0
    memory_threshold: float = 85.0
    connection_threshold: int = 1000
    replication_lag_threshold: int = 60  # seconds
    
    # Monitoring Intervals
    monitoring_interval: int = int(os.getenv('MONITORING_INTERVAL', '5'))  # seconds
    health_check_interval: int = int(os.getenv('HEALTH_CHECK_INTERVAL', '30'))  # seconds

@dataclass
class AIConfig:
    """AI/ML Configuration"""
    # Model Training
    training_data_path: str = 'data/training/'
    model_output_path: str = 'models/'
    
    # Feature Engineering
    feature_window_size: int = 100  # number of metrics to consider
    prediction_horizon: int = 300  # seconds to predict ahead
    
    # Model Parameters
    strategy_model_type: str = 'random_forest'
    failure_model_type: str = 'gradient_boosting'
    
    # Confidence Thresholds
    strategy_confidence_threshold: float = 0.8
    failure_prediction_threshold: float = 0.7

class ZDIMPConfig:
    """Main ZDIMP Configuration Class"""
    
    def __init__(self):
        self.aws = AWSConfig()
        self.database = DatabaseConfig()
        self.migration = MigrationConfig()
        self.security = SecurityConfig()
        self.monitoring = MonitoringConfig()
        self.ai = AIConfig()
        
        # Application Configuration
        self.app_host = os.getenv('APP_HOST', '0.0.0.0')
        self.app_port = int(os.getenv('APP_PORT', '5000'))
        self.debug = os.getenv('DEBUG', 'false').lower() == 'true'
        
        # Redis Configuration for Caching
        self.redis_host = os.getenv('REDIS_HOST', 'localhost')
        self.redis_port = int(os.getenv('REDIS_PORT', '6379'))
        self.redis_db = int(os.getenv('REDIS_DB', '0'))
        
        # Celery Configuration for Background Tasks
        self.celery_broker = os.getenv('CELERY_BROKER', f'redis://{self.redis_host}:{self.redis_port}/{self.redis_db}')
        self.celery_backend = os.getenv('CELERY_BACKEND', self.celery_broker)
    
    def validate_config(self) -> Dict[str, List[str]]:
        """Validate configuration and return any errors"""
        errors = {}
        
        # Validate AWS Configuration
        aws_errors = []
        if not self.aws.source_account_id:
            aws_errors.append("SOURCE_ACCOUNT_ID is required")
        if not self.aws.target_account_id:
            aws_errors.append("TARGET_ACCOUNT_ID is required")
        if aws_errors:
            errors['aws'] = aws_errors
        
        # Validate Database Configuration
        db_errors = []
        if not self.database.source_db_identifier:
            db_errors.append("SOURCE_DB_IDENTIFIER is required")
        if not self.database.target_db_identifier:
            db_errors.append("TARGET_DB_IDENTIFIER is required")
        if db_errors:
            errors['database'] = db_errors
        
        # Validate Security Configuration
        security_errors = []
        if not self.security.source_vpc_id:
            security_errors.append("SOURCE_VPC_ID is required")
        if not self.security.target_vpc_id:
            security_errors.append("TARGET_VPC_ID is required")
        if security_errors:
            errors['security'] = security_errors
        
        return errors
    
    def get_migration_strategy_weights(self) -> Dict[str, float]:
        """Get weights for different migration strategies based on configuration"""
        return {
            'dms_hybrid': 0.3,
            'binary_log_replication': 0.25,
            'dual_write_pattern': 0.25,
            'chunked_migration': 0.2
        }

# Global configuration instance
config = ZDIMPConfig()
