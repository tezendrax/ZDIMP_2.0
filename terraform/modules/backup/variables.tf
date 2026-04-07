# 💾 ZDIMP Backup Module Variables
# Disaster recovery and backup configuration

variable "environment" {
  description = "Environment name (dev, staging, prod)"
  type        = string
}

variable "resource_prefix" {
  description = "Prefix for resource naming"
  type        = string
}

# ==========================================
# BACKUP CONFIGURATION
# ==========================================

variable "backup_schedule" {
  description = "Backup schedule in cron format"
  type        = string
  default     = "cron(0 2 * * ? *)" # Daily at 2 AM UTC
  validation {
    condition = can(regex("^cron\\(", var.backup_schedule))
    error_message = "Backup schedule must be in cron format."
  }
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

variable "backup_vault_kms_key_arn" {
  description = "KMS key ARN for backup vault encryption"
  type        = string
}

# ==========================================
# CROSS-REGION BACKUP CONFIGURATION
# ==========================================

variable "enable_cross_region_backup" {
  description = "Enable cross-region backup replication"
  type        = bool
  default     = false
}

variable "backup_destination_region" {
  description = "Destination region for cross-region backups"
  type        = string
  default     = "us-west-2"
  validation {
    condition = can(regex("^[a-z]{2}-[a-z]+-[0-9]$", var.backup_destination_region))
    error_message = "Backup destination region must be a valid AWS region format."
  }
}

# ==========================================
# RESOURCE CONFIGURATION
# ==========================================

variable "database_arn" {
  description = "ARN of the database to backup"
  type        = string
}

variable "efs_file_system_arns" {
  description = "List of EFS file system ARNs to backup"
  type        = list(string)
  default     = []
}

# ==========================================
# NOTIFICATION CONFIGURATION
# ==========================================

variable "sns_topic_arn" {
  description = "SNS topic ARN for backup notifications"
  type        = string
}

# ==========================================
# VALIDATION AND TESTING
# ==========================================

variable "enable_backup_validation" {
  description = "Enable automated backup validation"
  type        = bool
  default     = true
}

variable "enable_backup_testing" {
  description = "Enable automated backup testing"
  type        = bool
  default     = false
}

variable "backup_test_schedule" {
  description = "Backup testing schedule in cron format"
  type        = string
  default     = "cron(0 6 ? * SUN *)" # Weekly on Sunday at 6 AM UTC
}

# ==========================================
# TAGS
# ==========================================

variable "tags" {
  description = "Tags to apply to all resources"
  type        = map(string)
  default     = {}
}
