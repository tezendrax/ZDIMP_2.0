# 🎯 ZDIMP Terraform Outputs - Absolute Winner Integration
# Comprehensive outputs for seamless Python application integration

# ==========================================
# NETWORK OUTPUTS
# ==========================================

output "vpc_id" {
  description = "ID of the VPC"
  value       = module.networking.vpc_id
}

output "vpc_cidr_block" {
  description = "CIDR block of the VPC"
  value       = module.networking.vpc_cidr_block
}

output "public_subnet_ids" {
  description = "IDs of the public subnets"
  value       = module.networking.public_subnet_ids
}

output "private_subnet_ids" {
  description = "IDs of the private subnets"
  value       = module.networking.private_subnet_ids
}

output "database_subnet_ids" {
  description = "IDs of the database subnets"
  value       = module.networking.database_subnet_ids
}

output "internet_gateway_id" {
  description = "ID of the Internet Gateway"
  value       = module.networking.internet_gateway_id
}

output "nat_gateway_ids" {
  description = "IDs of the NAT Gateways"
  value       = module.networking.nat_gateway_ids
}

output "route_table_ids" {
  description = "IDs of the route tables"
  value       = module.networking.route_table_ids
}

# ==========================================
# DATABASE OUTPUTS
# ==========================================

output "database_endpoint" {
  description = "RDS instance endpoint"
  value       = module.database.endpoint
  sensitive   = false
}

output "database_port" {
  description = "RDS instance port"
  value       = module.database.port
}

output "database_name" {
  description = "Database name"
  value       = module.database.database_name
}

output "database_username" {
  description = "Database master username"
  value       = module.database.username
  sensitive   = true
}

output "database_password_secret_arn" {
  description = "ARN of the secret containing database password"
  value       = module.database.password_secret_arn
  sensitive   = true
}

output "database_instance_id" {
  description = "RDS instance ID"
  value       = module.database.db_instance_id
}

output "database_instance_arn" {
  description = "RDS instance ARN"
  value       = module.database.db_instance_arn
}

output "database_security_group_id" {
  description = "Security group ID for database"
  value       = module.database.security_group_id
}

output "database_subnet_group_name" {
  description = "Database subnet group name"
  value       = module.database.subnet_group_name
}

output "database_parameter_group_name" {
  description = "Database parameter group name"
  value       = module.database.parameter_group_name
}

# ==========================================
# SECURITY OUTPUTS
# ==========================================

output "kms_key_id" {
  description = "KMS key ID for encryption"
  value       = module.security.kms_key_id
}

output "kms_key_arn" {
  description = "KMS key ARN for encryption"
  value       = module.security.kms_key_arn
}

output "backup_kms_key_id" {
  description = "KMS key ID for backup encryption"
  value       = module.security.backup_kms_key_id
}

output "application_security_group_id" {
  description = "Security group ID for application"
  value       = module.security.application_security_group_id
}

output "load_balancer_security_group_id" {
  description = "Security group ID for load balancer"
  value       = module.security.load_balancer_security_group_id
}

output "ecs_execution_role_arn" {
  description = "ECS execution role ARN"
  value       = module.security.ecs_execution_role_arn
}

output "ecs_task_role_arn" {
  description = "ECS task role ARN"
  value       = module.security.ecs_task_role_arn
}

output "migration_role_arn" {
  description = "Migration execution role ARN"
  value       = module.security.migration_role_arn
}

output "monitoring_role_arn" {
  description = "Monitoring role ARN"
  value       = module.security.monitoring_role_arn
}

output "certificate_arn" {
  description = "SSL certificate ARN"
  value       = module.security.certificate_arn
}

output "waf_web_acl_arn" {
  description = "WAF Web ACL ARN"
  value       = module.security.waf_web_acl_arn
}

# ==========================================
# APPLICATION OUTPUTS
# ==========================================

output "ecs_cluster_name" {
  description = "ECS cluster name"
  value       = module.application.ecs_cluster_name
}

output "ecs_cluster_arn" {
  description = "ECS cluster ARN"
  value       = module.application.ecs_cluster_arn
}

output "ecs_service_name" {
  description = "ECS service name"
  value       = module.application.ecs_service_name
}

output "ecs_service_arn" {
  description = "ECS service ARN"
  value       = module.application.ecs_service_arn
}

output "load_balancer_dns_name" {
  description = "Load balancer DNS name"
  value       = module.application.load_balancer_dns_name
}

output "load_balancer_arn" {
  description = "Load balancer ARN"
  value       = module.application.load_balancer_arn
}

output "load_balancer_zone_id" {
  description = "Load balancer hosted zone ID"
  value       = module.application.load_balancer_zone_id
}

output "target_group_arn" {
  description = "Target group ARN"
  value       = module.application.target_group_arn
}

output "cloudfront_distribution_id" {
  description = "CloudFront distribution ID"
  value       = module.application.cloudfront_distribution_id
}

output "cloudfront_domain_name" {
  description = "CloudFront distribution domain name"
  value       = module.application.cloudfront_domain_name
}

