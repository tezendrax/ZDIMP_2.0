# 🎯 ZDIMP Terraform Variables - Absolute Winner Configuration
# Comprehensive variable definitions for enterprise-grade infrastructure

# ==========================================
# ENVIRONMENT CONFIGURATION
# ==========================================

variable "environment" {
  description = "Environment name (dev, staging, prod)"
  type        = string
  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "Environment must be one of: dev, staging, prod."
  }
}

variable "project_name" {
  description = "Project name for resource naming"
  type        = string
  default     = "zdimp"
}

# ==========================================
# REGION CONFIGURATION
# ==========================================

variable "primary_region" {
  description = "Primary AWS region for ZDIMP deployment"
  type        = string
  default     = "us-east-1"
  validation {
    condition = can(regex("^[a-z]{2}-[a-z]+-[0-9]$", var.primary_region))
    error_message = "Primary region must be a valid AWS region format."
  }
}

variable "secondary_region" {
  description = "Secondary AWS region for disaster recovery"
  type        = string
  default     = "us-west-2"
  validation {
    condition = can(regex("^[a-z]{2}-[a-z]+-[0-9]$", var.secondary_region))
    error_message = "Secondary region must be a valid AWS region format."
  }
}

# ==========================================
# NETWORK CONFIGURATION
# ==========================================

variable "vpc_cidr" {
  description = "CIDR block for VPC"
  type        = string
  default     = "10.0.0.0/16"
  validation {
    condition = can(cidrhost(var.vpc_cidr, 0))
    error_message = "VPC CIDR must be a valid IPv4 CIDR block."
  }
}

variable "enable_nat_gateway" {
  description = "Enable NAT Gateway for private subnets"
  type        = bool
  default     = true
}

variable "enable_vpn_gateway" {
  description = "Enable VPN Gateway for hybrid connectivity"
  type        = bool
  default     = false
}

variable "allowed_cidr_blocks" {
  description = "CIDR blocks allowed to access ZDIMP"
  type        = list(string)
  default     = ["0.0.0.0/0"] # Restrict in production
  validation {
    condition = alltrue([
      for cidr in var.allowed_cidr_blocks : can(cidrhost(cidr, 0))
    ])
    error_message = "All CIDR blocks must be valid IPv4 CIDR blocks."
  }
}

# ==========================================
# DATABASE CONFIGURATION
# ==========================================

variable "database_engine" {
  description = "Database engine (mysql, postgres)"
  type        = string
  default     = "mysql"
  validation {
    condition     = contains(["mysql", "postgres"], var.database_engine)
    error_message = "Database engine must be mysql or postgres."
  }
}

variable "database_engine_version" {
  description = "Database engine version"
  type        = string
  default     = "8.0"
}

variable "database_instance_class" {
  description = "Database instance class"
  type        = string
  default     = "db.r6g.large"
  validation {
    condition = can(regex("^db\\.[a-z0-9]+\\.[a-z0-9]+$", var.database_instance_class))
    error_message = "Database instance class must be a valid RDS instance type."
  }
}

variable "database_allocated_storage" {
  description = "Initial database storage in GB"
  type        = number
  default     = 100
  validation {
    condition     = var.database_allocated_storage >= 20 && var.database_allocated_storage <= 65536
    error_message = "Database allocated storage must be between 20 and 65536 GB."
  }
}

variable "database_max_allocated_storage" {
  description = "Maximum database storage for autoscaling in GB"
  type        = number
  default     = 1000
  validation {
    condition     = var.database_max_allocated_storage >= var.database_allocated_storage
    error_message = "Max allocated storage must be greater than or equal to allocated storage."
  }
}

variable "database_master_username" {
  description = "Master username for database"
  type        = string
  default     = "zdimp_admin"
  validation {
    condition     = can(regex("^[a-zA-Z][a-zA-Z0-9_]*$", var.database_master_username))
    error_message = "Database master username must start with a letter and contain only alphanumeric characters and underscores."
  }
}

