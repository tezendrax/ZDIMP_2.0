# 📊 ZDIMP Monitoring Module Variables
# Comprehensive monitoring configuration variables

variable "environment" {
  description = "Environment name (dev, staging, prod)"
  type        = string
}

variable "resource_prefix" {
  description = "Prefix for resource naming"
  type        = string
}

# ==========================================
# LOGGING CONFIGURATION
# ==========================================

variable "log_retention_in_days" {
  description = "CloudWatch Logs retention period in days"
  type        = number
  default     = 30
  validation {
    condition = contains([1, 3, 5, 7, 14, 30, 60, 90, 120, 150, 180, 365, 400, 545, 731, 1827, 3653], var.log_retention_in_days)
    error_message = "Log retention days must be a valid CloudWatch Logs retention period."
  }
}

# ==========================================
# NOTIFICATION CONFIGURATION
# ==========================================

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

# ==========================================
# DASHBOARD CONFIGURATION
# ==========================================

variable "create_dashboards" {
  description = "Create CloudWatch dashboards"
  type        = bool
  default     = true
}

# ==========================================
# ALARM CONFIGURATION
# ==========================================

variable "enable_database_alarms" {
  description = "Enable database-related alarms"
  type        = bool
  default     = true
}

variable "enable_application_alarms" {
  description = "Enable application-related alarms"
  type        = bool
  default     = true
}

variable "enable_infrastructure_alarms" {
  description = "Enable infrastructure-related alarms"
  type        = bool
  default     = true
}

# ==========================================
# X-RAY CONFIGURATION
# ==========================================

variable "enable_xray_tracing" {
  description = "Enable AWS X-Ray tracing"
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