# ==========================================
# MONITORING OUTPUTS
# ==========================================

output "application_log_group_name" {
  description = "Application log group name"
  value       = module.monitoring.application_log_group_name
}

output "application_log_group_arn" {
  description = "Application log group ARN"
  value       = module.monitoring.application_log_group_arn
}

output "database_log_group_name" {
  description = "Database log group name"
  value       = module.monitoring.database_log_group_name
}

output "cloudwatch_dashboard_url" {
  description = "CloudWatch dashboard URL"
  value       = module.monitoring.dashboard_url
}

output "sns_topic_arn" {
  description = "SNS topic ARN for notifications"
  value       = module.monitoring.sns_topic_arn
}

output "deployment_notifications_topic_arn" {
  description = "SNS topic ARN for deployment notifications"
  value       = module.monitoring.deployment_notifications_topic_arn
}

# ==========================================
# CI/CD OUTPUTS
# ==========================================

output "codepipeline_name" {
  description = "CodePipeline name"
  value       = module.cicd.codepipeline_name
}

output "codepipeline_arn" {
  description = "CodePipeline ARN"
  value       = module.cicd.codepipeline_arn
}

output "codebuild_project_name" {
  description = "CodeBuild project name"
  value       = module.cicd.codebuild_project_name
}

output "codebuild_project_arn" {
  description = "CodeBuild project ARN"
  value       = module.cicd.codebuild_project_arn
}

output "ecr_repository_url" {
  description = "ECR repository URL"
  value       = module.cicd.ecr_repository_url
}

# ==========================================
# BACKUP OUTPUTS
# ==========================================

output "backup_vault_name" {
  description = "Backup vault name"
  value       = module.backup.backup_vault_name
}

output "backup_vault_arn" {
  description = "Backup vault ARN"
  value       = module.backup.backup_vault_arn
}

output "backup_plan_id" {
  description = "Backup plan ID"
  value       = module.backup.backup_plan_id
}

output "backup_plan_arn" {
  description = "Backup plan ARN"
  value       = module.backup.backup_plan_arn
}

# ==========================================
# INTEGRATION OUTPUTS FOR PYTHON APP
# ==========================================

output "zdimp_config" {
  description = "Complete ZDIMP configuration for Python application"
  value = {
    # Environment
    environment = var.environment
    region      = var.primary_region
    
    # Network
    vpc_id             = module.networking.vpc_id
    public_subnet_ids  = module.networking.public_subnet_ids
    private_subnet_ids = module.networking.private_subnet_ids
    
    # Database
    database = {
      endpoint = module.database.endpoint
      port     = module.database.port
      name     = module.database.database_name
      username = module.database.username
      password_secret_arn = module.database.password_secret_arn
    }
    
    # Security
    security = {
      kms_key_id = module.security.kms_key_id
      migration_role_arn = module.security.migration_role_arn
      monitoring_role_arn = module.security.monitoring_role_arn
    }
    
    # Application
    application = {
      cluster_name = module.application.ecs_cluster_name
      service_name = module.application.ecs_service_name
      load_balancer_dns = module.application.load_balancer_dns_name
    }
    
    # Monitoring
    monitoring = {
      log_group_name = module.monitoring.application_log_group_name
      sns_topic_arn = module.monitoring.sns_topic_arn
    }
  }
  sensitive = false
}

# ==========================================
# TERRAFORM STATE OUTPUTS
# ==========================================

output "terraform_state_bucket" {
  description = "S3 bucket for Terraform state"
  value       = "zdimp-terraform-state-${var.environment}"
}

output "terraform_state_dynamodb_table" {
  description = "DynamoDB table for Terraform state locking"
  value       = "zdimp-terraform-locks"
}

# ==========================================
# COST TRACKING OUTPUTS
# ==========================================

output "cost_allocation_tags" {
  description = "Cost allocation tags applied to resources"
  value = {
    Project     = "ZDIMP"
    Environment = var.environment
    CostCenter  = var.cost_center
    Owner       = var.owner
  }
}

# ==========================================
# RESOURCE COUNTS
# ==========================================

output "resource_summary" {
  description = "Summary of created resources"
  value = {
    vpc_count                = 1
    subnet_count            = length(module.networking.public_subnet_ids) + length(module.networking.private_subnet_ids) + length(module.networking.database_subnet_ids)
    security_group_count    = 3 # Application, Database, Load Balancer
    rds_instance_count      = 1
    ecs_service_count       = 1
    load_balancer_count     = 1
    kms_key_count          = 2 # Main and Backup
    cloudwatch_alarm_count  = 10 # Estimated
  }
}

# ==========================================
# HEALTH CHECK OUTPUTS
# ==========================================

output "health_check_endpoints" {
  description = "Health check endpoints for monitoring"
  value = {
    application_health = "https://${module.application.load_balancer_dns_name}/health"
    database_health   = "https://${module.application.load_balancer_dns_name}/api/health/database"
    infrastructure_health = "https://${module.application.load_balancer_dns_name}/api/health/infrastructure"
  }
}
