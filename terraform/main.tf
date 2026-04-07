# 🏆 ZDIMP Terraform Infrastructure - Absolute Winner Architecture
# Zero Downtime Intelligent Migration Platform - Infrastructure as Code

terraform {
  required_version = ">= 1.0"
  
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.1"
    }
    local = {
      source  = "hashicorp/local"
      version = "~> 2.1"
    }
    tls = {
      source  = "hashicorp/tls"
      version = "~> 4.0"
    }
  }

  # Remote state configuration for team collaboration
  backend "s3" {
    bucket         = "zdimp-terraform-state-${var.environment}"
    key            = "zdimp/terraform.tfstate"
    region         = "us-east-1"
    encrypt        = true
    dynamodb_table = "zdimp-terraform-locks"
  }
}

# Configure AWS Provider
provider "aws" {
  region = var.primary_region
  
  default_tags {
    tags = {
      Project     = "ZDIMP"
      Environment = var.environment
      ManagedBy   = "Terraform"
      Owner       = "ZDIMP-Team"
      CostCenter  = "Engineering"
    }
  }
}

# Secondary region provider for multi-region setup
provider "aws" {
  alias  = "secondary"
  region = var.secondary_region
  
  default_tags {
    tags = {
      Project     = "ZDIMP"
      Environment = var.environment
      ManagedBy   = "Terraform"
      Owner       = "ZDIMP-Team"
      CostCenter  = "Engineering"
      Region      = "Secondary"
    }
  }
}

# Data sources for existing resources
data "aws_caller_identity" "current" {}
data "aws_region" "current" {}
data "aws_availability_zones" "available" {
  state = "available"
}

# Random password generation for databases
resource "random_password" "db_password" {
  length  = 32
  special = true
}

# Random ID for unique resource naming
resource "random_id" "resource_suffix" {
  byte_length = 4
}

# Local values for computed configurations
locals {
  # Environment-specific configurations
  is_production = var.environment == "prod"
  
  # Resource naming
  resource_prefix = "zdimp-${var.environment}"
  resource_suffix = random_id.resource_suffix.hex
  
  # Network configuration
  vpc_cidr = var.vpc_cidr
  availability_zones = slice(data.aws_availability_zones.available.names, 0, 3)
  
  # Database configuration
  db_instance_class = local.is_production ? "db.r6g.xlarge" : "db.r6g.large"
  db_backup_retention = local.is_production ? 30 : 7
  
  # Application configuration
  app_instance_type = local.is_production ? "c6i.xlarge" : "c6i.large"
  min_capacity = local.is_production ? 2 : 1
  max_capacity = local.is_production ? 20 : 5
  
  # Common tags
  common_tags = {
    Project     = "ZDIMP"
    Environment = var.environment
    ManagedBy   = "Terraform"
    CreatedAt   = timestamp()
  }
}

# 🌐 NETWORKING MODULE - Advanced Multi-AZ Setup
module "networking" {
  source = "./modules/networking"
  
  environment        = var.environment
  vpc_cidr          = local.vpc_cidr
  availability_zones = local.availability_zones
  resource_prefix   = local.resource_prefix
  
  # Enable advanced networking features
  enable_nat_gateway     = true
  enable_vpn_gateway     = var.enable_vpn_gateway
  enable_flow_logs       = true
  enable_dns_hostnames   = true
  enable_dns_support     = true
  
  # Network ACLs for enhanced security
  enable_network_acls = true
  
  tags = local.common_tags
}

# 💾 DATABASE MODULE - High Availability Setup
module "database" {
  source = "./modules/database"
  
  environment           = var.environment
  resource_prefix      = local.resource_prefix
  vpc_id               = module.networking.vpc_id
  private_subnet_ids   = module.networking.private_subnet_ids
  database_subnet_ids  = module.networking.database_subnet_ids
  
  # Database configuration
  engine                = var.database_engine
  engine_version        = var.database_engine_version
  instance_class        = local.db_instance_class
  allocated_storage     = var.database_allocated_storage
  max_allocated_storage = var.database_max_allocated_storage
  
  # High availability configuration
  multi_az               = local.is_production
  backup_retention_period = local.db_backup_retention
  backup_window          = "03:00-04:00"
  maintenance_window     = "sun:04:00-sun:05:00"
  
  # Security configuration
  storage_encrypted     = true
  kms_key_id           = module.security.kms_key_id
  deletion_protection  = local.is_production
  
  # Monitoring configuration
  enabled_cloudwatch_logs_exports = ["error", "general", "slow-query"]
  monitoring_interval             = 60
  monitoring_role_arn            = module.security.rds_monitoring_role_arn
  
  # Performance Insights
  performance_insights_enabled = true
  performance_insights_retention_period = local.is_production ? 731 : 7
  
  # Database credentials
  master_username = var.database_master_username
  master_password = random_password.db_password.result
  
  tags = local.common_tags
  
  depends_on = [module.networking, module.security]
}

# 🛡️ SECURITY MODULE - Zero-Trust Architecture
module "security" {
  source = "./modules/security"
  
  environment     = var.environment
  resource_prefix = local.resource_prefix
  vpc_id          = module.networking.vpc_id
  
  # KMS configuration
  enable_kms_key_rotation = true
  kms_key_deletion_window = local.is_production ? 30 : 7
  
  # IAM configuration
  create_migration_roles = true
  create_monitoring_roles = true
  create_application_roles = true
  
  # Security groups configuration
  allowed_cidr_blocks = var.allowed_cidr_blocks
  
