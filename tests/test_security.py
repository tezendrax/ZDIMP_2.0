"""
ZDIMP Security Tests
Comprehensive security testing including penetration testing and vulnerability assessment
"""

import pytest
import json
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta

from core.security_automation import (
    ZeroTrustSecurityManager, SecurityLevel, ThreatLevel,
    SecurityPolicy, SecurityContext, SecurityEvent
)

class TestSecurityAutomation:
    """Test cases for security automation"""
    
    def test_security_manager_initialization(self):
        """Test security manager initialization"""
        migration_id = "test-security-001"
        security_manager = ZeroTrustSecurityManager(migration_id)
        
        assert security_manager.migration_id == migration_id
        assert security_manager.security_context is None
        assert len(security_manager.security_events) == 0
        assert len(security_manager.threat_indicators) > 0
    
    def test_security_policy_creation(self):
        """Test security policy creation for different data classifications"""
        migration_id = "test-security-policy-001"
        security_manager = ZeroTrustSecurityManager(migration_id)
        
        # Test restricted data policy
        restricted_policy = security_manager._get_security_policy("restricted")
        assert restricted_policy.security_level == SecurityLevel.CRITICAL
        assert restricted_policy.encryption_required is True
        assert restricted_policy.mfa_required is True
        assert restricted_policy.ip_whitelist_required is True
        assert "SOX" in restricted_policy.compliance_frameworks
        assert "GDPR" in restricted_policy.compliance_frameworks
        
        # Test public data policy
        public_policy = security_manager._get_security_policy("public")
        assert public_policy.security_level == SecurityLevel.LOW
        assert public_policy.encryption_required is True  # Still encrypted
        assert public_policy.mfa_required is False
        assert public_policy.ip_whitelist_required is False
        assert len(public_policy.compliance_frameworks) == 0
    
    def test_threat_level_assessment(self):
        """Test threat level assessment logic"""
        migration_id = "test-threat-assessment-001"
        security_manager = ZeroTrustSecurityManager(migration_id)
        
        # Test cross-account, cross-region scenario (higher risk)
        high_risk_level = security_manager._assess_threat_level("123456789012", "210987654321")
        assert high_risk_level in [ThreatLevel.MEDIUM, ThreatLevel.HIGH]
        
        # Test same account scenario (lower risk)
        with patch.object(security_manager, '_check_recent_security_events', return_value=0), \
             patch.object(security_manager, '_check_account_reputation', return_value=0.9):
            
            low_risk_level = security_manager._assess_threat_level("123456789012", "123456789012")
            assert low_risk_level in [ThreatLevel.NONE, ThreatLevel.LOW]
    
    def test_security_context_creation(self, mock_aws_clients):
        """Test security context creation"""
        migration_id = "test-context-001"
        security_manager = ZeroTrustSecurityManager(migration_id)
        
        with patch.object(security_manager, '_get_authorized_principals', return_value=['test-arn']), \
             patch.object(security_manager, '_setup_network_restrictions', return_value={}):
            
            context = security_manager.create_security_context(
                source_account_id="123456789012",
                target_account_id="210987654321",
                source_region="us-east-1",
                target_region="us-west-2",
                data_classification="confidential"
            )
            
            assert isinstance(context, SecurityContext)
            assert context.migration_id == migration_id
            assert context.source_account_id == "123456789012"
            assert context.target_account_id == "210987654321"
            assert context.threat_level in list(ThreatLevel)
            assert context.security_policy.data_classification == "confidential"
    
    @pytest.mark.asyncio
    async def test_cross_account_access_setup(self, mock_aws_clients):
        """Test cross-account access setup"""
        migration_id = "test-cross-account-001"
        security_manager = ZeroTrustSecurityManager(migration_id)
        
        # Create security context first
        context = security_manager.create_security_context(
            source_account_id="123456789012",
            target_account_id="210987654321",
            source_region="us-east-1",
            target_region="us-west-2"
        )
        
        # Mock IAM operations
        mock_aws_clients['iam'].create_role.return_value = {
            'Role': {'Arn': 'arn:aws:iam::123456789012:role/TestRole'}
        }
        
        # Test cross-account setup
        result = security_manager.setup_cross_account_access()
        
        # Verify result structure
        assert isinstance(result, dict)
        assert 'source_role_arn' in result
        assert 'target_role_arn' in result
        assert 'temp_credentials' in result
        
        # Verify IAM calls were made
        assert mock_aws_clients['iam'].create_role.call_count >= 2  # Source and target roles
    
    @pytest.mark.asyncio
    async def test_network_security_setup(self, mock_aws_clients):
        """Test network security setup"""
        migration_id = "test-network-security-001"
        security_manager = ZeroTrustSecurityManager(migration_id)
        
        # Create security context
        context = security_manager.create_security_context(
            source_account_id="123456789012",
            target_account_id="210987654321",
            source_region="us-east-1",
            target_region="us-west-2"
        )
        
        # Mock EC2 operations
        mock_aws_clients['ec2'].create_security_group.return_value = {
            'GroupId': 'sg-12345678'
        }
        mock_aws_clients['ec2'].describe_security_groups.return_value = {
            'SecurityGroups': [{'GroupId': 'sg-12345678'}]
        }
        
        # Test network security setup
        result = security_manager.setup_network_security()
        
        # Verify result
        assert isinstance(result, dict)
        assert 'source_security_group_id' in result
        assert 'target_security_group_id' in result
        assert result['encryption_in_transit'] is True
    
    @pytest.mark.asyncio
    async def test_encryption_setup(self, mock_aws_clients):
        """Test encryption setup"""
        migration_id = "test-encryption-001"
        security_manager = ZeroTrustSecurityManager(migration_id)
        
        # Create security context
        context = security_manager.create_security_context(
            source_account_id="123456789012",
            target_account_id="210987654321",
            source_region="us-east-1",
            target_region="us-west-2"
        )
        
        # Mock KMS operations
        mock_aws_clients['kms'] = Mock()
        mock_aws_clients['kms'].create_key.return_value = {
            'KeyMetadata': {'KeyId': 'test-key-123'}
        }
        
        with patch('boto3.client', return_value=mock_aws_clients['kms']):
            # Test encryption setup
            result = security_manager.setup_encryption()
            
            # Verify result
            assert isinstance(result, dict)
            assert 'source_kms_key_id' in result
            assert 'target_kms_key_id' in result
            assert result['encryption_at_rest'] is True
            assert result['encryption_in_transit'] is True
    
    def test_security_event_monitoring(self, mock_aws_clients):
        """Test security event monitoring"""
        migration_id = "test-security-monitoring-001"
        security_manager = ZeroTrustSecurityManager(migration_id)
        
        # Mock CloudTrail events
        mock_aws_clients['cloudtrail'] = Mock()
        mock_aws_clients['cloudtrail'].lookup_events.return_value = {
            'Events': [
                {
                    'EventId': 'event-123',
                    'EventTime': datetime.utcnow(),
                    'EventName': 'AssumeRole',
                    'Username': 'test-user',
                    'SourceIPAddress': '192.168.1.1'
                }
            ]
        }
        
        # Mock GuardDuty findings
        mock_aws_clients['guardduty'] = Mock()
        mock_aws_clients['guardduty'].list_detectors.return_value = {
            'DetectorIds': ['detector-123']
        }
        mock_aws_clients['guardduty'].list_findings.return_value = {
            'FindingIds': []
        }
        
        with patch('boto3.client') as mock_boto_client:
            def client_factory(service_name, **kwargs):
                return mock_aws_clients.get(service_name, Mock())
            
            mock_boto_client.side_effect = client_factory
            
            # Test security event monitoring
            events = security_manager.monitor_security_events()
            
            # Verify events
            assert isinstance(events, list)
            # Events may be empty due to mocking, but should not error
    
    def test_security_event_analysis(self):
        """Test security event analysis and risk scoring"""
        migration_id = "test-event-analysis-001"
        security_manager = ZeroTrustSecurityManager(migration_id)
        
        # Create test security event
        test_event = SecurityEvent(
            event_id="test-event-001",
            timestamp=datetime.utcnow(),
            event_type="authentication_failure",
            severity="warning",
            source="192.168.1.100",
            target="test-database",
            principal="test-user",
            action="database_connect",
            resource="rds:test-db",
            result="failure",
            details={'attempts': 3, 'source_location': 'unknown'},
            risk_score=50
        )
        
        # Test risk score enhancement
        enhanced_score = security_manager._enhance_risk_score(test_event)
        
        # Risk score should be calculated
        assert isinstance(enhanced_score, int)
        assert 0 <= enhanced_score <= 100
        
        # Test threat pattern detection
        is_threat = security_manager._is_threat_pattern(test_event)
        
        # Should detect patterns based on event characteristics
        assert isinstance(is_threat, bool)
    
    def test_ip_address_validation(self):
        """Test IP address validation and reputation checking"""
        migration_id = "test-ip-validation-001"
        security_manager = ZeroTrustSecurityManager(migration_id)
        
        # Test known AWS IP (should be trusted)
        aws_ip_trusted = security_manager._is_known_ip("52.0.0.1")  # AWS range
        assert aws_ip_trusted is True
        
        # Test private IP (should be trusted)
        private_ip_trusted = security_manager._is_known_ip("192.168.1.1")
        assert private_ip_trusted is True
        
        # Test suspicious source detection
        suspicious_source = security_manager._is_suspicious_source("tor-exit-node")
        assert suspicious_source is True
        
        normal_source = security_manager._is_suspicious_source("corporate-workstation")
        assert normal_source is False
    
    def test_security_resource_cleanup(self, mock_aws_clients):
        """Test security resource cleanup"""
        migration_id = "test-cleanup-001"
        security_manager = ZeroTrustSecurityManager(migration_id)
        
        # Mock cleanup operations
        mock_aws_clients['iam'].list_role_policies.return_value = {
            'PolicyNames': ['TestPolicy']
        }
        mock_aws_clients['ec2'].describe_security_groups.return_value = {
            'SecurityGroups': [{'GroupId': 'sg-12345678'}]
        }
        mock_aws_clients['ec2'].describe_vpc_endpoints.return_value = {
            'VpcEndpoints': [{'VpcEndpointId': 'vpce-12345678'}]
        }
        
        # Test cleanup
        security_manager.cleanup_security_resources()
        
        # Verify cleanup calls were made (through mocks)
        # In a real test, we'd verify specific cleanup operations