variable "database_backup_retention_period" {
  description = "Database backup retention period in days"
  type        = number
  default     = 7
  validation {
    condition     = var.database_backup_retention_period >= 0 && var.database_backup_retention_period <= 35
    error_message = "Backup retention period must be between 0 and 35 days."
  }
}

variable "enable_database_encryption" {
  description = "Enable database encryption at rest"
  type        = bool
  default     = true
}

variable "enable_performance_insights" {
  description = "Enable Performance Insights for database"
  type        = bool
  default     = true
}

# ==========================================
# APPLICATION CONFIGURATION
# ==========================================

variable "app_image" {
  description = "Docker image for ZDIMP application"
  type        = string
  default     = "zdimp:latest"
}

variable "app_port" {
  description = "Port for ZDIMP application"
  type        = number
  default     = 5000
  validation {
    condition     = var.app_port > 0 && var.app_port < 65536
    error_message = "App port must be between 1 and 65535."
  }
}

variable "app_cpu" {
  description = "CPU units for application container"
  type        = number
  default     = 1024
  validation {
    condition = contains([256, 512, 1024, 2048, 4096], var.app_cpu)
    error_message = "App CPU must be one of: 256, 512, 1024, 2048, 4096."
  }
}

variable "app_memory" {
  description = "Memory in MB for application container"
  type        = number
  default     = 2048
  validation {
    condition     = var.app_memory >= 512 && var.app_memory <= 30720
    error_message = "App memory must be between 512 and 30720 MB."
  }
}

variable "min_capacity" {
  description = "Minimum number of application instances"
  type        = number
  default     = 1
  validation {
    condition     = var.min_capacity >= 1 && var.min_capacity <= 100
    error_message = "Min capacity must be between 1 and 100."
  }
}

variable "max_capacity" {
  description = "Maximum number of application instances"
  type        = number
  default     = 10
  validation {
    condition     = var.max_capacity >= var.min_capacity && var.max_capacity <= 100
    error_message = "Max capacity must be between min_capacity and 100."
  }
}

variable "desired_capacity" {
  description = "Desired number of application instances"
  type        = number
  default     = 2
  validation {
    condition     = var.desired_capacity >= var.min_capacity && var.desired_capacity <= var.max_capacity
    error_message = "Desired capacity must be between min_capacity and max_capacity."
  }
}

# ==========================================
# SECURITY CONFIGURATION
# ==========================================

variable "enable_waf" {
  description = "Enable AWS WAF for application protection"
  type        = bool
  default     = true
}

variable "enable_shield" {
  description = "Enable AWS Shield Advanced for DDoS protection"
  type        = bool
  default     = false
}

variable "ssl_certificate_arn" {
  description = "ARN of SSL certificate for HTTPS"
  type        = string
  default     = ""
}

variable "domain_name" {
  description = "Domain name for ZDIMP application"
  type        = string
  default     = ""
}

variable "enable_secrets_manager" {
  description = "Enable AWS Secrets Manager for sensitive data"
  type        = bool
  default     = true
}

variable "kms_key_rotation" {
  description = "Enable automatic KMS key rotation"
  type        = bool
  default     = true
}

# ==========================================
# MONITORING CONFIGURATION
# ==========================================

variable "enable_cloudwatch_logs" {
  description = "Enable CloudWatch Logs"
  type        = bool
  default     = true
}

variable "log_retention_days" {
  description = "CloudWatch Logs retention period in days"
  type        = number
  default     = 30
  validation {
    condition = contains([1, 3, 5, 7, 14, 30, 60, 90, 120, 150, 180, 365, 400, 545, 731, 1827, 3653], var.log_retention_days)
    error_message = "Log retention days must be a valid CloudWatch Logs retention period."
  }
}

variable "enable_xray_tracing" {
  description = "Enable AWS X-Ray tracing"
  type        = bool
  default     = true
}

