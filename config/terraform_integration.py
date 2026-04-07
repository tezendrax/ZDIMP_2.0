# 🔗 ZDIMP Terraform Integration - Python Application Enhancement
# Seamless integration between Terraform infrastructure and Python application

import json
import os
import boto3
import logging
from typing import Dict, Any, Optional
from pathlib import Path
from dataclasses import dataclass

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class TerraformConfig:
    """Terraform configuration data structure"""
    # Environment
    environment: str
    region: str
    
    # Network
    vpc_id: str
    public_subnet_ids: list
    private_subnet_ids: list
    
    # Database
    database_endpoint: str
    database_port: int
    database_name: str
    database_username: str
    database_password_secret_arn: str
    
    # Security
    kms_key_id: str
    migration_role_arn: str
    monitoring_role_arn: str
    
    # Application
    cluster_name: str
    service_name: str
    load_balancer_dns: str
    
    # Monitoring
    log_group_name: str
    sns_topic_arn: str

class TerraformIntegration:
    """
    Integration class for seamless Terraform and Python application coordination
    """
    
    def __init__(self, environment: str = "dev"):
        self.environment = environment
        self.project_root = Path(__file__).parent.parent
        self.config_dir = self.project_root / "config"
        self.terraform_outputs_file = self.config_dir / f"terraform_outputs_{environment}.json"
        
        # AWS clients
        self.secrets_client = None
        self.terraform_config = None
        
        # Load configuration
        self._load_terraform_config()
    
    def _load_terraform_config(self) -> None:
        """Load Terraform configuration from outputs file"""
        try:
            if self.terraform_outputs_file.exists():
                logger.info(f"Loading Terraform configuration from {self.terraform_outputs_file}")
                
                with open(self.terraform_outputs_file, 'r') as f:
                    terraform_data = json.load(f)
                
                # Extract ZDIMP configuration
                if 'zdimp_config' in terraform_data:
                    config_data = terraform_data['zdimp_config']['value']
                    
                    self.terraform_config = TerraformConfig(
                        environment=config_data['environment'],
                        region=config_data['region'],
                        vpc_id=config_data['vpc_id'],
                        public_subnet_ids=config_data['public_subnet_ids'],
                        private_subnet_ids=config_data['private_subnet_ids'],
                        database_endpoint=config_data['database']['endpoint'],
                        database_port=config_data['database']['port'],
                        database_name=config_data['database']['name'],
                        database_username=config_data['database']['username'],
                        database_password_secret_arn=config_data['database']['password_secret_arn'],
                        kms_key_id=config_data['security']['kms_key_id'],
                        migration_role_arn=config_data['security']['migration_role_arn'],
                        monitoring_role_arn=config_data['security']['monitoring_role_arn'],
                        cluster_name=config_data['application']['cluster_name'],
                        service_name=config_data['application']['service_name'],
                        load_balancer_dns=config_data['application']['load_balancer_dns'],
                        log_group_name=config_data['monitoring']['log_group_name'],
                        sns_topic_arn=config_data['monitoring']['sns_topic_arn']
                    )
                    
                    logger.info(f"✅ Terraform configuration loaded successfully for {self.environment}")
                else:
                    logger.warning("ZDIMP configuration not found in Terraform outputs")
            else:
                logger.warning(f"Terraform outputs file not found: {self.terraform_outputs_file}")
                logger.info("Using fallback configuration from environment variables")
                self._load_fallback_config()
                
        except Exception as e:
            logger.error(f"Failed to load Terraform configuration: {e}")
            self._load_fallback_config()
    
    def _load_fallback_config(self) -> None:
        """Load fallback configuration from environment variables"""
        logger.info("Loading fallback configuration from environment variables")
        
        self.terraform_config = TerraformConfig(
            environment=os.getenv('ENVIRONMENT', self.environment),
            region=os.getenv('AWS_DEFAULT_REGION', 'us-east-1'),
            vpc_id=os.getenv('VPC_ID', ''),
            public_subnet_ids=os.getenv('PUBLIC_SUBNET_IDS', '').split(','),
            private_subnet_ids=os.getenv('PRIVATE_SUBNET_IDS', '').split(','),
            database_endpoint=os.getenv('DATABASE_ENDPOINT', ''),
            database_port=int(os.getenv('DATABASE_PORT', '3306')),
            database_name=os.getenv('DATABASE_NAME', 'zdimp'),
            database_username=os.getenv('DATABASE_USERNAME', 'zdimp_admin'),
            database_password_secret_arn=os.getenv('DATABASE_PASSWORD_SECRET_ARN', ''),
            kms_key_id=os.getenv('KMS_KEY_ID', ''),
            migration_role_arn=os.getenv('MIGRATION_ROLE_ARN', ''),
            monitoring_role_arn=os.getenv('MONITORING_ROLE_ARN', ''),
            cluster_name=os.getenv('ECS_CLUSTER_NAME', ''),
            service_name=os.getenv('ECS_SERVICE_NAME', ''),
            load_balancer_dns=os.getenv('LOAD_BALANCER_DNS', ''),
            log_group_name=os.getenv('LOG_GROUP_NAME', ''),
            sns_topic_arn=os.getenv('SNS_TOPIC_ARN', '')
        )
    
    def get_database_credentials(self) -> Dict[str, str]:
        """Retrieve database credentials from AWS Secrets Manager"""
        try:
            if not self.secrets_client:
                self.secrets_client = boto3.client('secretsmanager', region_name=self.terraform_config.region)
            
            if self.terraform_config.database_password_secret_arn:
                logger.info("Retrieving database credentials from Secrets Manager")
                
                response = self.secrets_client.get_secret_value(
                    SecretId=self.terraform_config.database_password_secret_arn
                )
                
                secret_data = json.loads(response['SecretString'])
                
                return {
                    'host': secret_data.get('host', self.terraform_config.database_endpoint),
                    'port': str(secret_data.get('port', self.terraform_config.database_port)),
                    'database': secret_data.get('dbname', self.terraform_config.database_name),
                    'username': secret_data.get('username', self.terraform_config.database_username),
                    'password': secret_data.get('password', ''),
                    'engine': secret_data.get('engine', 'mysql')
                }
            else:
                logger.warning("Database password secret ARN not available")
                return {
                    'host': self.terraform_config.database_endpoint,
                    'port': str(self.terraform_config.database_port),
                    'database': self.terraform_config.database_name,
                    'username': self.terraform_config.database_username,
                    'password': os.getenv('DATABASE_PASSWORD', ''),
                    'engine': 'mysql'
                }
                
        except Exception as e:
            logger.error(f"Failed to retrieve database credentials: {e}")
            raise
    
    def get_migration_config(self) -> Dict[str, Any]:
        """Get migration-specific configuration"""
        return {
            'source': {
                'account_id': os.getenv('SOURCE_ACCOUNT_ID', ''),
                'region': self.terraform_config.region,
                'vpc_id': self.terraform_config.vpc_id,
                'subnet_ids': self.terraform_config.private_subnet_ids,
                'role_arn': self.terraform_config.migration_role_arn
            },
            'target': {
                'account_id': os.getenv('TARGET_ACCOUNT_ID', ''),
                'region': self.terraform_config.region,
                'vpc_id': self.terraform_config.vpc_id,
                'subnet_ids': self.terraform_config.private_subnet_ids,
                'role_arn': self.terraform_config.migration_role_arn
            },
            'security': {
                'kms_key_id': self.terraform_config.kms_key_id,
                'encryption_enabled': True
            },
            'monitoring': {
                'log_group_name': self.terraform_config.log_group_name,
                'sns_topic_arn': self.terraform_config.sns_topic_arn,
                'monitoring_role_arn': self.terraform_config.monitoring_role_arn
            }
        }
    
    def get_application_config(self) -> Dict[str, Any]:
        """Get application-specific configuration"""
        return {
            'environment': self.terraform_config.environment,
            'region': self.terraform_config.region,
            'ecs': {
                'cluster_name': self.terraform_config.cluster_name,
                'service_name': self.terraform_config.service_name
            },
            'load_balancer': {
                'dns_name': self.terraform_config.load_balancer_dns,
                'health_check_url': f"https://{self.terraform_config.load_balancer_dns}/health"
            },
            'logging': {
                'log_group': self.terraform_config.log_group_name,
                'log_level': 'INFO' if self.terraform_config.environment == 'prod' else 'DEBUG'
            }
        }
    
    def update_application_config(self) -> None:
        """Update the main application configuration with Terraform values"""
        try:
            # Import the main config module
            import sys
            sys.path.append(str(self.project_root))
            from config import config
            
            # Update database configuration
            db_creds = self.get_database_credentials()
            config.database.source_host = db_creds['host']
            config.database.source_port = int(db_creds['port'])
            config.database.source_username = db_creds['username']
            config.database.source_password = db_creds['password']
            config.database.database_engine = db_creds['engine']
            
            # Update AWS configuration
            config.aws.source_region = self.terraform_config.region
            config.aws.target_region = self.terraform_config.region
            
            # Update security configuration
            config.security.source_vpc_id = self.terraform_config.vpc_id
            config.security.target_vpc_id = self.terraform_config.vpc_id
            
            # Update monitoring configuration
            config.monitoring.log_group_name = self.terraform_config.log_group_name
            config.monitoring.sns_topic_arn = self.terraform_config.sns_topic_arn
            
            logger.info("✅ Application configuration updated with Terraform values")
            
        except Exception as e:
            logger.error(f"Failed to update application configuration: {e}")
            raise
    
    def validate_infrastructure(self) -> Dict[str, bool]:
        """Validate that Terraform infrastructure is properly deployed"""
        validation_results = {}
        
        try:
            # Initialize AWS clients
            ec2_client = boto3.client('ec2', region_name=self.terraform_config.region)
            rds_client = boto3.client('rds', region_name=self.terraform_config.region)
            ecs_client = boto3.client('ecs', region_name=self.terraform_config.region)
            
            # Validate VPC
            try:
                vpc_response = ec2_client.describe_vpcs(VpcIds=[self.terraform_config.vpc_id])
                validation_results['vpc'] = len(vpc_response['Vpcs']) > 0
            except Exception as e:
                logger.warning(f"VPC validation failed: {e}")
                validation_results['vpc'] = False
            
            # Validate database
            try:
                db_instances = rds_client.describe_db_instances()
                db_found = any(
                    instance['Endpoint']['Address'] == self.terraform_config.database_endpoint
                    for instance in db_instances['DBInstances']
                )
                validation_results['database'] = db_found
            except Exception as e:
                logger.warning(f"Database validation failed: {e}")
                validation_results['database'] = False
            
            # Validate ECS cluster
            try:
                if self.terraform_config.cluster_name:
                    cluster_response = ecs_client.describe_clusters(
                        clusters=[self.terraform_config.cluster_name]
                    )
                    validation_results['ecs_cluster'] = len(cluster_response['clusters']) > 0
                else:
                    validation_results['ecs_cluster'] = False
            except Exception as e:
                logger.warning(f"ECS cluster validation failed: {e}")
                validation_results['ecs_cluster'] = False
            
            # Validate secrets
            try:
                if self.terraform_config.database_password_secret_arn:
                    self.get_database_credentials()
                    validation_results['secrets'] = True
                else:
                    validation_results['secrets'] = False
            except Exception as e:
                logger.warning(f"Secrets validation failed: {e}")
                validation_results['secrets'] = False
            
            # Overall validation
            all_valid = all(validation_results.values())
            logger.info(f"Infrastructure validation: {'✅ PASSED' if all_valid else '⚠️ PARTIAL'}")
            
            return validation_results
            
        except Exception as e:
            logger.error(f"Infrastructure validation failed: {e}")
            return {'error': False}
    
    def get_health_check_endpoints(self) -> Dict[str, str]:
        """Get health check endpoints for monitoring"""
        base_url = f"https://{self.terraform_config.load_balancer_dns}" if self.terraform_config.load_balancer_dns else "http://localhost:5000"
        
        return {
            'application': f"{base_url}/health",
            'database': f"{base_url}/api/health/database",
            'infrastructure': f"{base_url}/api/health/infrastructure",
            'migration': f"{base_url}/api/health/migration"
        }
    
    def export_environment_variables(self) -> str:
        """Export configuration as environment variables script"""
        env_vars = []
        
        # Database configuration
        env_vars.extend([
            f"export DATABASE_ENDPOINT='{self.terraform_config.database_endpoint}'",
            f"export DATABASE_PORT='{self.terraform_config.database_port}'",
            f"export DATABASE_NAME='{self.terraform_config.database_name}'",
            f"export DATABASE_USERNAME='{self.terraform_config.database_username}'",
            f"export DATABASE_PASSWORD_SECRET_ARN='{self.terraform_config.database_password_secret_arn}'"
        ])
        
        # AWS configuration
        env_vars.extend([
            f"export AWS_DEFAULT_REGION='{self.terraform_config.region}'",
            f"export VPC_ID='{self.terraform_config.vpc_id}'",
            f"export KMS_KEY_ID='{self.terraform_config.kms_key_id}'"
        ])
        
        # Application configuration
        env_vars.extend([
            f"export ENVIRONMENT='{self.terraform_config.environment}'",
            f"export ECS_CLUSTER_NAME='{self.terraform_config.cluster_name}'",
            f"export ECS_SERVICE_NAME='{self.terraform_config.service_name}'",
            f"export LOAD_BALANCER_DNS='{self.terraform_config.load_balancer_dns}'"
        ])
        
        # Monitoring configuration
        env_vars.extend([
            f"export LOG_GROUP_NAME='{self.terraform_config.log_group_name}'",
            f"export SNS_TOPIC_ARN='{self.terraform_config.sns_topic_arn}'"
        ])
        
        return '\n'.join(env_vars)