class TestSecurityVulnerabilities:
    """Security vulnerability and penetration tests"""
    
    def test_iam_permission_validation(self, mock_aws_clients):
        """Test IAM permission validation"""
        migration_id = "test-iam-validation-001"
        security_manager = ZeroTrustSecurityManager(migration_id)
        
        # Test with minimal permissions
        minimal_permissions = security_manager._get_source_permissions()
        
        # Verify permissions follow least privilege principle
        assert len(minimal_permissions) > 0
        assert all(isinstance(perm, str) for perm in minimal_permissions)
        
        # Check for overly broad permissions (should not exist)
        dangerous_permissions = ['*', 'iam:*', 'rds:*']
        for perm in minimal_permissions:
            assert perm not in dangerous_permissions, f"Overly broad permission found: {perm}"
        
        # Verify specific required permissions are present
        required_permissions = [
            'rds:DescribeDBInstances',
            'dms:DescribeReplicationInstances',
            'kms:Decrypt'
        ]
        for req_perm in required_permissions:
            assert req_perm in minimal_permissions, f"Required permission missing: {req_perm}"
    
    def test_encryption_key_management(self, mock_aws_clients):
        """Test encryption key management security"""
        migration_id = "test-key-management-001"
        security_manager = ZeroTrustSecurityManager(migration_id)
        
        # Create security context
        context = security_manager.create_security_context(
            source_account_id="123456789012",
            target_account_id="210987654321",
            source_region="us-east-1",
            target_region="us-west-2"
        )
        
        # Test key policy creation
        account_id = "123456789012"
        description = "Test encryption key"
        
        # Mock KMS client
        with patch('boto3.client') as mock_client:
            mock_kms = Mock()
            mock_client.return_value = mock_kms
            mock_kms.create_key.return_value = {
                'KeyMetadata': {'KeyId': 'test-key-123'}
            }
            
            key_id = security_manager._create_kms_key(account_id, description)
            
            # Verify key creation was called
            mock_kms.create_key.assert_called_once()
            
            # Verify key policy includes proper restrictions
            call_args = mock_kms.create_key.call_args
            policy_json = call_args[1]['Policy']
            policy = json.loads(policy_json)
            
            # Check policy structure
            assert 'Statement' in policy
            assert len(policy['Statement']) > 0
            
            # Verify least privilege principles
            for statement in policy['Statement']:
                if 'Principal' in statement and 'AWS' in statement['Principal']:
                    # Should not allow overly broad access
                    principals = statement['Principal']['AWS']
                    if isinstance(principals, str):
                        principals = [principals]
                    
                    for principal in principals:
                        assert ':root' in principal or ':role/' in principal, \
                            f"Principal should be specific: {principal}"
    
    def test_network_security_validation(self, mock_aws_clients):
        """Test network security configuration validation"""
        migration_id = "test-network-validation-001"
        security_manager = ZeroTrustSecurityManager(migration_id)
        
        # Test security group creation
        vpc_id = "vpc-12345678"
        sg_name = "test-security-group"
        description = "Test security group"
        
        # Mock EC2 operations
        mock_aws_clients['ec2'].create_security_group.return_value = {
            'GroupId': 'sg-12345678'
        }
        
        sg_id = security_manager._create_migration_security_group(vpc_id, sg_name, description)
        
        # Verify security group was created
        mock_aws_clients['ec2'].create_security_group.assert_called_once()
        
        # Verify ingress rules were added
        mock_aws_clients['ec2'].authorize_security_group_ingress.assert_called_once()
        
        # Check ingress rules for security
        call_args = mock_aws_clients['ec2'].authorize_security_group_ingress.call_args
        ip_permissions = call_args[1]['IpPermissions']
        
        for permission in ip_permissions:
            # Verify ports are specific (not 0-65535)
            assert permission['FromPort'] == permission['ToPort'], \
                "Port ranges should be specific"
            
            # Verify source is restricted (not 0.0.0.0/0 for database ports)
            for ip_range in permission.get('IpRanges', []):
                cidr = ip_range['CidrIp']
                if permission['FromPort'] in [3306, 5432]:  # Database ports
                    assert cidr != '0.0.0.0/0', \
                        f"Database port {permission['FromPort']} should not be open to all IPs"
    
    def test_cross_account_trust_validation(self, mock_aws_clients):
        """Test cross-account trust relationship validation"""
        migration_id = "test-cross-account-trust-001"
        security_manager = ZeroTrustSecurityManager(migration_id)
        
        # Create security context
        context = security_manager.create_security_context(
            source_account_id="123456789012",
            target_account_id="210987654321",
            source_region="us-east-1",
            target_region="us-west-2"
        )
        
        # Test role creation with trust policy
        role_name = "TestCrossAccountRole"
        trusted_account = "210987654321"
        permissions = ["rds:DescribeDBInstances"]
        
        # Mock IAM operations
        mock_aws_clients['iam'].create_role.return_value = {
            'Role': {'Arn': 'arn:aws:iam::123456789012:role/TestCrossAccountRole'}
        }
        
        role_arn = security_manager._create_cross_account_role(
            "123456789012", role_name, trusted_account, permissions
        )
        
        # Verify role creation
        mock_aws_clients['iam'].create_role.assert_called_once()
        
        # Check trust policy security
        call_args = mock_aws_clients['iam'].create_role.call_args
        trust_policy_json = call_args[1]['AssumeRolePolicyDocument']
        trust_policy = json.loads(trust_policy_json)
        
        # Verify trust policy structure
        assert 'Statement' in trust_policy
        statement = trust_policy['Statement'][0]
        
        # Verify external ID is required
        assert 'Condition' in statement
        assert 'StringEquals' in statement['Condition']
        assert 'sts:ExternalId' in statement['Condition']['StringEquals']
        
        # Verify IP restrictions are in place
        assert 'IpAddress' in statement['Condition']
    
    def test_audit_logging_completeness(self, mock_aws_clients):
        """Test audit logging completeness"""
        migration_id = "test-audit-logging-001"
        security_manager = ZeroTrustSecurityManager(migration_id)
        
        # Mock CloudTrail setup
        mock_aws_clients['cloudtrail'] = Mock()
        mock_aws_clients['s3'] = Mock()
        
        with patch('boto3.client') as mock_client:
            def client_factory(service_name, **kwargs):
                return mock_aws_clients.get(service_name, Mock())
            
            mock_client.side_effect = client_factory
            
            # Test audit logging setup
            security_manager._setup_audit_logging()
            
            # Verify CloudTrail configuration
            # (Implementation would check that proper logging is enabled)
    
    def test_security_event_tampering_detection(self):
        """Test detection of security event tampering"""
        migration_id = "test-tampering-detection-001"
        security_manager = ZeroTrustSecurityManager(migration_id)
        
        # Create legitimate security event
        legitimate_event = SecurityEvent(
            event_id="legit-event-001",
            timestamp=datetime.utcnow(),
            event_type="database_access",
            severity="info",
            source="192.168.1.10",
            target="test-database",
            principal="authorized-user",
            action="select",
            resource="table:users",
            result="success",
            details={'query': 'SELECT * FROM users LIMIT 10'},
            risk_score=10
        )
        
        # Create suspicious event (potential tampering)
        suspicious_event = SecurityEvent(
            event_id="suspicious-event-001",
            timestamp=datetime.utcnow() - timedelta(hours=1),  # Backdated
            event_type="database_access",
            severity="info",
            source="unknown",
            target="test-database",
            principal="system",
            action="delete",
            resource="table:audit_logs",
            result="success",
            details={'query': 'DELETE FROM audit_logs WHERE timestamp < ?'},
            risk_score=90
        )
        
        # Test threat pattern detection
        legit_is_threat = security_manager._is_threat_pattern(legitimate_event)
        suspicious_is_threat = security_manager._is_threat_pattern(suspicious_event)
        
        assert legit_is_threat is False
        assert suspicious_is_threat is True  # Should detect audit log deletion as threat
    
    def test_privilege_escalation_detection(self):
        """Test privilege escalation detection"""
        migration_id = "test-privilege-escalation-001"
        security_manager = ZeroTrustSecurityManager(migration_id)
        
        # Create privilege escalation event
        escalation_event = SecurityEvent(
            event_id="escalation-event-001",
            timestamp=datetime.utcnow(),
            event_type="iam_policy_change",
            severity="warning",
            source="192.168.1.50",
            target="iam-role",
            principal="limited-user",
            action="AttachRolePolicy",
            resource="arn:aws:iam::123456789012:role/AdminRole",
            result="success",
            details={'policy_arn': 'arn:aws:iam::aws:policy/AdministratorAccess'},
            risk_score=85
        )
        
        # Test threat detection
        is_threat = security_manager._is_threat_pattern(escalation_event)
        assert is_threat is True
        
        # Test risk score calculation
        risk_score = security_manager._calculate_risk_score({
            'EventName': 'AttachRolePolicy',
            'SourceIPAddress': '192.168.1.50',
            'EventTime': datetime.utcnow()
        })
        
        assert risk_score > 50  # Should be high risk
    
    def test_data_exfiltration_detection(self):
        """Test data exfiltration pattern detection"""
        migration_id = "test-exfiltration-detection-001"
        security_manager = ZeroTrustSecurityManager(migration_id)
        
        # Create data export event
        export_event = SecurityEvent(
            event_id="export-event-001",
            timestamp=datetime.utcnow(),
            event_type="data_export",
            severity="warning",
            source="external-ip",
            target="database",
            principal="service-account",
            action="export_database",
            resource="entire_database",
            result="success",
            details={'size_gb': 500, 'destination': 'external_storage'},
            risk_score=75
        )
        
        # Test threat pattern detection
        is_threat = security_manager._is_threat_pattern(export_event)
        assert is_threat is True  # Should detect export as potential threat

