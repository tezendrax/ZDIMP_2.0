# 🚀 ZDIMP Application Module Variables
# Application hosting configuration variables

variable "environment" {
  description = "Environment name (dev, staging, prod)"
  type        = string
}

variable "resource_prefix" {
  description = "Prefix for resource naming"
  type        = string
}

# ==========================================
# NETWORK CONFIGURATION
# ==========================================

variable "vpc_id" {
  description = "VPC ID where resources will be created"
  type        = string
}

variable "public_subnet_ids" {
  description = "List of public subnet IDs for load balancer"
  type        = list(string)
}

variable "private_subnet_ids" {
  description = "List of private subnet IDs for ECS tasks"
  type        = list(string)
}

variable "security_group_ids" {
  description = "List of security group IDs"
  type        = list(string)
}

# ==========================================
# APPLICATION CONFIGURATION
# ==========================================

variable "app_image" {
  description = "Docker image for the application"
  type        = string
  default     = "zdimp:latest"
}

variable "app_image_tag" {
  description = "Docker image tag"
  type        = string
  default     = "latest"
}

variable "app_port" {
  description = "Port for the application"
  type        = number
  default     = 5000
  validation {
    condition     = var.app_port > 0 && var.app_port < 65536
    error_message = "App port must be between 1 and 65535."
  }
}

variable "app_cpu" {
  description = "CPU units for the application container"
  type        = number
  default     = 1024
  validation {
    condition = contains([256, 512, 1024, 2048, 4096], var.app_cpu)
    error_message = "App CPU must be one of: 256, 512, 1024, 2048, 4096."
  }
}

variable "app_memory" {
  description = "Memory in MB for the application container"
  type        = number
  default     = 2048
  validation {
    condition     = var.app_memory >= 512 && var.app_memory <= 30720
    error_message = "App memory must be between 512 and 30720 MB."
  }
}

# ==========================================
# SCALING CONFIGURATION
# ==========================================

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
    condition     = var.max_capacity >= 1 && var.max_capacity <= 100
    error_message = "Max capacity must be between 1 and 100."
  }
}

variable "desired_capacity" {
  description = "Desired number of application instances"
  type        = number
  default     = 2
}

# ==========================================
# DATABASE CONFIGURATION
# ==========================================

variable "database_endpoint" {
  description = "Database endpoint"
  type        = string
}

variable "database_port" {
  description = "Database port"
  type        = number
  default     = 3306
}

variable "database_name" {
  description = "Database name"
  type        = string
  default     = "zdimp"
}

variable "database_secret_arn" {
  description = "ARN of the secret containing database credentials"
  type        = string
  default     = ""
}

# ==========================================
# SECURITY CONFIGURATION
# ==========================================

variable "execution_role_arn" {
  description = "ECS execution role ARN"
  type        = string
}

variable "task_role_arn" {
  description = "ECS task role ARN"
  type        = string
}

variable "kms_key_id" {
  description = "KMS key ID for encryption"
  type        = string
  default     = ""
}

variable "certificate_arn" {
  description = "SSL certificate ARN"
  type        = string
  default     = ""
}

# ==========================================
# DOMAIN CONFIGURATION
# ==========================================

variable "domain_name" {
  description = "Domain name for the application"
  type        = string
  default     = ""
}

variable "hosted_zone_id" {
  description = "Route 53 hosted zone ID"
  type        = string
  default     = ""
}

# ==========================================
# CDN CONFIGURATION
# ==========================================

variable "enable_cdn" {
  description = "Enable CloudFront CDN"
  type        = bool
  default     = true
}

# ==========================================
# LOGGING CONFIGURATION
# ==========================================

variable "log_group_arn" {
  description = "CloudWatch log group ARN"
  type        = string
  default     = ""
}

# ==========================================
# TAGS
# ==========================================

variable "tags" {
  description = "Tags to apply to all resources"
  type        = map(string)
  default     = {}
}