# Global integration instance
terraform_integration = None

def get_terraform_integration(environment: str = None) -> TerraformIntegration:
    """Get or create Terraform integration instance"""
    global terraform_integration
    
    if terraform_integration is None or (environment and terraform_integration.environment != environment):
        env = environment or os.getenv('ENVIRONMENT', 'dev')
        terraform_integration = TerraformIntegration(env)
    
    return terraform_integration

def initialize_terraform_integration(environment: str = None) -> TerraformIntegration:
    """Initialize Terraform integration and update application configuration"""
    integration = get_terraform_integration(environment)
    
    try:
        # Update application configuration
        integration.update_application_config()
        
        # Validate infrastructure
        validation_results = integration.validate_infrastructure()
        
        if not all(validation_results.values()):
            logger.warning("Some infrastructure components failed validation")
            for component, status in validation_results.items():
                if not status:
                    logger.warning(f"  - {component}: ❌ FAILED")
        else:
            logger.info("✅ All infrastructure components validated successfully")
        
        return integration
        
    except Exception as e:
        logger.error(f"Failed to initialize Terraform integration: {e}")
        raise

if __name__ == "__main__":
    # Test the integration
    integration = initialize_terraform_integration()
    
    print("🔗 ZDIMP Terraform Integration Test")
    print("=" * 50)
    
    # Show configuration
    print(f"Environment: {integration.terraform_config.environment}")
    print(f"Region: {integration.terraform_config.region}")
    print(f"VPC ID: {integration.terraform_config.vpc_id}")
    print(f"Database Endpoint: {integration.terraform_config.database_endpoint}")
    
    # Show health check endpoints
    health_endpoints = integration.get_health_check_endpoints()
    print("\nHealth Check Endpoints:")
    for name, url in health_endpoints.items():
        print(f"  {name}: {url}")
    
    # Export environment variables
    env_script = integration.export_environment_variables()
    with open(f"config/terraform_env_{integration.terraform_config.environment}.sh", "w") as f:
        f.write("#!/bin/bash\n# ZDIMP Terraform Environment Variables\n\n")
        f.write(env_script)
    
    print(f"\n✅ Environment variables exported to config/terraform_env_{integration.terraform_config.environment}.sh")