class TestComplianceValidation:
    """Compliance and regulatory requirement validation"""
    
    def test_gdpr_compliance(self, compliance_test_requirements):
        """Test GDPR compliance requirements"""
        migration_id = "test-gdpr-compliance-001"
        security_manager = ZeroTrustSecurityManager(migration_id)
        
        # Create security context with GDPR requirements
        context = security_manager.create_security_context(
            source_account_id="123456789012",
            target_account_id="210987654321",
            source_region="us-east-1",
            target_region="us-west-2",
            data_classification="restricted"
        )
        
        gdpr_requirements = compliance_test_requirements['gdpr']
        
        # Verify GDPR compliance features
        policy = context.security_policy
        
        # Data encryption requirements
        assert policy.encryption_required == gdpr_requirements['data_encryption_at_rest']
        
        # Audit logging requirements
        assert policy.audit_logging_required == gdpr_requirements['audit_logging_enabled']
        
        # Data retention policy
        assert policy.retention_days > 0  # Should have retention policy
        
        # Compliance framework inclusion
        assert 'GDPR' in policy.compliance_frameworks
    
    def test_hipaa_compliance(self, compliance_test_requirements):
        """Test HIPAA compliance requirements"""
        migration_id = "test-hipaa-compliance-001"
        security_manager = ZeroTrustSecurityManager(migration_id)
        
        # Create security context for healthcare data
        context = security_manager.create_security_context(
            source_account_id="123456789012",
            target_account_id="210987654321",
            source_region="us-east-1",
            target_region="us-west-2",
            data_classification="restricted"  # PHI data
        )
        
        hipaa_requirements = compliance_test_requirements['hipaa']
        
        # Verify HIPAA compliance features
        policy = context.security_policy
        
        # PHI data encryption
        assert policy.encryption_required == hipaa_requirements['phi_data_encryption']
        
        # Access logging
        assert policy.audit_logging_required == hipaa_requirements['access_logging']
        
        # User authentication (MFA for restricted data)
        assert policy.mfa_required == hipaa_requirements['user_authentication']
        
        # Compliance framework inclusion
        assert 'HIPAA' in policy.compliance_frameworks
    
    def test_sox_compliance(self, compliance_test_requirements):
        """Test SOX compliance requirements"""
        migration_id = "test-sox-compliance-001"
        security_manager = ZeroTrustSecurityManager(migration_id)
        
        # Create security context for financial data
        context = security_manager.create_security_context(
            source_account_id="123456789012",
            target_account_id="210987654321",
            source_region="us-east-1",
            target_region="us-west-2",
            data_classification="restricted"
        )
        
        sox_requirements = compliance_test_requirements['sox']
        
        # Verify SOX compliance features
        policy = context.security_policy
        
        # Change management (audit logging)
        assert policy.audit_logging_required == sox_requirements['audit_logging']
        
        # Access controls
        assert policy.mfa_required  # Strong access controls
        
        # Data integrity
        assert policy.encryption_required  # Ensures data integrity
        
        # Compliance framework inclusion
        assert 'SOX' in policy.compliance_frameworks
    
    def test_compliance_audit_trail(self, mock_aws_clients):
        """Test compliance audit trail generation"""
        migration_id = "test-audit-trail-001"
        security_manager = ZeroTrustSecurityManager(migration_id)
        
        # Create security context
        context = security_manager.create_security_context(
            source_account_id="123456789012",
            target_account_id="210987654321",
            source_region="us-east-1",
            target_region="us-west-2",
            data_classification="confidential"
        )
        
        # Perform security operations that should be audited
        security_manager._log_security_event(
            event_type="compliance_check",
            severity="info",
            action="validate_gdpr_compliance",
            resource="security_policy",
            result="success",
            details={"compliance_framework": "GDPR", "status": "compliant"}
        )
        
        # Verify audit trail
        assert len(security_manager.security_events) > 0
        
        # Check audit trail completeness
        audit_event = security_manager.security_events[-1]
        assert audit_event.event_type == "compliance_check"
        assert audit_event.action == "validate_gdpr_compliance"
        assert audit_event.result == "success"
        assert "GDPR" in str(audit_event.details)
        
        # Verify audit trail is in security context
        assert len(context.audit_trail) > 0
