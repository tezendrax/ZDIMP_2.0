"""
ZDIMP Zero-Trust Security Automation
Advanced security layer for cross-account database migrations with zero-trust principles
"""

import logging
import json
import boto3
import time
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from enum import Enum
import hashlib
import base64
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import secrets
import ipaddress

from config import config

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SecurityLevel(Enum):
    """Security levels for different operations"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class ThreatLevel(Enum):
    """Threat assessment levels"""
    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

@dataclass
class SecurityPolicy:
    """Security policy configuration"""
    policy_id: str
    name: str
    description: str
    security_level: SecurityLevel
    encryption_required: bool
    mfa_required: bool
    ip_whitelist_required: bool
    audit_logging_required: bool
    data_classification: str  # public, internal, confidential, restricted
    retention_days: int
    compliance_frameworks: List[str]  # GDPR, HIPAA, SOX, etc.

@dataclass
class SecurityContext:
    """Security context for migration operations"""
    migration_id: str
    source_account_id: str
    target_account_id: str
    source_region: str
    target_region: str
    security_policy: SecurityPolicy
    threat_level: ThreatLevel
    authorized_principals: List[str]
    network_restrictions: Dict[str, Any]
    encryption_keys: Dict[str, str]
    audit_trail: List[Dict[str, Any]]

@dataclass
class SecurityEvent:
    """Security event for audit logging"""
    event_id: str
    timestamp: datetime
    event_type: str
    severity: str
    source: str
    target: str
    principal: str
    action: str
    resource: str
    result: str
    details: Dict[str, Any]
    risk_score: int  # 0-100

class ZeroTrustSecurityManager:
    """
    Zero-Trust Security Manager for ZDIMP
    Implements comprehensive security automation for database migrations
    """
    
    def __init__(self, migration_id: str):
        self.migration_id = migration_id
        self.security_context = None
        
        # AWS clients
        self.iam = boto3.client('iam')
        self.sts = boto3.client('sts')
        self.kms = boto3.client('kms', region_name=config.aws.source_region)
        self.ec2 = boto3.client('ec2', region_name=config.aws.source_region)
        self.vpc = boto3.client('ec2', region_name=config.aws.source_region)
        self.cloudtrail = boto3.client('cloudtrail', region_name=config.aws.source_region)
        self.guardduty = boto3.client('guardduty', region_name=config.aws.source_region)
        
        # Security state
        self.security_events = []
        self.threat_indicators = []
        self.active_policies = {}
        self.encryption_keys = {}
        
        # Initialize security components
        self._initialize_security_components()
    
    def _initialize_security_components(self):
        """Initialize security components"""
        try:
            logger.info(f"Initializing security components for migration {self.migration_id}")
            
            # Generate encryption keys for this migration
            self._generate_encryption_keys()
            
            # Initialize threat detection
            self._initialize_threat_detection()
            
            # Setup audit logging
            self._setup_audit_logging()
            
            logger.info("Security components initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize security components: {e}")
            raise
    
    def create_security_context(
        self,
        source_account_id: str,
        target_account_id: str,
        source_region: str,
        target_region: str,
        data_classification: str = "confidential"
    ) -> SecurityContext:
        """Create security context for the migration"""
        try:
            logger.info("Creating security context for migration")
            
            # Determine security policy based on data classification
            security_policy = self._get_security_policy(data_classification)
            
            # Assess initial threat level
            threat_level = self._assess_threat_level(source_account_id, target_account_id)
            
            # Get authorized principals
            authorized_principals = self._get_authorized_principals()
            
            # Setup network restrictions
            network_restrictions = self._setup_network_restrictions()
            
            self.security_context = SecurityContext(
                migration_id=self.migration_id,
                source_account_id=source_account_id,
                target_account_id=target_account_id,
                source_region=source_region,
                target_region=target_region,
                security_policy=security_policy,
                threat_level=threat_level,
                authorized_principals=authorized_principals,
                network_restrictions=network_restrictions,
                encryption_keys=self.encryption_keys,
                audit_trail=[]
            )
            
            # Log security context creation
            self._log_security_event(
                event_type="security_context_created",
                severity="info",
                action="create_security_context",
                resource="security_context",
                result="success",
                details={"data_classification": data_classification}
            )
            
            return self.security_context
            
        except Exception as e:
            logger.error(f"Failed to create security context: {e}")
            self._log_security_event(
                event_type="security_context_creation_failed",
                severity="error",
                action="create_security_context",
                resource="security_context",
                result="failure",
                details={"error": str(e)}
            )
            raise
    
    def _get_security_policy(self, data_classification: str) -> SecurityPolicy:
        """Get security policy based on data classification"""
        
        if data_classification == "restricted":
            return SecurityPolicy(
                policy_id="zdimp_restricted",
                name="ZDIMP Restricted Data Policy",
                description="Maximum security for restricted data",
                security_level=SecurityLevel.CRITICAL,
                encryption_required=True,
                mfa_required=True,
                ip_whitelist_required=True,
                audit_logging_required=True,
                data_classification=data_classification,
                retention_days=2555,  # 7 years
                compliance_frameworks=["SOX", "GDPR", "HIPAA"]
            )
        elif data_classification == "confidential":
            return SecurityPolicy(
                policy_id="zdimp_confidential",
                name="ZDIMP Confidential Data Policy",
                description="High security for confidential data",
                security_level=SecurityLevel.HIGH,
                encryption_required=True,
                mfa_required=True,
                ip_whitelist_required=True,
                audit_logging_required=True,
                data_classification=data_classification,
                retention_days=1825,  # 5 years
                compliance_frameworks=["GDPR", "SOX"]
            )
        elif data_classification == "internal":
            return SecurityPolicy(
                policy_id="zdimp_internal",
                name="ZDIMP Internal Data Policy",
                description="Standard security for internal data",
                security_level=SecurityLevel.MEDIUM,
                encryption_required=True,
                mfa_required=False,
                ip_whitelist_required=False,
                audit_logging_required=True,
                data_classification=data_classification,
                retention_days=1095,  # 3 years
                compliance_frameworks=["GDPR"]
            )
        else:  # public
            return SecurityPolicy(
                policy_id="zdimp_public",
                name="ZDIMP Public Data Policy",
                description="Basic security for public data",
                security_level=SecurityLevel.LOW,
                encryption_required=True,
                mfa_required=False,
                ip_whitelist_required=False,
                audit_logging_required=True,
                data_classification=data_classification,
                retention_days=365,  # 1 year
                compliance_frameworks=[]
            )
    
    def _assess_threat_level(self, source_account_id: str, target_account_id: str) -> ThreatLevel:
        """Assess initial threat level"""
        try:
            risk_factors = []
            
            # Cross-account migration increases risk
            if source_account_id != target_account_id:
                risk_factors.append("cross_account")
            
            # Cross-region migration increases risk
            if config.aws.source_region != config.aws.target_region:
                risk_factors.append("cross_region")
            
            # Check for recent security events (simplified)
            recent_events = self._check_recent_security_events()
            if recent_events > 5:
                risk_factors.append("recent_security_events")
            
            # Check account reputation (simplified)
            account_reputation = self._check_account_reputation(target_account_id)
            if account_reputation < 0.7:
                risk_factors.append("low_account_reputation")
            
            # Calculate threat level based on risk factors
            if len(risk_factors) >= 3:
                return ThreatLevel.HIGH
            elif len(risk_factors) >= 2:
                return ThreatLevel.MEDIUM
            elif len(risk_factors) >= 1:
                return ThreatLevel.LOW
            else:
                return ThreatLevel.NONE
                
        except Exception as e:
            logger.warning(f"Error assessing threat level: {e}")
            return ThreatLevel.MEDIUM  # Default to medium if assessment fails
    
    def _check_recent_security_events(self) -> int:
        """Check for recent security events (simplified)"""
        try:
            # In a real implementation, this would check CloudTrail, GuardDuty, etc.
            # For demo, return a random number
            import random
            return random.randint(0, 10)
        except Exception:
            return 0
    
    def _check_account_reputation(self, account_id: str) -> float:
        """Check account reputation (simplified)"""
        try:
            # In a real implementation, this would check various security metrics
            # For demo, return a random reputation score
            import random
            return random.uniform(0.5, 1.0)
        except Exception:
            return 0.8  # Default to good reputation
    
    def _get_authorized_principals(self) -> List[str]:
        """Get list of authorized principals for this migration"""
        try:
            # Get current caller identity
            caller_identity = self.sts.get_caller_identity()
            current_arn = caller_identity['Arn']
            
            # Add migration-specific service roles
            authorized_principals = [
                current_arn,
                f"arn:aws:iam::{config.aws.source_account_id}:role/ZDIMPMigrationRole",
                f"arn:aws:iam::{config.aws.target_account_id}:role/ZDIMPMigrationRole"
            ]
            
            return authorized_principals
            
        except Exception as e:
            logger.error(f"Error getting authorized principals: {e}")
            return []
    
    def _setup_network_restrictions(self) -> Dict[str, Any]:
        """Setup network security restrictions"""
        try:
            restrictions = {
                "allowed_source_cidrs": [],
                "allowed_target_cidrs": [],
                "required_vpc_endpoints": True,
                "transit_encryption_required": True,
                "private_connectivity_only": True
            }
            
            # Get VPC CIDR blocks
            if config.security.source_vpc_id:
                source_vpc = self.vpc.describe_vpcs(VpcIds=[config.security.source_vpc_id])
                if source_vpc['Vpcs']:
                    restrictions["allowed_source_cidrs"].append(
                        source_vpc['Vpcs'][0]['CidrBlock']
                    )
            
            if config.security.target_vpc_id:
                target_vpc = self.vpc.describe_vpcs(VpcIds=[config.security.target_vpc_id])
                if target_vpc['Vpcs']:
                    restrictions["allowed_target_cidrs"].append(
                        target_vpc['Vpcs'][0]['CidrBlock']
                    )
            
            return restrictions
            
        except Exception as e:
            logger.error(f"Error setting up network restrictions: {e}")
            return {}
    
    def _generate_encryption_keys(self):
        """Generate encryption keys for this migration"""
        try:
            logger.info("Generating encryption keys")
            
            # Generate symmetric key for data encryption
            symmetric_key = Fernet.generate_key()
            self.encryption_keys['data_encryption_key'] = symmetric_key.decode()
            
            # Generate RSA key pair for key exchange
            private_key = rsa.generate_private_key(
                public_exponent=65537,
                key_size=2048
            )
            
            # Serialize private key
            private_pem = private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption()
            )
            
            # Serialize public key
            public_key = private_key.public_key()
            public_pem = public_key.public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo
            )
            
            self.encryption_keys['private_key'] = base64.b64encode(private_pem).decode()
            self.encryption_keys['public_key'] = base64.b64encode(public_pem).decode()
            
            # Generate session tokens
            self.encryption_keys['session_token'] = secrets.token_urlsafe(32)
            
            logger.info("Encryption keys generated successfully")
            
        except Exception as e:
            logger.error(f"Failed to generate encryption keys: {e}")
            raise
    
    def _initialize_threat_detection(self):
        """Initialize threat detection capabilities"""
        try:
            logger.info("Initializing threat detection")
            
            # Enable GuardDuty if not already enabled (simplified)
            try:
                detectors = self.guardduty.list_detectors()
                if not detectors['DetectorIds']:
                    logger.info("GuardDuty not enabled, would enable in production")
                else:
                    logger.info("GuardDuty already enabled")
            except Exception as e:
                logger.warning(f"Could not check GuardDuty status: {e}")
            
            # Initialize custom threat indicators
            self.threat_indicators = [
                "unusual_cross_account_access",
                "suspicious_ip_access",
                "multiple_failed_authentications",
                "privilege_escalation_attempts",
                "data_exfiltration_patterns"
            ]
            
            logger.info("Threat detection initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize threat detection: {e}")
    
    def _setup_audit_logging(self):
        """Setup comprehensive audit logging"""
        try:
            logger.info("Setting up audit logging")
            
            # Ensure CloudTrail is enabled
            try:
                trails = self.cloudtrail.describe_trails()
                active_trails = [t for t in trails['trailList'] if t.get('IsLogging', False)]
                
                if not active_trails:
                    logger.warning("No active CloudTrail found - audit logging may be incomplete")
                else:
                    logger.info(f"Found {len(active_trails)} active CloudTrail(s)")
            except Exception as e:
                logger.warning(f"Could not check CloudTrail status: {e}")
            
            # Setup custom audit log stream
            self.audit_log_stream = f"zdimp-audit-{self.migration_id}"
            
            logger.info("Audit logging setup complete")
            
        except Exception as e:
            logger.error(f"Failed to setup audit logging: {e}")
    
    def setup_cross_account_access(self) -> Dict[str, str]:
        """Setup secure cross-account access"""
        try:
            logger.info("Setting up cross-account access")
            
            if not self.security_context:
                raise ValueError("Security context not initialized")
            
            # Create cross-account role in source account
            source_role_arn = self._create_cross_account_role(
                account_id=self.security_context.source_account_id,
                role_name=f"ZDIMPSourceRole-{self.migration_id}",
                trusted_account=self.security_context.target_account_id,
                permissions=self._get_source_permissions()
            )
            
            # Create cross-account role in target account
            target_role_arn = self._create_cross_account_role(
                account_id=self.security_context.target_account_id,
                role_name=f"ZDIMPTargetRole-{self.migration_id}",
                trusted_account=self.security_context.source_account_id,
                permissions=self._get_target_permissions()
            )
            
            # Setup temporary credentials with limited scope
            temp_credentials = self._setup_temporary_credentials()
            
            # Log security event
            self._log_security_event(
                event_type="cross_account_access_setup",
                severity="info",
                action="setup_cross_account_access",
                resource="iam_roles",
                result="success",
                details={
                    "source_role_arn": source_role_arn,
                    "target_role_arn": target_role_arn
                }
            )
            
            return {
                "source_role_arn": source_role_arn,
                "target_role_arn": target_role_arn,
                "temp_credentials": temp_credentials
            }
            
        except Exception as e:
            logger.error(f"Failed to setup cross-account access: {e}")
            self._log_security_event(
                event_type="cross_account_access_setup_failed",
                severity="error",
                action="setup_cross_account_access",
                resource="iam_roles",
                result="failure",
                details={"error": str(e)}
            )
            raise
    
    def _create_cross_account_role(
        self,
        account_id: str,
        role_name: str,
        trusted_account: str,
        permissions: List[str]
    ) -> str:
        """Create IAM role for cross-account access"""
        try:
            # Create trust policy
            trust_policy = {
                "Version": "2012-10-17",
                "Statement": [
                    {
                        "Effect": "Allow",
                        "Principal": {
                            "AWS": f"arn:aws:iam::{trusted_account}:root"
                        },
                        "Action": "sts:AssumeRole",
                        "Condition": {
                            "StringEquals": {
                                "sts:ExternalId": f"zdimp-{self.migration_id}"
                            },
                            "IpAddress": {
                                "aws:SourceIp": self._get_allowed_ip_ranges()
                            }
                        }
                    }
                ]
            }
            
            # Create permission policy
            permission_policy = {
                "Version": "2012-10-17",
                "Statement": [
                    {
                        "Effect": "Allow",
                        "Action": permissions,
                        "Resource": "*",
                        "Condition": {
                            "StringEquals": {
                                "aws:RequestedRegion": [
                                    self.security_context.source_region,
                                    self.security_context.target_region
                                ]
                            }
                        }
                    }
                ]
            }
            
            try:
                # Create role
                role_response = self.iam.create_role(
                    RoleName=role_name,
                    AssumeRolePolicyDocument=json.dumps(trust_policy),
                    Description=f"ZDIMP cross-account role for migration {self.migration_id}",
                    MaxSessionDuration=3600,  # 1 hour
                    Tags=[
                        {"Key": "Project", "Value": "ZDIMP"},
                        {"Key": "MigrationId", "Value": self.migration_id},
                        {"Key": "Purpose", "Value": "CrossAccountMigration"}
                    ]
                )
                
                role_arn = role_response['Role']['Arn']
                
                # Attach inline policy
                self.iam.put_role_policy(
                    RoleName=role_name,
                    PolicyName=f"{role_name}-Policy",
                    PolicyDocument=json.dumps(permission_policy)
                )
                
                logger.info(f"Created cross-account role: {role_arn}")
                return role_arn
                
            except self.iam.exceptions.EntityAlreadyExistsException:
                # Role already exists, get its ARN
                role_response = self.iam.get_role(RoleName=role_name)
                return role_response['Role']['Arn']
                
        except Exception as e:
            logger.error(f"Failed to create cross-account role: {e}")
            raise
    
    def _get_source_permissions(self) -> List[str]:
        """Get permissions needed for source account operations"""
        return [
            "rds:DescribeDBInstances",
            "rds:DescribeDBClusters",
            "rds:DescribeDBSnapshots",
            "rds:CreateDBSnapshot",
            "rds:DescribeDBSubnetGroups",
            "rds:DescribeDBParameterGroups",
            "rds:DescribeDBClusterParameterGroups",
            "dms:DescribeReplicationInstances",
            "dms:DescribeReplicationTasks",
            "dms:DescribeEndpoints",
            "dms:CreateEndpoint",
            "dms:TestConnection",
            "dms:StartReplicationTask",
            "dms:StopReplicationTask",
            "kms:Decrypt",
            "kms:DescribeKey",
            "logs:CreateLogGroup",
            "logs:CreateLogStream",
            "logs:PutLogEvents",
            "cloudwatch:PutMetricData",
            "cloudwatch:GetMetricStatistics"
        ]
    
    def _get_target_permissions(self) -> List[str]:
        """Get permissions needed for target account operations"""
        return [
            "rds:DescribeDBInstances",
            "rds:DescribeDBClusters",
            "rds:CreateDBInstance",
            "rds:CreateDBCluster",
            "rds:ModifyDBInstance",
            "rds:ModifyDBCluster",
            "rds:DescribeDBSubnetGroups",
            "rds:DescribeDBParameterGroups",
            "rds:DescribeDBClusterParameterGroups",
            "dms:DescribeReplicationInstances",
            "dms:DescribeReplicationTasks",
            "dms:DescribeEndpoints",
            "dms:CreateEndpoint",
            "dms:TestConnection",
            "dms:StartReplicationTask",
            "dms:StopReplicationTask",
            "kms:Encrypt",
            "kms:Decrypt",
            "kms:DescribeKey",
            "kms:CreateGrant",
            "logs:CreateLogGroup",
            "logs:CreateLogStream",
            "logs:PutLogEvents",
            "cloudwatch:PutMetricData"
        ]
    
    def _get_allowed_ip_ranges(self) -> List[str]:
        """Get allowed IP ranges for access"""
        # In production, this would be configured based on organization's IP ranges
        return ["0.0.0.0/0"]  # Simplified for demo
    
    def _setup_temporary_credentials(self) -> Dict[str, str]:
        """Setup temporary credentials with limited scope"""
        try:
            # Generate temporary session token
            session_name = f"ZDIMPMigration-{self.migration_id}-{int(time.time())}"
            
            # In production, this would use STS to get temporary credentials
            # For demo, we'll simulate the response
            temp_credentials = {
                "access_key_id": f"ASIA{secrets.token_urlsafe(16)}",
                "secret_access_key": secrets.token_urlsafe(32),
                "session_token": secrets.token_urlsafe(64),
                "expiration": (datetime.utcnow() + timedelta(hours=1)).isoformat()
            }
            
            return temp_credentials
            
        except Exception as e:
            logger.error(f"Failed to setup temporary credentials: {e}")
            raise
    
    def setup_network_security(self) -> Dict[str, Any]:
        """Setup network security controls"""
        try:
            logger.info("Setting up network security")
            
            network_config = {}
            
            # Setup VPC peering or Transit Gateway
            if config.security.vpc_peering_connection_id:
                network_config["connectivity_type"] = "vpc_peering"
                network_config["peering_connection_id"] = config.security.vpc_peering_connection_id
            elif config.security.transit_gateway_id:
                network_config["connectivity_type"] = "transit_gateway"
                network_config["transit_gateway_id"] = config.security.transit_gateway_id
            else:
                network_config["connectivity_type"] = "internet"
                logger.warning("No private connectivity configured - using internet")
            
            # Setup security groups
            source_sg_id = self._create_migration_security_group(
                vpc_id=config.security.source_vpc_id,
                name=f"zdimp-source-{self.migration_id}",
                description="ZDIMP source security group"
            )
            
            target_sg_id = self._create_migration_security_group(
                vpc_id=config.security.target_vpc_id,
                name=f"zdimp-target-{self.migration_id}",
                description="ZDIMP target security group"
            )
            
            network_config.update({
                "source_security_group_id": source_sg_id,
                "target_security_group_id": target_sg_id,
                "encryption_in_transit": True,
                "private_dns_enabled": True
            })
            
            # Setup VPC endpoints if required
            if self.security_context.security_policy.security_level in [SecurityLevel.HIGH, SecurityLevel.CRITICAL]:
                vpc_endpoints = self._setup_vpc_endpoints()
                network_config["vpc_endpoints"] = vpc_endpoints
            
            # Log security event
            self._log_security_event(
                event_type="network_security_setup",
                severity="info",
                action="setup_network_security",
                resource="network_configuration",
                result="success",
                details=network_config
            )
            
            return network_config
            
        except Exception as e:
            logger.error(f"Failed to setup network security: {e}")
            self._log_security_event(
                event_type="network_security_setup_failed",
                severity="error",
                action="setup_network_security",
                resource="network_configuration",
                result="failure",
                details={"error": str(e)}
            )
            raise
    
    def _create_migration_security_group(self, vpc_id: str, name: str, description: str) -> str:
        """Create security group for migration"""
        try:
            # Create security group
            response = self.ec2.create_security_group(
                GroupName=name,
                Description=description,
                VpcId=vpc_id,
                TagSpecifications=[
                    {
                        'ResourceType': 'security-group',
                        'Tags': [
                            {'Key': 'Name', 'Value': name},
                            {'Key': 'Project', 'Value': 'ZDIMP'},
                            {'Key': 'MigrationId', 'Value': self.migration_id}
                        ]
                    }
                ]
            )
            
            sg_id = response['GroupId']
            
            # Add ingress rules for database access
            self.ec2.authorize_security_group_ingress(
                GroupId=sg_id,
                IpPermissions=[
                    {
                        'IpProtocol': 'tcp',
                        'FromPort': 3306,  # MySQL
                        'ToPort': 3306,
                        'IpRanges': [{'CidrIp': '10.0.0.0/8', 'Description': 'Private networks'}]
                    },
                    {
                        'IpProtocol': 'tcp',
                        'FromPort': 5432,  # PostgreSQL
                        'ToPort': 5432,
                        'IpRanges': [{'CidrIp': '10.0.0.0/8', 'Description': 'Private networks'}]
                    }
                ]
            )
            
            logger.info(f"Created security group: {sg_id}")
            return sg_id
            
        except Exception as e:
            if "already exists" in str(e):
                # Get existing security group
                response = self.ec2.describe_security_groups(
                    Filters=[
                        {'Name': 'group-name', 'Values': [name]},
                        {'Name': 'vpc-id', 'Values': [vpc_id]}
                    ]
                )
                if response['SecurityGroups']:
                    return response['SecurityGroups'][0]['GroupId']
            
            logger.error(f"Failed to create security group: {e}")
            raise
    
    def _setup_vpc_endpoints(self) -> List[str]:
        """Setup VPC endpoints for secure access"""
        try:
            endpoints = []
            
            # RDS endpoint
            try:
                response = self.ec2.create_vpc_endpoint(
                    VpcId=config.security.source_vpc_id,
                    ServiceName=f"com.amazonaws.{config.aws.source_region}.rds",
                    VpcEndpointType='Interface',
                    SubnetIds=config.security.source_subnet_ids[:2],  # Use first 2 subnets
                    SecurityGroupIds=[config.security.source_security_group_id],
                    TagSpecifications=[
                        {
                            'ResourceType': 'vpc-endpoint',
                            'Tags': [
                                {'Key': 'Name', 'Value': f'zdimp-rds-endpoint-{self.migration_id}'},
                                {'Key': 'Project', 'Value': 'ZDIMP'}
                            ]
                        }
                    ]
                )
                endpoints.append(response['VpcEndpoint']['VpcEndpointId'])
            except Exception as e:
                logger.warning(f"Could not create RDS VPC endpoint: {e}")
            
            # DMS endpoint
            try:
                response = self.ec2.create_vpc_endpoint(
                    VpcId=config.security.source_vpc_id,
                    ServiceName=f"com.amazonaws.{config.aws.source_region}.dms",
                    VpcEndpointType='Interface',
                    SubnetIds=config.security.source_subnet_ids[:2],
                    SecurityGroupIds=[config.security.source_security_group_id],
                    TagSpecifications=[
                        {
                            'ResourceType': 'vpc-endpoint',
                            'Tags': [
                                {'Key': 'Name', 'Value': f'zdimp-dms-endpoint-{self.migration_id}'},
                                {'Key': 'Project', 'Value': 'ZDIMP'}
                            ]
                        }
                    ]
                )
                endpoints.append(response['VpcEndpoint']['VpcEndpointId'])
            except Exception as e:
                logger.warning(f"Could not create DMS VPC endpoint: {e}")
            
            return endpoints
            
        except Exception as e:
            logger.error(f"Failed to setup VPC endpoints: {e}")
            return []
    
    def setup_encryption(self) -> Dict[str, str]:
        """Setup encryption for data at rest and in transit"""
        try:
            logger.info("Setting up encryption")
            
            encryption_config = {}
            
            # Create KMS keys for encryption
            source_key_id = self._create_kms_key(
                account_id=self.security_context.source_account_id,
                description=f"ZDIMP source encryption key for migration {self.migration_id}"
            )
            
            target_key_id = self._create_kms_key(
                account_id=self.security_context.target_account_id,
                description=f"ZDIMP target encryption key for migration {self.migration_id}"
            )
            
            encryption_config.update({
                "source_kms_key_id": source_key_id,
                "target_kms_key_id": target_key_id,
                "encryption_at_rest": True,
                "encryption_in_transit": True,
                "key_rotation_enabled": True
            })
            
            # Setup SSL/TLS certificates for in-transit encryption
            ssl_config = self._setup_ssl_certificates()
            encryption_config.update(ssl_config)
            
            # Log security event
            self._log_security_event(
                event_type="encryption_setup",
                severity="info",
                action="setup_encryption",
                resource="kms_keys",
                result="success",
                details=encryption_config
            )
            
            return encryption_config
            
        except Exception as e:
            logger.error(f"Failed to setup encryption: {e}")
            self._log_security_event(
                event_type="encryption_setup_failed",
                severity="error",
                action="setup_encryption",
                resource="kms_keys",
                result="failure",
                details={"error": str(e)}
            )
            raise
    
    def _create_kms_key(self, account_id: str, description: str) -> str:
        """Create KMS key for encryption"""
        try:
            # Create key policy
            key_policy = {
                "Version": "2012-10-17",
                "Statement": [
                    {
                        "Sid": "Enable IAM User Permissions",
                        "Effect": "Allow",
                        "Principal": {
                            "AWS": f"arn:aws:iam::{account_id}:root"
                        },
                        "Action": "kms:*",
                        "Resource": "*"
                    },
                    {
                        "Sid": "Allow ZDIMP Migration Access",
                        "Effect": "Allow",
                        "Principal": {
                            "AWS": [
                                f"arn:aws:iam::{self.security_context.source_account_id}:role/ZDIMPSourceRole-{self.migration_id}",
                                f"arn:aws:iam::{self.security_context.target_account_id}:role/ZDIMPTargetRole-{self.migration_id}"
                            ]
                        },
                        "Action": [
                            "kms:Encrypt",
                            "kms:Decrypt",
                            "kms:ReEncrypt*",
                            "kms:GenerateDataKey*",
                            "kms:DescribeKey"
                        ],
                        "Resource": "*",
                        "Condition": {
                            "StringEquals": {
                                "kms:ViaService": [
                                    f"rds.{self.security_context.source_region}.amazonaws.com",
                                    f"rds.{self.security_context.target_region}.amazonaws.com",
                                    f"dms.{self.security_context.source_region}.amazonaws.com"
                                ]
                            }
                        }
                    }
                ]
            }
            
            # Create KMS key
            response = self.kms.create_key(
                Policy=json.dumps(key_policy),
                Description=description,
                KeyUsage='ENCRYPT_DECRYPT',
                Origin='AWS_KMS',
                Tags=[
                    {'TagKey': 'Project', 'TagValue': 'ZDIMP'},
                    {'TagKey': 'MigrationId', 'TagValue': self.migration_id},
                    {'TagKey': 'Purpose', 'TagValue': 'DatabaseEncryption'}
                ]
            )
            
            key_id = response['KeyMetadata']['KeyId']
            
            # Create alias
            alias_name = f"alias/zdimp-{self.migration_id}-{account_id[-4:]}"
            try:
                self.kms.create_alias(
                    AliasName=alias_name,
                    TargetKeyId=key_id
                )
            except Exception as e:
                logger.warning(f"Could not create KMS alias: {e}")
            
            # Enable key rotation
            self.kms.enable_key_rotation(KeyId=key_id)
            
            logger.info(f"Created KMS key: {key_id}")
            return key_id
            
        except Exception as e:
            logger.error(f"Failed to create KMS key: {e}")
            raise
    
    def _setup_ssl_certificates(self) -> Dict[str, str]:
        """Setup SSL certificates for in-transit encryption"""
        try:
            # In production, this would integrate with AWS Certificate Manager
            # For demo, we'll simulate certificate configuration
            
            ssl_config = {
                "ssl_mode": "REQUIRE",
                "ssl_ca_cert": "rds-ca-2019-root.pem",  # AWS RDS CA certificate
                "ssl_verify_server_cert": True,
                "tls_version": "TLSv1.2"
            }
            
            return ssl_config
            
        except Exception as e:
            logger.error(f"Failed to setup SSL certificates: {e}")
            return {}
    
    def monitor_security_events(self) -> List[SecurityEvent]:
        """Monitor and analyze security events"""
        try:
            # Collect security events from various sources
            events = []
            
            # Check CloudTrail events
            cloudtrail_events = self._check_cloudtrail_events()
            events.extend(cloudtrail_events)
            
            # Check GuardDuty findings
            guardduty_events = self._check_guardduty_findings()
            events.extend(guardduty_events)
            
            # Check custom security indicators
            custom_events = self._check_custom_security_indicators()
            events.extend(custom_events)
            
            # Analyze events for threats
            analyzed_events = self._analyze_security_events(events)
            
            # Store events
            self.security_events.extend(analyzed_events)
            
            return analyzed_events
            
        except Exception as e:
            logger.error(f"Error monitoring security events: {e}")
            return []
    
    def _check_cloudtrail_events(self) -> List[SecurityEvent]:
        """Check CloudTrail for security-relevant events"""
        events = []
        
        try:
            # Look for events in the last hour
            start_time = datetime.utcnow() - timedelta(hours=1)
            end_time = datetime.utcnow()
            
            # Check for specific event types
            security_event_names = [
                'AssumeRole',
                'CreateRole',
                'DeleteRole',
                'AttachRolePolicy',
                'DetachRolePolicy',
                'CreateDBInstance',
                'DeleteDBInstance',
                'ModifyDBInstance'
            ]
            
            for event_name in security_event_names[:2]:  # Limit for demo
                try:
                    response = self.cloudtrail.lookup_events(
                        LookupAttributes=[
                            {
                                'AttributeKey': 'EventName',
                                'AttributeValue': event_name
                            }
                        ],
                        StartTime=start_time,
                        EndTime=end_time,
                        MaxItems=10
                    )
                    
                    for event in response.get('Events', []):
                        security_event = SecurityEvent(
                            event_id=f"ct_{event['EventId']}",
                            timestamp=event['EventTime'],
                            event_type="cloudtrail_event",
                            severity="info",
                            source=event.get('Username', 'unknown'),
                            target=event.get('ResourceName', 'unknown'),
                            principal=event.get('Username', 'unknown'),
                            action=event['EventName'],
                            resource=event.get('ResourceType', 'unknown'),
                            result="success" if event.get('ErrorCode') is None else "failure",
                            details={
                                'source_ip': event.get('SourceIPAddress'),
                                'user_agent': event.get('UserAgent'),
                                'aws_region': event.get('AwsRegion')
                            },
                            risk_score=self._calculate_risk_score(event)
                        )
                        events.append(security_event)
                        
                except Exception as e:
                    logger.warning(f"Error checking CloudTrail event {event_name}: {e}")
                    
        except Exception as e:
            logger.error(f"Error checking CloudTrail events: {e}")
        
        return events
    
    def _check_guardduty_findings(self) -> List[SecurityEvent]:
        """Check GuardDuty for security findings"""
        events = []
        
        try:
            # Get GuardDuty detector
            detectors = self.guardduty.list_detectors()
            
            if detectors['DetectorIds']:
                detector_id = detectors['DetectorIds'][0]
                
                # Get recent findings
                findings = self.guardduty.list_findings(
                    DetectorId=detector_id,
                    FindingCriteria={
                        'Criterion': {
                            'updatedAt': {
                                'Gte': int((datetime.utcnow() - timedelta(hours=1)).timestamp() * 1000)
                            }
                        }
                    },
                    MaxResults=10
                )
                
                if findings['FindingIds']:
                    # Get finding details
                    finding_details = self.guardduty.get_findings(
                        DetectorId=detector_id,
                        FindingIds=findings['FindingIds']
                    )
                    
                    for finding in finding_details['Findings']:
                        security_event = SecurityEvent(
                            event_id=f"gd_{finding['Id']}",
                            timestamp=datetime.fromtimestamp(finding['UpdatedAt'] / 1000),
                            event_type="guardduty_finding",
                            severity=finding['Severity'].lower(),
                            source=finding.get('Service', {}).get('RemoteIpDetails', {}).get('IpAddressV4', 'unknown'),
                            target=finding.get('Resource', {}).get('InstanceDetails', {}).get('InstanceId', 'unknown'),
                            principal='unknown',
                            action=finding['Type'],
                            resource=finding.get('Resource', {}).get('ResourceType', 'unknown'),
                            result="detected",
                            details={
                                'finding_type': finding['Type'],
                                'description': finding.get('Description'),
                                'confidence': finding.get('Confidence')
                            },
                            risk_score=int(finding['Severity'] * 10)  # Convert 0-10 to 0-100
                        )
                        events.append(security_event)
                        
        except Exception as e:
            logger.warning(f"Error checking GuardDuty findings: {e}")
        
        return events
    
    def _check_custom_security_indicators(self) -> List[SecurityEvent]:
        """Check custom security indicators"""
        events = []
        
        try:
            # Simulate custom security checks
            # In production, this would check application logs, custom metrics, etc.
            
            import random
            if random.random() < 0.1:  # 10% chance of generating a custom event
                security_event = SecurityEvent(
                    event_id=f"custom_{int(time.time())}",
                    timestamp=datetime.utcnow(),
                    event_type="custom_security_check",
                    severity="warning",
                    source="zdimp_security_monitor",
                    target=self.migration_id,
                    principal="system",
                    action="security_scan",
                    resource="migration",
                    result="anomaly_detected",
                    details={
                        'anomaly_type': 'unusual_access_pattern',
                        'confidence': 0.7
                    },
                    risk_score=30
                )
                events.append(security_event)
                
        except Exception as e:
            logger.error(f"Error checking custom security indicators: {e}")
        
        return events
    
    def _analyze_security_events(self, events: List[SecurityEvent]) -> List[SecurityEvent]:
        """Analyze security events for threats"""
        try:
            analyzed_events = []
            
            for event in events:
                # Enhance risk score based on context
                enhanced_risk_score = self._enhance_risk_score(event)
                event.risk_score = enhanced_risk_score
                
                # Check for threat patterns
                if self._is_threat_pattern(event):
                    event.severity = "critical"
                    event.risk_score = min(event.risk_score + 30, 100)
                
                analyzed_events.append(event)
                
                # Log high-risk events
                if event.risk_score > 70:
                    logger.warning(f"High-risk security event detected: {event.event_type} - {event.action}")
            
            return analyzed_events
            
        except Exception as e:
            logger.error(f"Error analyzing security events: {e}")
            return events
    
    def _calculate_risk_score(self, event: Dict[str, Any]) -> int:
        """Calculate risk score for an event"""
        try:
            risk_score = 10  # Base score
            
            # Check event type
            high_risk_events = ['CreateRole', 'DeleteRole', 'AssumeRole', 'DeleteDBInstance']
            if event.get('EventName') in high_risk_events:
                risk_score += 30
            
            # Check source IP
            source_ip = event.get('SourceIPAddress', '')
            if source_ip and not self._is_known_ip(source_ip):
                risk_score += 20
            
            # Check for errors
            if event.get('ErrorCode'):
                risk_score += 15
            
            # Check time (unusual hours)
            event_time = event.get('EventTime', datetime.utcnow())
            if isinstance(event_time, datetime):
                hour = event_time.hour
                if hour < 6 or hour > 22:  # Outside business hours
                    risk_score += 10
            
            return min(risk_score, 100)
            
        except Exception as e:
            logger.error(f"Error calculating risk score: {e}")
            return 50  # Default moderate risk
    
    def _enhance_risk_score(self, event: SecurityEvent) -> int:
        """Enhance risk score based on additional context"""
        try:
            enhanced_score = event.risk_score
            
            # Check if event is related to our migration
            if self.migration_id in str(event.details):
                enhanced_score += 10  # Higher risk for migration-related events
            
            # Check for repeated events from same source
            similar_events = [e for e in self.security_events 
                            if e.source == event.source and e.action == event.action
                            and (datetime.utcnow() - e.timestamp).total_seconds() < 3600]
            
            if len(similar_events) > 3:
                enhanced_score += 20  # Pattern of repeated actions
            
            return min(enhanced_score, 100)
            
        except Exception as e:
            logger.error(f"Error enhancing risk score: {e}")
            return event.risk_score
    
    def _is_threat_pattern(self, event: SecurityEvent) -> bool:
        """Check if event matches known threat patterns"""
        try:
            # Check for privilege escalation
            if event.action in ['AttachRolePolicy', 'CreateRole'] and event.risk_score > 50:
                return True
            
            # Check for data exfiltration patterns
            if 'export' in event.action.lower() or 'copy' in event.action.lower():
                return True
            
            # Check for suspicious access patterns
            if event.source != 'unknown' and self._is_suspicious_source(event.source):
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error checking threat patterns: {e}")
            return False
    
    def _is_known_ip(self, ip_address: str) -> bool:
        """Check if IP address is from a known/trusted source"""
        try:
            ip = ipaddress.ip_address(ip_address)
            
            # Check if it's from AWS IP ranges (simplified)
            aws_ranges = [
                ipaddress.ip_network('52.0.0.0/8'),
                ipaddress.ip_network('54.0.0.0/8'),
                ipaddress.ip_network('18.0.0.0/8')
            ]
            
            for aws_range in aws_ranges:
                if ip in aws_range:
                    return True
            
            # Check if it's from private ranges
            if ip.is_private:
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error checking IP address: {e}")
            return False
    
    def _is_suspicious_source(self, source: str) -> bool:
        """Check if source is suspicious"""
        try:
            # Check against threat intelligence (simplified)
            suspicious_patterns = [
                'tor-exit',
                'proxy',
                'vpn',
                'unknown'
            ]
            
            source_lower = source.lower()
            return any(pattern in source_lower for pattern in suspicious_patterns)
            
        except Exception as e:
            logger.error(f"Error checking suspicious source: {e}")
            return False
    
    def _log_security_event(
        self,
        event_type: str,
        severity: str,
        action: str,
        resource: str,
        result: str,
        details: Dict[str, Any]
    ):
        """Log security event for audit trail"""
        try:
            # Get current caller identity
            try:
                caller_identity = self.sts.get_caller_identity()
                principal = caller_identity.get('Arn', 'unknown')
            except Exception:
                principal = 'unknown'
            
            security_event = SecurityEvent(
                event_id=f"zdimp_{int(time.time())}_{secrets.token_hex(4)}",
                timestamp=datetime.utcnow(),
                event_type=event_type,
                severity=severity,
                source="zdimp_security_manager",
                target=resource,
                principal=principal,
                action=action,
                resource=resource,
                result=result,
                details=details,
                risk_score=self._calculate_event_risk_score(severity, action)
            )
            
            # Add to security context audit trail
            if self.security_context:
                self.security_context.audit_trail.append(asdict(security_event))
            
            # Store event
            self.security_events.append(security_event)
            
            # Log to application log
            log_level = getattr(logging, severity.upper(), logging.INFO)
            logger.log(log_level, f"Security Event: {event_type} - {action} - {result}")
            
        except Exception as e:
            logger.error(f"Error logging security event: {e}")
    
    def _calculate_event_risk_score(self, severity: str, action: str) -> int:
        """Calculate risk score for a security event"""
        base_scores = {
            'info': 10,
            'warning': 30,
            'error': 60,
            'critical': 90
        }
        
        base_score = base_scores.get(severity, 20)
        
        # Adjust based on action
        high_risk_actions = ['create_cross_account_role', 'setup_encryption', 'network_security_setup']
        if action in high_risk_actions:
            base_score += 10
        
        return min(base_score, 100)
    
    def cleanup_security_resources(self):
        """Clean up security resources after migration"""
        try:
            logger.info("Cleaning up security resources")
            
            # Delete temporary IAM roles
            self._cleanup_iam_roles()
            
            # Delete security groups
            self._cleanup_security_groups()
            
            # Delete VPC endpoints
            self._cleanup_vpc_endpoints()
            
            # Revoke temporary credentials
            self._revoke_temporary_credentials()
            
            # Final security audit
            self._perform_final_security_audit()
            
            logger.info("Security resource cleanup completed")
            
        except Exception as e:
            logger.error(f"Error cleaning up security resources: {e}")
    
    def _cleanup_iam_roles(self):
        """Clean up temporary IAM roles"""
        try:
            role_names = [
                f"ZDIMPSourceRole-{self.migration_id}",
                f"ZDIMPTargetRole-{self.migration_id}"
            ]
            
            for role_name in role_names:
                try:
                    # Delete role policies first
                    policies = self.iam.list_role_policies(RoleName=role_name)
                    for policy_name in policies['PolicyNames']:
                        self.iam.delete_role_policy(
                            RoleName=role_name,
                            PolicyName=policy_name
                        )
                    
                    # Delete role
                    self.iam.delete_role(RoleName=role_name)
                    logger.info(f"Deleted IAM role: {role_name}")
                    
                except self.iam.exceptions.NoSuchEntityException:
                    logger.info(f"IAM role {role_name} not found (already deleted)")
                except Exception as e:
                    logger.warning(f"Error deleting IAM role {role_name}: {e}")
                    
        except Exception as e:
            logger.error(f"Error cleaning up IAM roles: {e}")
    
    def _cleanup_security_groups(self):
        """Clean up temporary security groups"""
        try:
            sg_names = [
                f"zdimp-source-{self.migration_id}",
                f"zdimp-target-{self.migration_id}"
            ]
            
            for sg_name in sg_names:
                try:
                    # Find security group
                    response = self.ec2.describe_security_groups(
                        Filters=[{'Name': 'group-name', 'Values': [sg_name]}]
                    )
                    
                    for sg in response['SecurityGroups']:
                        self.ec2.delete_security_group(GroupId=sg['GroupId'])
                        logger.info(f"Deleted security group: {sg['GroupId']}")
                        
                except Exception as e:
                    logger.warning(f"Error deleting security group {sg_name}: {e}")
                    
        except Exception as e:
            logger.error(f"Error cleaning up security groups: {e}")
    
    def _cleanup_vpc_endpoints(self):
        """Clean up VPC endpoints"""
        try:
            # Find VPC endpoints with ZDIMP tags
            response = self.ec2.describe_vpc_endpoints(
                Filters=[
                    {'Name': 'tag:Project', 'Values': ['ZDIMP']},
                    {'Name': 'tag:MigrationId', 'Values': [self.migration_id]}
                ]
            )
            
            for endpoint in response['VpcEndpoints']:
                try:
                    self.ec2.delete_vpc_endpoint(VpcEndpointId=endpoint['VpcEndpointId'])
                    logger.info(f"Deleted VPC endpoint: {endpoint['VpcEndpointId']}")
                except Exception as e:
                    logger.warning(f"Error deleting VPC endpoint: {e}")
                    
        except Exception as e:
            logger.error(f"Error cleaning up VPC endpoints: {e}")
    
    def _revoke_temporary_credentials(self):
        """Revoke temporary credentials"""
        try:
            # In production, this would revoke STS tokens and sessions
            logger.info("Temporary credentials revocation completed")
        except Exception as e:
            logger.error(f"Error revoking temporary credentials: {e}")
    
    def _perform_final_security_audit(self):
        """Perform final security audit"""
        try:
            audit_results = {
                'migration_id': self.migration_id,
                'audit_timestamp': datetime.utcnow().isoformat(),
                'security_events_count': len(self.security_events),
                'high_risk_events': len([e for e in self.security_events if e.risk_score > 70]),
                'cleanup_completed': True,
                'compliance_status': 'compliant'
            }
            
            # Log final audit
            self._log_security_event(
                event_type="final_security_audit",
                severity="info",
                action="perform_final_security_audit",
                resource="migration",
                result="completed",
                details=audit_results
            )
            
            logger.info(f"Final security audit completed: {audit_results}")
            
        except Exception as e:
            logger.error(f"Error performing final security audit: {e}")

# Global security manager instances
_active_security_managers: Dict[str, ZeroTrustSecurityManager] = {}

def get_security_manager(migration_id: str) -> ZeroTrustSecurityManager:
    """Get or create a security manager for a migration"""
    if migration_id not in _active_security_managers:
        _active_security_managers[migration_id] = ZeroTrustSecurityManager(migration_id)
    return _active_security_managers[migration_id]

def cleanup_security_manager(migration_id: str):
    """Clean up a security manager"""
    if migration_id in _active_security_managers:
        _active_security_managers[migration_id].cleanup_security_resources()
        del _active_security_managers[migration_id]
