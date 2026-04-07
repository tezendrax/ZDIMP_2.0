# 🔄 ZDIMP CI/CD Module Variables
# Continuous integration and deployment configuration

variable "environment" {
  description = "Environment name (dev, staging, prod)"
  type        = string
}

variable "resource_prefix" {
  description = "Prefix for resource naming"
  type        = string
}

# ==========================================
# BUILD CONFIGURATION
# ==========================================

variable "build_image" {
  description = "Docker image for CodeBuild"
  type        = string
  default     = "aws/codebuild/amazonlinux2-x86_64-standard:4.0"
}

variable "build_compute_type" {
  description = "CodeBuild compute type"
  type        = string
  default     = "BUILD_GENERAL1_MEDIUM"
  validation {
    condition = contains([
      "BUILD_GENERAL1_SMALL",
      "BUILD_GENERAL1_MEDIUM", 
      "BUILD_GENERAL1_LARGE",
      "BUILD_GENERAL1_2XLARGE"
    ], var.build_compute_type)
    error_message = "Build compute type must be a valid CodeBuild compute type."
  }
}

# ==========================================
# REPOSITORY CONFIGURATION
# ==========================================

variable "ecr_repository_url" {
  description = "ECR repository URL (leave empty to create new)"
  type        = string
  default     = ""
}

variable "github_repository" {
  description = "GitHub repository name"
  type        = string
  default     = ""
}

variable "github_owner" {
  description = "GitHub repository owner"
  type        = string
  default     = ""
}

variable "github_branch" {
  description = "GitHub branch for CI/CD"
  type        = string
  default     = "main"
}

variable "github_token" {
  description = "GitHub personal access token"
  type        = string
  default     = ""
  sensitive   = true
}

variable "github_webhook_secret" {
  description = "GitHub webhook secret"
  type        = string
  default     = ""
  sensitive   = true
}

variable "enable_github_source" {
  description = "Enable GitHub as source for pipeline"
  type        = bool
  default     = false
}

# ==========================================
# SOURCE CONFIGURATION (S3)
# ==========================================

variable "source_bucket_name" {
  description = "S3 bucket name for source artifacts"
  type        = string
  default     = ""
}

variable "source_object_key" {
  description = "S3 object key for source artifacts"
  type        = string
  default     = "source.zip"
}

# ==========================================
# DEPLOYMENT CONFIGURATION
# ==========================================

variable "ecs_cluster_name" {
  description = "ECS cluster name for deployment"
  type        = string
}

variable "ecs_service_name" {
  description = "ECS service name for deployment"
  type        = string
}

variable "enable_manual_approval" {
  description = "Enable manual approval stage in pipeline"
  type        = bool
  default     = true
}

variable "enable_custom_deployment" {
  description = "Enable custom deployment logic with Lambda"
  type        = bool
  default     = false
}

# ==========================================
# SECURITY CONFIGURATION
# ==========================================

variable "codebuild_role_arn" {
  description = "IAM role ARN for CodeBuild"
  type        = string
}

variable "codepipeline_role_arn" {
  description = "IAM role ARN for CodePipeline"
  type        = string
}

variable "lambda_execution_role_arn" {
  description = "IAM role ARN for Lambda execution"
  type        = string
  default     = ""
}

variable "kms_key_id" {
  description = "KMS key ID for encryption"
  type        = string
}

# ==========================================
# NOTIFICATION CONFIGURATION
# ==========================================

variable "sns_topic_arn" {
  description = "SNS topic ARN for notifications"
  type        = string
}

# ==========================================
# RETENTION CONFIGURATION
# ==========================================

variable "artifact_retention_days" {
  description = "Number of days to retain build artifacts"
  type        = number
  default     = 30
  validation {
    condition     = var.artifact_retention_days >= 1 && var.artifact_retention_days <= 365
    error_message = "Artifact retention days must be between 1 and 365."
  }
}

# ==========================================
# TAGS
# ==========================================

variable "tags" {
  description = "Tags to apply to all resources"
  type        = map(string)
  default     = {}
}