variable "notification_email" {
  description = "Email address for notifications"
  type        = string
  default     = ""
  validation {
    condition = var.notification_email == "" || can(regex("^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$", var.notification_email))
    error_message = "Notification email must be a valid email address or empty."
  }
}

variable "slack_webhook_url" {
  description = "Slack webhook URL for notifications"
  type        = string
  default     = ""
  sensitive   = true
}

variable "enable_detailed_monitoring" {
  description = "Enable detailed CloudWatch monitoring"
  type        = bool
  default     = true
}

# ==========================================
# BACKUP CONFIGURATION
# ==========================================

variable "enable_automated_backups" {
  description = "Enable automated backups"
  type        = bool
  default     = true
}

variable "backup_schedule" {
  description = "Backup schedule in cron format"
  type        = string
  default     = "cron(0 2 * * ? *)" # Daily at 2 AM UTC
}

variable "backup_retention_period" {
  description = "Backup retention period in days"
  type        = number
  default     = 30
  validation {
    condition     = var.backup_retention_period >= 1 && var.backup_retention_period <= 35
    error_message = "Backup retention period must be between 1 and 35 days."
  }
}

variable "enable_cross_region_backup" {
  description = "Enable cross-region backup replication"
  type        = bool
  default     = false
}

# ==========================================
# CI/CD CONFIGURATION
# ==========================================

variable "github_repository" {
  description = "GitHub repository for CI/CD"
  type        = string
  default     = ""
}

variable "github_branch" {
  description = "GitHub branch for CI/CD"
  type        = string
  default     = "main"
}

variable "enable_auto_deployment" {
  description = "Enable automatic deployment on code changes"
  type        = bool
  default     = false
}

variable "deployment_approval_required" {
  description = "Require manual approval for deployments"
  type        = bool
  default     = true
}

# ==========================================
# COST OPTIMIZATION
# ==========================================

variable "enable_cost_optimization" {
  description = "Enable cost optimization features"
  type        = bool
  default     = true
}

variable "enable_spot_instances" {
  description = "Enable Spot instances for cost savings (non-production)"
  type        = bool
  default     = false
}

variable "schedule_start_stop" {
  description = "Enable scheduled start/stop for cost savings"
  type        = bool
  default     = false
}

# ==========================================
# FEATURE FLAGS
# ==========================================

variable "enable_multi_az" {
  description = "Enable Multi-AZ deployment"
  type        = bool
  default     = true
}

variable "enable_read_replica" {
  description = "Enable read replica for database"
  type        = bool
  default     = false
}

variable "enable_caching" {
  description = "Enable Redis caching layer"
  type        = bool
  default     = true
}

variable "enable_cdn" {
  description = "Enable CloudFront CDN"
  type        = bool
  default     = true
}

# ==========================================
# TAGS
# ==========================================

variable "additional_tags" {
  description = "Additional tags to apply to all resources"
  type        = map(string)
  default     = {}
}

variable "cost_center" {
  description = "Cost center for billing"
  type        = string
  default     = "Engineering"
}

variable "owner" {
  description = "Owner of the resources"
  type        = string
  default     = "ZDIMP-Team"
}

# ==========================================
# ADVANCED CONFIGURATION
# ==========================================

variable "enable_enhanced_monitoring" {
  description = "Enable enhanced monitoring for RDS"
  type        = bool
  default     = true
}

variable "monitoring_interval" {
  description = "Monitoring interval in seconds"
  type        = number
  default     = 60
  validation {
    condition = contains([0, 1, 5, 10, 15, 30, 60], var.monitoring_interval)
    error_message = "Monitoring interval must be one of: 0, 1, 5, 10, 15, 30, 60."
  }
}

variable "enable_deletion_protection" {
  description = "Enable deletion protection for critical resources"
  type        = bool
  default     = true
}

variable "force_ssl" {
  description = "Force SSL connections to database"
  type        = bool
  default     = true
}

variable "enable_query_logging" {
  description = "Enable query logging for database"
  type        = bool
  default     = true
}
