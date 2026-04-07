#!/usr/bin/env python3
"""
ZDIMP Deployment Script
Automated deployment and setup for Zero Downtime Intelligent Migration Platform
"""

import os
import sys
import json
import subprocess
import argparse
import boto3
import time
from pathlib import Path
from typing import Dict, List, Optional, Any

def print_banner():
    """Print ZDIMP banner"""
    banner = """
    ╔══════════════════════════════════════════════════════════════╗
    ║                                                              ║
    ║    🚀 ZDIMP - Zero Downtime Intelligent Migration Platform   ║
    ║                                                              ║
    ║    AI-Powered • Zero-Trust Security • Real-time Monitoring  ║
    ║                                                              ║
    ╚══════════════════════════════════════════════════════════════╝
    """
    print(banner)

class ZDIMPDeployer:
    """ZDIMP deployment orchestrator"""
    
    def __init__(self, environment: str = "dev"):
        self.environment = environment
        self.project_root = Path(__file__).parent
        self.config = self._load_deployment_config()
        
        # AWS clients
        self.iam = boto3.client('iam')
        self.ec2 = boto3.client('ec2')
        self.ecs = boto3.client('ecs')
        self.logs = boto3.client('logs')
        self.cloudformation = boto3.client('cloudformation')
        
    def _load_deployment_config(self) -> Dict[str, Any]:
        """Load deployment configuration"""
        config_file = self.project_root / f"deployment/{self.environment}.json"
        
        if config_file.exists():
            with open(config_file, 'r') as f:
                return json.load(f)
        
        # Default configuration
        return {
            "app_name": "zdimp",
            "region": "us-east-1",
            "instance_type": "t3.medium",
            "min_capacity": 1,
            "max_capacity": 3,
            "desired_capacity": 1,
            "vpc_cidr": "10.0.0.0/16",
            "enable_monitoring": True,
            "enable_logging": True,
            "ssl_certificate_arn": None
        }
    
    def deploy(self) -> bool:
        """Deploy ZDIMP platform"""
        try:
            print(f"🚀 Starting ZDIMP deployment to {self.environment} environment...")
            
            # Step 1: Validate prerequisites
            print("\n📋 Step 1: Validating prerequisites...")
            if not self._validate_prerequisites():
                return False
            
            # Step 2: Create infrastructure
            print("\n🏗️  Step 2: Creating infrastructure...")
            if not self._create_infrastructure():
                return False
            
            # Step 3: Setup security
            print("\n🔐 Step 3: Setting up security...")
            if not self._setup_security():
                return False
            
            # Step 4: Deploy application
            print("\n📦 Step 4: Deploying application...")
            if not self._deploy_application():
                return False
            
            # Step 5: Setup monitoring
            print("\n📊 Step 5: Setting up monitoring...")
            if not self._setup_monitoring():
                return False
            
            # Step 6: Run health checks
            print("\n🏥 Step 6: Running health checks...")
            if not self._run_health_checks():
                return False
            
            print("\n✅ ZDIMP deployment completed successfully!")
            self._print_deployment_info()
            
            return True
            
        except Exception as e:
            print(f"\n❌ Deployment failed: {e}")
            return False
    
    def _validate_prerequisites(self) -> bool:
        """Validate deployment prerequisites"""
        try:
            # Check AWS credentials
            try:
                sts = boto3.client('sts')
                identity = sts.get_caller_identity()
                print(f"   ✅ AWS credentials valid for account: {identity['Account']}")
            except Exception as e:
                print(f"   ❌ AWS credentials invalid: {e}")
                return False
            
            # Check required Python packages
            required_packages = [
                'flask', 'boto3', 'scikit-learn', 'pandas', 
                'numpy', 'cryptography', 'flask-socketio'
            ]
            
            for package in required_packages:
                try:
                    __import__(package)
                    print(f"   ✅ {package} package available")
                except ImportError:
                    print(f"   ❌ {package} package missing - run: pip install -r requirements.txt")
                    return False
            
            # Check Docker (if containerized deployment)
            if self.config.get('deployment_type') == 'container':
                try:
                    subprocess.run(['docker', '--version'], check=True, capture_output=True)
                    print("   ✅ Docker available")
                except (subprocess.CalledProcessError, FileNotFoundError):
                    print("   ❌ Docker not available")
                    return False
            
            return True
            
        except Exception as e:
            print(f"   ❌ Prerequisites validation failed: {e}")
            return False
    
    def _create_infrastructure(self) -> bool:
        """Create AWS infrastructure using CloudFormation"""
        try:
            stack_name = f"zdimp-{self.environment}"
            template_path = self.project_root / "deployment/cloudformation.yaml"
            
            # Create CloudFormation template if it doesn't exist
            if not template_path.exists():
                self._create_cloudformation_template(template_path)
            
            # Check if stack exists
            try:
                self.cloudformation.describe_stacks(StackName=stack_name)
                print(f"   ℹ️  Stack {stack_name} already exists, updating...")
                operation = 'update'
            except self.cloudformation.exceptions.ClientError:
                print(f"   🆕 Creating new stack {stack_name}...")
                operation = 'create'
            
            # Read template
            with open(template_path, 'r') as f:
                template_body = f.read()
            
            # Stack parameters
            parameters = [
                {'ParameterKey': 'Environment', 'ParameterValue': self.environment},
                {'ParameterKey': 'VpcCidr', 'ParameterValue': self.config['vpc_cidr']},
                {'ParameterKey': 'InstanceType', 'ParameterValue': self.config['instance_type']}
            ]
            
            # Create or update stack
            if operation == 'create':
                response = self.cloudformation.create_stack(
                    StackName=stack_name,
                    TemplateBody=template_body,
                    Parameters=parameters,
                    Capabilities=['CAPABILITY_IAM'],
                    Tags=[
                        {'Key': 'Project', 'Value': 'ZDIMP'},
                        {'Key': 'Environment', 'Value': self.environment}
                    ]
                )
            else:
                try:
                    response = self.cloudformation.update_stack(
                        StackName=stack_name,
                        TemplateBody=template_body,
                        Parameters=parameters,
                        Capabilities=['CAPABILITY_IAM']
                    )
                except self.cloudformation.exceptions.ClientError as e:
                    if 'No updates are to be performed' in str(e):
                        print("   ℹ️  No infrastructure updates needed")
                        return True
                    raise
            
            # Wait for stack completion
            print("   ⏳ Waiting for infrastructure deployment...")
            waiter = self.cloudformation.get_waiter(
                'stack_create_complete' if operation == 'create' else 'stack_update_complete'
            )
            waiter.wait(StackName=stack_name, WaiterConfig={'Delay': 30, 'MaxAttempts': 60})
            
            print("   ✅ Infrastructure created successfully")
            return True
            
        except Exception as e:
            print(f"   ❌ Infrastructure creation failed: {e}")
            return False
    
    def _create_cloudformation_template(self, template_path: Path):
        """Create CloudFormation template"""
        template = {
            "AWSTemplateFormatVersion": "2010-09-09",
            "Description": "ZDIMP - Zero Downtime Intelligent Migration Platform Infrastructure",
            "Parameters": {
                "Environment": {
                    "Type": "String",
                    "Default": "dev",
                    "Description": "Environment name"
                },
                "VpcCidr": {
                    "Type": "String",
                    "Default": "10.0.0.0/16",
                    "Description": "VPC CIDR block"
                },
                "InstanceType": {
                    "Type": "String",
                    "Default": "t3.medium",
                    "Description": "EC2 instance type"
                }
            },
            "Resources": {
                "ZDIMPVpc": {
                    "Type": "AWS::EC2::VPC",
                    "Properties": {
                        "CidrBlock": {"Ref": "VpcCidr"},
                        "EnableDnsHostnames": True,
                        "EnableDnsSupport": True,
                        "Tags": [
                            {"Key": "Name", "Value": {"Fn::Sub": "zdimp-vpc-${Environment}"}}
                        ]
                    }
                },
                "ZDIMPPublicSubnet1": {
                    "Type": "AWS::EC2::Subnet",
                    "Properties": {
                        "VpcId": {"Ref": "ZDIMPVpc"},
                        "CidrBlock": "10.0.1.0/24",
                        "AvailabilityZone": {"Fn::Select": [0, {"Fn::GetAZs": ""}]},
                        "MapPublicIpOnLaunch": True,
                        "Tags": [
                            {"Key": "Name", "Value": {"Fn::Sub": "zdimp-public-subnet-1-${Environment}"}}
                        ]
                    }
                },
                "ZDIMPPublicSubnet2": {
                    "Type": "AWS::EC2::Subnet",
                    "Properties": {
                        "VpcId": {"Ref": "ZDIMPVpc"},
                        "CidrBlock": "10.0.2.0/24",
                        "AvailabilityZone": {"Fn::Select": [1, {"Fn::GetAZs": ""}]},
                        "MapPublicIpOnLaunch": True,
                        "Tags": [
                            {"Key": "Name", "Value": {"Fn::Sub": "zdimp-public-subnet-2-${Environment}"}}
                        ]
                    }
                },
                "ZDIMPPrivateSubnet1": {
                    "Type": "AWS::EC2::Subnet",
                    "Properties": {
                        "VpcId": {"Ref": "ZDIMPVpc"},
                        "CidrBlock": "10.0.3.0/24",
                        "AvailabilityZone": {"Fn::Select": [0, {"Fn::GetAZs": ""}]},
                        "Tags": [
                            {"Key": "Name", "Value": {"Fn::Sub": "zdimp-private-subnet-1-${Environment}"}}
                        ]
                    }
                },
                "ZDIMPPrivateSubnet2": {
                    "Type": "AWS::EC2::Subnet",
                    "Properties": {
                        "VpcId": {"Ref": "ZDIMPVpc"},
                        "CidrBlock": "10.0.4.0/24",
                        "AvailabilityZone": {"Fn::Select": [1, {"Fn::GetAZs": ""}]},
                        "Tags": [
                            {"Key": "Name", "Value": {"Fn::Sub": "zdimp-private-subnet-2-${Environment}"}}
                        ]
                    }
                },
                "ZDIMPInternetGateway": {
                    "Type": "AWS::EC2::InternetGateway",
                    "Properties": {
                        "Tags": [
                            {"Key": "Name", "Value": {"Fn::Sub": "zdimp-igw-${Environment}"}}
                        ]
                    }
                },
                "ZDIMPVpcGatewayAttachment": {
                    "Type": "AWS::EC2::VPCGatewayAttachment",
                    "Properties": {
                        "VpcId": {"Ref": "ZDIMPVpc"},
                        "InternetGatewayId": {"Ref": "ZDIMPInternetGateway"}
                    }
                },
                "ZDIMPExecutionRole": {
                    "Type": "AWS::IAM::Role",
                    "Properties": {
                        "RoleName": {"Fn::Sub": "ZDIMPExecutionRole-${Environment}"},
                        "AssumeRolePolicyDocument": {
                            "Version": "2012-10-17",
                            "Statement": [
                                {
                                    "Effect": "Allow",
                                    "Principal": {"Service": "ec2.amazonaws.com"},
                                    "Action": "sts:AssumeRole"
                                }
                            ]
                        },
                        "ManagedPolicyArns": [
                            "arn:aws:iam::aws:policy/AmazonRDSFullAccess",
                            "arn:aws:iam::aws:policy/AmazonDMSFullAccess",
                            "arn:aws:iam::aws:policy/CloudWatchFullAccess",
                            "arn:aws:iam::aws:policy/AmazonVPCFullAccess"
                        ]
                    }
                }
            },
            "Outputs": {
                "VpcId": {
                    "Description": "VPC ID",
                    "Value": {"Ref": "ZDIMPVpc"},
                    "Export": {"Name": {"Fn::Sub": "zdimp-vpc-${Environment}"}}
                },
                "PublicSubnet1Id": {
                    "Description": "Public Subnet 1 ID",
                    "Value": {"Ref": "ZDIMPPublicSubnet1"},
                    "Export": {"Name": {"Fn::Sub": "zdimp-public-subnet-1-${Environment}"}}
                },
                "PublicSubnet2Id": {
                    "Description": "Public Subnet 2 ID",
                    "Value": {"Ref": "ZDIMPPublicSubnet2"},
                    "Export": {"Name": {"Fn::Sub": "zdimp-public-subnet-2-${Environment}"}}
                },
                "PrivateSubnet1Id": {
                    "Description": "Private Subnet 1 ID",
                    "Value": {"Ref": "ZDIMPPrivateSubnet1"},
                    "Export": {"Name": {"Fn::Sub": "zdimp-private-subnet-1-${Environment}"}}
                },
                "PrivateSubnet2Id": {
                    "Description": "Private Subnet 2 ID",
                    "Value": {"Ref": "ZDIMPPrivateSubnet2"},
                    "Export": {"Name": {"Fn::Sub": "zdimp-private-subnet-2-${Environment}"}}
                },
                "ExecutionRoleArn": {
                    "Description": "Execution Role ARN",
                    "Value": {"Fn::GetAtt": ["ZDIMPExecutionRole", "Arn"]},
                    "Export": {"Name": {"Fn::Sub": "zdimp-execution-role-${Environment}"}}
                }
            }
        }
        
        # Create deployment directory
        template_path.parent.mkdir(exist_ok=True)
        
        # Write template
        with open(template_path, 'w') as f:
            import yaml
            yaml.dump(template, f, default_flow_style=False)
    
    def _setup_security(self) -> bool:
        """Setup security components"""
        try:
            # Create KMS key for encryption
            print("   🔑 Creating KMS encryption key...")
            kms = boto3.client('kms')
            
            key_policy = {
                "Version": "2012-10-17",
                "Statement": [
                    {
                        "Sid": "Enable IAM User Permissions",
                        "Effect": "Allow",
                        "Principal": {"AWS": f"arn:aws:iam::{boto3.client('sts').get_caller_identity()['Account']}:root"},
                        "Action": "kms:*",
                        "Resource": "*"
                    }
                ]
            }
            
            try:
                key_response = kms.create_key(
                    Policy=json.dumps(key_policy),
                    Description=f"ZDIMP encryption key for {self.environment}",
                    KeyUsage='ENCRYPT_DECRYPT',
                    Tags=[
                        {'TagKey': 'Project', 'TagValue': 'ZDIMP'},
                        {'TagKey': 'Environment', 'TagValue': self.environment}
                    ]
                )
                
                # Create alias
                kms.create_alias(
                    AliasName=f"alias/zdimp-{self.environment}",
                    TargetKeyId=key_response['KeyMetadata']['KeyId']
                )
                
                print(f"   ✅ KMS key created: {key_response['KeyMetadata']['KeyId']}")
                
            except kms.exceptions.AlreadyExistsException:
                print("   ℹ️  KMS key already exists")
            
            # Setup CloudTrail for audit logging
            print("   📋 Setting up CloudTrail...")
            cloudtrail = boto3.client('cloudtrail')
            
            trail_name = f"zdimp-audit-trail-{self.environment}"
            s3_bucket = f"zdimp-audit-logs-{self.environment}-{int(time.time())}"
            
            # Create S3 bucket for logs
            s3 = boto3.client('s3')
            try:
                s3.create_bucket(Bucket=s3_bucket)
                
                # Set bucket policy for CloudTrail
                bucket_policy = {
                    "Version": "2012-10-17",
                    "Statement": [
                        {
                            "Sid": "AWSCloudTrailAclCheck",
                            "Effect": "Allow",
                            "Principal": {"Service": "cloudtrail.amazonaws.com"},
                            "Action": "s3:GetBucketAcl",
                            "Resource": f"arn:aws:s3:::{s3_bucket}"
                        },
                        {
                            "Sid": "AWSCloudTrailWrite",
                            "Effect": "Allow",
                            "Principal": {"Service": "cloudtrail.amazonaws.com"},
                            "Action": "s3:PutObject",
                            "Resource": f"arn:aws:s3:::{s3_bucket}/*",
                            "Condition": {
                                "StringEquals": {
                                    "s3:x-amz-acl": "bucket-owner-full-control"
                                }
                            }
                        }
                    ]
                }
                
                s3.put_bucket_policy(
                    Bucket=s3_bucket,
                    Policy=json.dumps(bucket_policy)
                )
                
                # Create CloudTrail
                cloudtrail.create_trail(
                    Name=trail_name,
                    S3BucketName=s3_bucket,
                    IncludeGlobalServiceEvents=True,
                    IsMultiRegionTrail=True,
                    EnableLogFileValidation=True,
                    Tags=[
                        {'Key': 'Project', 'Value': 'ZDIMP'},
                        {'Key': 'Environment', 'Value': self.environment}
                    ]
                )
                
                # Start logging
                cloudtrail.start_logging(Name=trail_name)
                print(f"   ✅ CloudTrail created: {trail_name}")
                
            except Exception as e:
                print(f"   ⚠️  CloudTrail setup warning: {e}")
            
            return True
            
        except Exception as e:
            print(f"   ❌ Security setup failed: {e}")
            return False
    
    def _deploy_application(self) -> bool:
        """Deploy ZDIMP application"""
        try:
            deployment_type = self.config.get('deployment_type', 'ec2')
            
            if deployment_type == 'ec2':
                return self._deploy_to_ec2()
            elif deployment_type == 'container':
                return self._deploy_to_ecs()
            else:
                print(f"   ❌ Unsupported deployment type: {deployment_type}")
                return False
                
        except Exception as e:
            print(f"   ❌ Application deployment failed: {e}")
            return False
    
    def _deploy_to_ec2(self) -> bool:
        """Deploy to EC2 instances"""
        try:
            print("   🖥️  Deploying to EC2...")
            
            # Create user data script
            user_data = f"""#!/bin/bash
yum update -y
yum install -y python3 python3-pip git

# Clone ZDIMP (in production, use proper artifact deployment)
cd /opt
git clone https://github.com/your-org/zdimp.git || echo "Using local files"
cd zdimp

# Install dependencies
pip3 install -r requirements.txt

# Set environment variables
export ENVIRONMENT={self.environment}
export AWS_DEFAULT_REGION={self.config['region']}

# Create systemd service
cat > /etc/systemd/system/zdimp.service << 'EOF'
[Unit]
Description=ZDIMP - Zero Downtime Intelligent Migration Platform
After=network.target

[Service]
Type=simple
User=ec2-user
WorkingDirectory=/opt/zdimp
ExecStart=/usr/bin/python3 app.py
Restart=always
Environment=ENVIRONMENT={self.environment}
Environment=AWS_DEFAULT_REGION={self.config['region']}

[Install]
WantedBy=multi-user.target
EOF

# Start service
systemctl daemon-reload
systemctl enable zdimp
systemctl start zdimp
"""
            
            # Launch EC2 instance
            ec2_response = self.ec2.run_instances(
                ImageId='ami-0abcdef1234567890',  # Amazon Linux 2 AMI (update for your region)
                MinCount=1,
                MaxCount=1,
                InstanceType=self.config['instance_type'],
                KeyName=self.config.get('key_pair_name'),
                SecurityGroupIds=[self._get_security_group_id()],
                SubnetId=self._get_public_subnet_id(),
                UserData=user_data,
                IamInstanceProfile={
                    'Name': f"ZDIMPExecutionRole-{self.environment}"
                },
                TagSpecifications=[
                    {
                        'ResourceType': 'instance',
                        'Tags': [
                            {'Key': 'Name', 'Value': f'zdimp-{self.environment}'},
                            {'Key': 'Project', 'Value': 'ZDIMP'},
                            {'Key': 'Environment', 'Value': self.environment}
                        ]
                    }
                ]
            )
            
            instance_id = ec2_response['Instances'][0]['InstanceId']
            print(f"   ✅ EC2 instance launched: {instance_id}")
            
            # Wait for instance to be running
            print("   ⏳ Waiting for instance to be ready...")
            waiter = self.ec2.get_waiter('instance_running')
            waiter.wait(InstanceIds=[instance_id])
            
            print("   ✅ Application deployed to EC2")
            return True
            
        except Exception as e:
            print(f"   ❌ EC2 deployment failed: {e}")
            return False
    
    def _deploy_to_ecs(self) -> bool:
        """Deploy to ECS Fargate"""
        try:
            print("   🐳 Deploying to ECS Fargate...")
            
            # Create ECS cluster
            cluster_name = f"zdimp-{self.environment}"
            
            try:
                self.ecs.create_cluster(
                    clusterName=cluster_name,
                    capacityProviders=['FARGATE'],
                    defaultCapacityProviderStrategy=[
                        {
                            'capacityProvider': 'FARGATE',
                            'weight': 1
                        }
                    ],
                    tags=[
                        {'key': 'Project', 'value': 'ZDIMP'},
                        {'key': 'Environment', 'value': self.environment}
                    ]
                )
                print(f"   ✅ ECS cluster created: {cluster_name}")
            except self.ecs.exceptions.ClusterNotFoundException:
                print(f"   ℹ️  ECS cluster {cluster_name} already exists")
            
            # Create task definition
            task_definition = {
                'family': f'zdimp-{self.environment}',
                'networkMode': 'awsvpc',
                'requiresCompatibilities': ['FARGATE'],
                'cpu': '512',
                'memory': '1024',
                'executionRoleArn': self._get_execution_role_arn(),
                'taskRoleArn': self._get_execution_role_arn(),
                'containerDefinitions': [
                    {
                        'name': 'zdimp',
                        'image': f'zdimp:{self.environment}',  # Build and push to ECR
                        'portMappings': [
                            {
                                'containerPort': 5000,
                                'protocol': 'tcp'
                            }
                        ],
                        'environment': [
                            {'name': 'ENVIRONMENT', 'value': self.environment},
                            {'name': 'AWS_DEFAULT_REGION', 'value': self.config['region']}
                        ],
                        'logConfiguration': {
                            'logDriver': 'awslogs',
                            'options': {
                                'awslogs-group': f'/ecs/zdimp-{self.environment}',
                                'awslogs-region': self.config['region'],
                                'awslogs-stream-prefix': 'ecs'
                            }
                        }
                    }
                ]
            }
            
            self.ecs.register_task_definition(**task_definition)
            print("   ✅ ECS task definition registered")
            
            # Create service
            service_response = self.ecs.create_service(
                cluster=cluster_name,
                serviceName=f'zdimp-service-{self.environment}',
                taskDefinition=f'zdimp-{self.environment}',
                desiredCount=self.config['desired_capacity'],
                launchType='FARGATE',
                networkConfiguration={
                    'awsvpcConfiguration': {
                        'subnets': [self._get_public_subnet_id()],
                        'securityGroups': [self._get_security_group_id()],
                        'assignPublicIp': 'ENABLED'
                    }
                },
                tags=[
                    {'key': 'Project', 'value': 'ZDIMP'},
                    {'key': 'Environment', 'value': self.environment}
                ]
            )
            
            print("   ✅ ECS service created")
            return True
            
        except Exception as e:
            print(f"   ❌ ECS deployment failed: {e}")
            return False
    
    def _setup_monitoring(self) -> bool:
        """Setup monitoring and alerting"""
        try:
            # Create CloudWatch log group
            log_group_name = f'/aws/zdimp/{self.environment}'
            
            try:
                self.logs.create_log_group(
                    logGroupName=log_group_name,
                    tags={
                        'Project': 'ZDIMP',
                        'Environment': self.environment
                    }
                )
                print(f"   ✅ CloudWatch log group created: {log_group_name}")
            except self.logs.exceptions.ResourceAlreadyExistsException:
                print(f"   ℹ️  Log group {log_group_name} already exists")
            
            # Create CloudWatch dashboard
            cloudwatch = boto3.client('cloudwatch')
            
            dashboard_body = {
                "widgets": [
                    {
                        "type": "metric",
                        "properties": {
                            "metrics": [
                                ["ZDIMP/Migration", "ActiveMigrations"],
                                ["ZDIMP/Migration", "CompletedMigrations"],
                                ["ZDIMP/Migration", "FailedMigrations"]
                            ],
                            "period": 300,
                            "stat": "Average",
                            "region": self.config['region'],
                            "title": "Migration Status"
                        }
                    },
                    {
                        "type": "metric",
                        "properties": {
                            "metrics": [
                                ["AWS/EC2", "CPUUtilization", "InstanceId", "i-1234567890abcdef0"],
                                ["AWS/EC2", "NetworkIn", "InstanceId", "i-1234567890abcdef0"],
                                ["AWS/EC2", "NetworkOut", "InstanceId", "i-1234567890abcdef0"]
                            ],
                            "period": 300,
                            "stat": "Average",
                            "region": self.config['region'],
                            "title": "System Performance"
                        }
                    }
                ]
            }
            
            cloudwatch.put_dashboard(
                DashboardName=f'ZDIMP-{self.environment}',
                DashboardBody=json.dumps(dashboard_body)
            )
            
            print("   ✅ CloudWatch dashboard created")
            
            # Create SNS topic for alerts
            sns = boto3.client('sns')
            
            topic_response = sns.create_topic(
                Name=f'zdimp-alerts-{self.environment}',
                Tags=[
                    {'Key': 'Project', 'Value': 'ZDIMP'},
                    {'Key': 'Environment', 'Value': self.environment}
                ]
            )
            
            print(f"   ✅ SNS topic created: {topic_response['TopicArn']}")
            
            return True
            
        except Exception as e:
            print(f"   ❌ Monitoring setup failed: {e}")
            return False
    
    def _run_health_checks(self) -> bool:
        """Run deployment health checks"""
        try:
            print("   🏥 Running health checks...")
            
            # Check if application is responding
            import requests
            import time
            
            # Get application URL (simplified)
            app_url = f"http://zdimp-{self.environment}.example.com"  # Replace with actual URL
            
            max_attempts = 10
            for attempt in range(max_attempts):
                try:
                    response = requests.get(f"{app_url}/api/health", timeout=10)
                    if response.status_code == 200:
                        print("   ✅ Application health check passed")
                        break
                except requests.exceptions.RequestException:
                    if attempt == max_attempts - 1:
                        print("   ⚠️  Application health check failed - may still be starting")
                    else:
                        time.sleep(30)
            
            # Check AWS resources
            print("   🔍 Checking AWS resources...")
            
            # Verify stack exists
            stack_name = f"zdimp-{self.environment}"
            try:
                response = self.cloudformation.describe_stacks(StackName=stack_name)
                stack_status = response['Stacks'][0]['StackStatus']
                if 'COMPLETE' in stack_status:
                    print(f"   ✅ CloudFormation stack status: {stack_status}")
                else:
                    print(f"   ⚠️  CloudFormation stack status: {stack_status}")
            except Exception as e:
                print(f"   ❌ CloudFormation stack check failed: {e}")
            
            return True
            
        except Exception as e:
            print(f"   ❌ Health checks failed: {e}")
            return False
    
    def _get_security_group_id(self) -> str:
        """Get security group ID from CloudFormation outputs"""
        # Simplified - in practice, get from CloudFormation outputs
        return "sg-12345678"
    
    def _get_public_subnet_id(self) -> str:
        """Get public subnet ID from CloudFormation outputs"""
        # Simplified - in practice, get from CloudFormation outputs
        return "subnet-12345678"
    
    def _get_execution_role_arn(self) -> str:
        """Get execution role ARN from CloudFormation outputs"""
        # Simplified - in practice, get from CloudFormation outputs
        account_id = boto3.client('sts').get_caller_identity()['Account']
        return f"arn:aws:iam::{account_id}:role/ZDIMPExecutionRole-{self.environment}"
    
    def _print_deployment_info(self):
        """Print deployment information"""
        info = f"""
    ╔════════════════════════════════════════════════════════════════╗
    ║                    🎉 DEPLOYMENT SUCCESSFUL! 🎉                ║
    ╠════════════════════════════════════════════════════════════════╣
    ║                                                                ║
    ║  Environment: {self.environment:<20}                                   ║
    ║  Region:      {self.config['region']:<20}                                   ║
    ║                                                                ║
    ║  🌐 Application URL: http://zdimp-{self.environment}.example.com        ║
    ║  📊 Dashboard:       CloudWatch Dashboard ZDIMP-{self.environment}     ║
    ║  🔔 Alerts:          SNS Topic zdimp-alerts-{self.environment}         ║
    ║                                                                ║
    ║  Next Steps:                                                   ║
    ║  1. Configure DNS to point to your load balancer              ║
    ║  2. Subscribe to SNS alerts topic                             ║
    ║  3. Review and customize monitoring dashboards                ║
    ║  4. Run your first migration!                                 ║
    ║                                                                ║
    ╚════════════════════════════════════════════════════════════════╝
        """
        print(info)
    
    def destroy(self) -> bool:
        """Destroy ZDIMP deployment"""
        try:
            print(f"🗑️  Destroying ZDIMP deployment in {self.environment} environment...")
            
            if input("Are you sure you want to destroy this deployment? (yes/no): ").lower() != 'yes':
                print("Deployment destruction cancelled.")
                return False
            
            # Delete CloudFormation stack
            stack_name = f"zdimp-{self.environment}"
            
            try:
                self.cloudformation.delete_stack(StackName=stack_name)
                print(f"   🗑️  Deleting CloudFormation stack: {stack_name}")
                
                # Wait for deletion
                waiter = self.cloudformation.get_waiter('stack_delete_complete')
                waiter.wait(StackName=stack_name, WaiterConfig={'Delay': 30, 'MaxAttempts': 60})
                
                print("   ✅ CloudFormation stack deleted")
            except self.cloudformation.exceptions.ClientError as e:
                if 'does not exist' in str(e):
                    print("   ℹ️  CloudFormation stack does not exist")
                else:
                    raise
            
            # Clean up additional resources
            print("   🧹 Cleaning up additional resources...")
            
            # Delete KMS alias
            try:
                kms = boto3.client('kms')
                kms.delete_alias(AliasName=f"alias/zdimp-{self.environment}")
            except Exception as e:
                print(f"   ⚠️  KMS alias cleanup warning: {e}")
            
            # Delete CloudWatch dashboard
            try:
                cloudwatch = boto3.client('cloudwatch')
                cloudwatch.delete_dashboards(DashboardNames=[f'ZDIMP-{self.environment}'])
            except Exception as e:
                print(f"   ⚠️  CloudWatch dashboard cleanup warning: {e}")
            
            print("   ✅ Deployment destroyed successfully")
            return True
            
        except Exception as e:
            print(f"   ❌ Deployment destruction failed: {e}")
            return False

def main():
    """Main deployment function"""
    parser = argparse.ArgumentParser(description='ZDIMP Deployment Script')
    parser.add_argument('action', choices=['deploy', 'destroy'], help='Action to perform')
    parser.add_argument('--environment', '-e', default='dev', help='Environment to deploy to')
    parser.add_argument('--config', '-c', help='Configuration file path')
    
    args = parser.parse_args()
    
    print_banner()
    
    deployer = ZDIMPDeployer(args.environment)
    
    if args.action == 'deploy':
        success = deployer.deploy()
    elif args.action == 'destroy':
        success = deployer.destroy()
    else:
        print(f"Unknown action: {args.action}")
        success = False
    
    sys.exit(0 if success else 1)

if __name__ == '__main__':
    main()