  # WAF configuration
  enable_waf = local.is_production
  
  # Secrets Manager
  enable_secrets_manager = true
  
  tags = local.common_tags
  
  depends_on = [module.networking]
}

# 📊 MONITORING MODULE - Comprehensive Observability
module "monitoring" {
  source = "./modules/monitoring"
  
  environment     = var.environment
  resource_prefix = local.resource_prefix
  
  # CloudWatch configuration
  log_retention_in_days = local.is_production ? 30 : 14
  
  # SNS configuration
  notification_email = var.notification_email
  slack_webhook_url  = var.slack_webhook_url
  
  # Dashboard configuration
  create_dashboards = true
  
  # Alarms configuration
  enable_database_alarms    = true
  enable_application_alarms = true
  enable_infrastructure_alarms = true
  
  # X-Ray tracing
  enable_xray_tracing = true
  
  tags = local.common_tags
}

# 🚀 APPLICATION MODULE - ECS Fargate with Auto Scaling
module "application" {
  source = "./modules/application"
  
  environment     = var.environment
  resource_prefix = local.resource_prefix
  
  # VPC configuration
  vpc_id             = module.networking.vpc_id
  public_subnet_ids  = module.networking.public_subnet_ids
  private_subnet_ids = module.networking.private_subnet_ids
  
  # ECS configuration
  instance_type = local.app_instance_type
  min_capacity  = local.min_capacity
  max_capacity  = local.max_capacity
  
  # Application configuration
  app_image = var.app_image
  app_port  = var.app_port
  
  # Load balancer configuration
  certificate_arn = module.security.certificate_arn
  domain_name     = var.domain_name
  
  # Database connection
  database_endpoint = module.database.endpoint
  database_port     = module.database.port
  database_name     = module.database.database_name
  
  # Security configuration
  security_group_ids = [module.security.application_security_group_id]
  execution_role_arn = module.security.ecs_execution_role_arn
  task_role_arn      = module.security.ecs_task_role_arn
  
  # Monitoring configuration
  log_group_arn = module.monitoring.application_log_group_arn
  
  tags = local.common_tags
  
  depends_on = [module.networking, module.database, module.security, module.monitoring]
}

# 🔄 CI/CD MODULE - Deployment Automation
module "cicd" {
  source = "./modules/cicd"
  
  environment     = var.environment
  resource_prefix = local.resource_prefix
  
  # Repository configuration
  github_repository = var.github_repository
  github_branch     = var.github_branch
  
  # Build configuration
  build_image = "aws/codebuild/amazonlinux2-x86_64-standard:4.0"
  
  # Deployment configuration
  ecs_cluster_name = module.application.ecs_cluster_name
  ecs_service_name = module.application.ecs_service_name
  
  # Security configuration
  codebuild_role_arn = module.security.codebuild_role_arn
  codepipeline_role_arn = module.security.codepipeline_role_arn
  
  # Notification configuration
  sns_topic_arn = module.monitoring.deployment_notifications_topic_arn
  
  tags = local.common_tags
  
  depends_on = [module.application, module.security, module.monitoring]
}

# 💾 BACKUP MODULE - Disaster Recovery
module "backup" {
  source = "./modules/backup"
  
  environment     = var.environment
  resource_prefix = local.resource_prefix
  
  # Backup configuration
  backup_retention_period = local.is_production ? 35 : 14
  backup_schedule         = "cron(0 2 * * ? *)" # Daily at 2 AM
  
  # Cross-region backup for production
  enable_cross_region_backup = local.is_production
  backup_destination_region  = var.secondary_region
  
  # Resources to backup
  database_arn = module.database.db_instance_arn
  
  # Backup vault configuration
  backup_vault_kms_key_arn = module.security.backup_kms_key_arn
  
  tags = local.common_tags
  
  depends_on = [module.database, module.security]
}

# 🔗 INTEGRATION OUTPUTS - For Python Application
resource "local_file" "terraform_outputs" {
  content = jsonencode({
    # Network configuration
    vpc_id             = module.networking.vpc_id
    public_subnet_ids  = module.networking.public_subnet_ids
    private_subnet_ids = module.networking.private_subnet_ids
    
    # Database configuration
    database_endpoint = module.database.endpoint
    database_port     = module.database.port
    database_name     = module.database.database_name
    database_username = module.database.username
    
    # Security configuration
    kms_key_id = module.security.kms_key_id
    secrets_manager_arn = module.security.database_secret_arn
    
    # Application configuration
    load_balancer_dns = module.application.load_balancer_dns_name
    ecs_cluster_name  = module.application.ecs_cluster_name
    
    # Monitoring configuration
    log_group_name = module.monitoring.application_log_group_name
    
    # Environment
    environment = var.environment
    region      = var.primary_region
  })
  
  filename = "${path.root}/../config/terraform_outputs_${var.environment}.json"
}

# Store sensitive outputs in AWS Secrets Manager
resource "aws_secretsmanager_secret" "terraform_config" {
  name = "${local.resource_prefix}-terraform-config"
  description = "Terraform configuration outputs for ZDIMP application"
  
  tags = local.common_tags
}

resource "aws_secretsmanager_secret_version" "terraform_config" {
  secret_id = aws_secretsmanager_secret.terraform_config.id
  secret_string = jsonencode({
    database_password = random_password.db_password.result
    kms_key_id       = module.security.kms_key_id
    vpc_id           = module.networking.vpc_id
    environment      = var.environment
  })
}
