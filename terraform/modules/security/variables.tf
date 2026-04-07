# 🛡️ ZDIMP Security Module Variables
# Zero-trust security configuration variables

variable "environment" {
  description = "Environment name (dev, staging, prod)"
  type        = string
}

variable "resource_prefix" {
  description = "Prefix for resource naming"
  type        = string
}

variable "vpc_id" {
  description = "VPC ID where security resources will be created"
  type        = string
}

# ==========================================
# KMS CONFIGURATION
# ==========================================

variable "enable_kms_key_rotation" {
  description = "Enable automatic KMS key rotation"
  type        = bool
  default     = true
}

variable "kms_key_deletion_window" {
  description = "KMS key deletion window in days"
  type        = number
  default     = 30
  validation {
    condition     = var.kms_key_deletion_window >= 7 && var.kms_key_deletion_window <= 30
    error_message = "KMS key deletion window must be between 7 and 30 days."
  }
}

# ==========================================
# IAM ROLE CREATION FLAGS
# ==========================================

variable "create_migration_roles" {
  description = "Create IAM roles for migration operations"
  type        = bool
  default     = true
}

variable "create_monitoring_roles" {
  description = "Create IAM roles for monitoring"
  type        = bool
  default     = true
}

variable "create_application_roles" {
  description = "Create IAM roles for application"
  type        = bool
  default     = true
}

# ==========================================
# SECURITY GROUP CONFIGURATION
# ==========================================

variable "allowed_cidr_blocks" {
  description = "CIDR blocks allowed to access the application"
  type        = list(string)
  default     = ["0.0.0.0/0"]
  validation {
    condition = alltrue([
      for cidr in var.allowed_cidr_blocks : can(cidrhost(cidr, 0))
    ])
    error_message = "All CIDR blocks must be valid IPv4 CIDR blocks."
  }
}

# ==========================================
# SSL/TLS CONFIGURATION
# ==========================================

variable "domain_name" {
  description = "Domain name for SSL certificate"
  type        = string
  default     = ""
}

# ==========================================
# WAF CONFIGURATION
# ==========================================

variable "enable_waf" {
  description = "Enable AWS WAF for application protection"
  type        = bool
  default     = true
}

# ==========================================
# SECRETS MANAGER CONFIGURATION
# ==========================================

variable "enable_secrets_manager" {
  description = "Enable AWS Secrets Manager for sensitive data"
  type        = bool
  default     = true
}

# ==========================================
# TAGS
# ==========================================

variable "tags" {
  description = "Tags to apply to all resources"
  type        = map(string)
  default     = {}
}
