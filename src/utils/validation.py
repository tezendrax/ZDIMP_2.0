"""
ZDIMP Validation Utilities
Comprehensive validation functions for migration requests and configurations
"""

from typing import List, Dict, Any
import re
import ipaddress

from src.models.base import DatabaseConfig, MigrationContext
from src.api.v1.migrations import MigrationRequest


async def validate_migration_request(request: MigrationRequest) -> List[str]:
    """
    Validate migration request for correctness and security
    """
    errors = []
    
    # Validate source database
    source_errors = await validate_database_config(request.source, "source")
    errors.extend(source_errors)
    
    # Validate target database
    target_errors = await validate_database_config(request.target, "target")
    errors.extend(target_errors)
    
    # Validate migration context
    context_errors = await validate_migration_context(request.context)
    errors.extend(context_errors)
    
    # Validate compatibility between source and target
    compatibility_errors = await validate_source_target_compatibility(request.source, request.target)
    errors.extend(compatibility_errors)
    
    return errors


async def validate_database_config(config: DatabaseConfig, config_type: str) -> List[str]:
    """
    Validate database configuration
    """
    errors = []
    
    # Validate host
    if not _is_valid_hostname_or_ip(config.host):
        errors.append(f"{config_type} database host '{config.host}' is not valid")
    
    # Validate port range
    if not (1 <= config.port <= 65535):
        errors.append(f"{config_type} database port {config.port} is out of valid range")
    
    # Validate database name
    if not _is_valid_database_name(config.database):
        errors.append(f"{config_type} database name '{config.database}' contains invalid characters")
    
    # Validate engine
    if config.engine not in ['mysql', 'postgresql']:
        errors.append(f"{config_type} database engine '{config.engine}' is not supported")
    
    # Validate AWS account ID if provided
    if config.account_id and not _is_valid_aws_account_id(config.account_id):
        errors.append(f"{config_type} AWS account ID '{config.account_id}' is not valid")
    
    # Validate AWS region if provided
    if config.region and not _is_valid_aws_region(config.region):
        errors.append(f"{config_type} AWS region '{config.region}' is not valid")
    
    # Validate username
    if not _is_valid_username(config.username):
        errors.append(f"{config_type} database username '{config.username}' is not valid")
    
    return errors


async def validate_migration_context(context: MigrationContext) -> List[str]:
    """
    Validate migration context
    """
    errors = []
    
    # Validate regions
    if not _is_valid_aws_region(context.source_region):
        errors.append(f"Source region '{context.source_region}' is not valid")
    
    if not _is_valid_aws_region(context.target_region):
        errors.append(f"Target region '{context.target_region}' is not valid")
    
    # Validate downtime tolerance
    if context.downtime_tolerance_minutes <= 0:
        errors.append("Downtime tolerance must be greater than 0")
    
    if context.downtime_tolerance_minutes > 1440:  # 24 hours
        errors.append("Downtime tolerance cannot exceed 24 hours")
    
    # Validate business criticality
    valid_criticality = ['low', 'medium', 'high', 'critical']
    if context.business_criticality not in valid_criticality:
        errors.append(f"Business criticality must be one of: {valid_criticality}")
    
    # Validate data sensitivity
    valid_sensitivity = ['public', 'internal', 'confidential', 'restricted']
    if context.data_sensitivity not in valid_sensitivity:
        errors.append(f"Data sensitivity must be one of: {valid_sensitivity}")
    
    # Validate network bandwidth
    if context.network_bandwidth_mbps <= 0:
        errors.append("Network bandwidth must be greater than 0")
    
    # Validate maintenance window
    if context.maintenance_window_hours <= 0 or context.maintenance_window_hours > 24:
        errors.append("Maintenance window must be between 1 and 24 hours")
    
    # Validate compliance requirements
    valid_compliance = {'GDPR', 'HIPAA', 'SOX', 'PCI-DSS', 'ISO-27001', 'FedRAMP'}
    invalid_compliance = set(context.compliance_requirements) - valid_compliance
    if invalid_compliance:
        errors.append(f"Invalid compliance requirements: {invalid_compliance}")
    
    return errors


async def validate_source_target_compatibility(source: DatabaseConfig, target: DatabaseConfig) -> List[str]:
    """
    Validate compatibility between source and target databases
    """
    errors = []
    
    # Check if source and target are the same
    if (source.host == target.host and 
        source.port == target.port and 
        source.database == target.database):
        errors.append("Source and target databases cannot be the same")
    
    # Check engine compatibility
    if source.engine != target.engine:
        errors.append(f"Engine mismatch: source is {source.engine}, target is {target.engine}")
    
    # Validate cross-account setup
    if source.account_id and target.account_id and source.account_id != target.account_id:
        # This is cross-account - validate additional requirements
        if not source.region or not target.region:
            errors.append("AWS regions are required for cross-account migrations")
    
    return errors


def _is_valid_hostname_or_ip(hostname: str) -> bool:
    """
    Validate hostname or IP address
    """
    if not hostname:
        return False
    
    # Try to parse as IP address
    try:
        ipaddress.ip_address(hostname)
        return True
    except ValueError:
        pass
    
    # Validate as hostname
    if len(hostname) > 255:
        return False
    
    # Check hostname pattern
    hostname_pattern = re.compile(
        r'^[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?)*$'
    )
    
    return bool(hostname_pattern.match(hostname))


def _is_valid_database_name(name: str) -> bool:
    """
    Validate database name
    """
    if not name:
        return False
    
    # Basic validation - alphanumeric plus underscore, starting with letter
    pattern = re.compile(r'^[a-zA-Z][a-zA-Z0-9_]*$')
    return bool(pattern.match(name)) and len(name) <= 64


def _is_valid_aws_account_id(account_id: str) -> bool:
    """
    Validate AWS account ID
    """
    if not account_id:
        return True  # Optional field
    
    return account_id.isdigit() and len(account_id) == 12


def _is_valid_aws_region(region: str) -> bool:
    """
    Validate AWS region format
    """
    if not region:
        return False
    
    # Basic AWS region pattern
    pattern = re.compile(r'^[a-z]{2}-[a-z]+-\d+$')
    return bool(pattern.match(region))


def _is_valid_username(username: str) -> bool:
    """
    Validate database username
    """
    if not username:
        return False
    
    # Basic validation - alphanumeric plus underscore, no special chars
    pattern = re.compile(r'^[a-zA-Z0-9_]+$')
    return bool(pattern.match(username)) and 1 <= len(username) <= 63
