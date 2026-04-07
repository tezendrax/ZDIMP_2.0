# 💾 ZDIMP Backup Module - Disaster Recovery & Business Continuity
# Enterprise-grade backup and disaster recovery automation

terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

# Data sources
data "aws_caller_identity" "current" {}
data "aws_region" "current" {}

# Local values
locals {
  account_id = data.aws_caller_identity.current.account_id
  region     = data.aws_region.current.name
  
  # Common tags
  common_tags = merge(var.tags, {
    Module = "backup"
  })
}

# ==========================================
# IAM ROLE FOR AWS BACKUP
# ==========================================

resource "aws_iam_role" "backup_role" {
  name = "${var.resource_prefix}-backup-role"
  
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "backup.amazonaws.com"
        }
      }
    ]
  })
  
  tags = local.common_tags
}

resource "aws_iam_role_policy_attachment" "backup_policy" {
  role       = aws_iam_role.backup_role.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSBackupServiceRolePolicyForBackup"
}

resource "aws_iam_role_policy_attachment" "restore_policy" {
  role       = aws_iam_role.backup_role.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSBackupServiceRolePolicyForRestores"
}

# Additional policy for cross-region backup
resource "aws_iam_role_policy" "backup_additional" {
  name = "${var.resource_prefix}-backup-additional-policy"
  role = aws_iam_role.backup_role.id
  
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "kms:Decrypt",
          "kms:GenerateDataKey",
          "kms:CreateGrant"
        ]
        Resource = [
          var.backup_vault_kms_key_arn,
          "arn:aws:kms:${var.backup_destination_region}:${local.account_id}:key/*"
        ]
      },
      {
        Effect = "Allow"
        Action = [
          "backup:CopyIntoBackupVault",
          "backup:StartCopyJob"
        ]
        Resource = "*"
      }
    ]
  })
}

# ==========================================
# BACKUP VAULT
# ==========================================

resource "aws_backup_vault" "main" {
  name        = "${var.resource_prefix}-backup-vault"
  kms_key_arn = var.backup_vault_kms_key_arn
  
  tags = merge(local.common_tags, {
    Name = "${var.resource_prefix}-backup-vault"
  })
}

# Backup vault lock configuration for compliance
resource "aws_backup_vault_lock_configuration" "main" {
  count = var.environment == "prod" ? 1 : 0
  
  backup_vault_name   = aws_backup_vault.main.name
  changeable_for_days = 7
  max_retention_days  = var.backup_retention_period * 365 # Convert years to days
  min_retention_days  = 1
}

# Cross-region backup vault (if enabled)
resource "aws_backup_vault" "cross_region" {
  count = var.enable_cross_region_backup ? 1 : 0
  
  provider = aws.backup_region
  
  name        = "${var.resource_prefix}-backup-vault-cross-region"
  kms_key_arn = "arn:aws:kms:${var.backup_destination_region}:${local.account_id}:key/${var.backup_vault_kms_key_arn}"
  
  tags = merge(local.common_tags, {
    Name = "${var.resource_prefix}-backup-vault-cross-region"
    Type = "CrossRegion"
  })
}

# ==========================================
# BACKUP PLAN
# ==========================================

resource "aws_backup_plan" "main" {
  name = "${var.resource_prefix}-backup-plan"
  
  # Daily backups with lifecycle management
  rule {
    rule_name         = "daily_backup"
    target_vault_name = aws_backup_vault.main.name
    schedule          = var.backup_schedule
    start_window      = 60  # 1 hour
    completion_window = 300 # 5 hours
    
    recovery_point_tags = merge(local.common_tags, {
      BackupType = "Daily"
    })
    
    lifecycle {
      cold_storage_after = 30
      delete_after      = var.backup_retention_period
    }
    
    # Cross-region copy rule (if enabled)
    dynamic "copy_action" {
      for_each = var.enable_cross_region_backup ? [1] : []
      content {
        destination_vault_arn = aws_backup_vault.cross_region[0].arn
        
        lifecycle {
          cold_storage_after = 30
          delete_after      = var.backup_retention_period
        }
      }
    }
  }
  
  # Weekly backups for long-term retention
  rule {
    rule_name         = "weekly_backup"
    target_vault_name = aws_backup_vault.main.name
    schedule          = "cron(0 3 ? * SUN *)" # Every Sunday at 3 AM
    start_window      = 60
    completion_window = 480 # 8 hours for weekly backups
    
    recovery_point_tags = merge(local.common_tags, {
      BackupType = "Weekly"
    })
    
    lifecycle {
      cold_storage_after = 30
      delete_after      = var.backup_retention_period * 4 # Keep weekly backups longer
    }
    
    dynamic "copy_action" {
      for_each = var.enable_cross_region_backup ? [1] : []
      content {
        destination_vault_arn = aws_backup_vault.cross_region[0].arn
        
        lifecycle {
          cold_storage_after = 30
          delete_after      = var.backup_retention_period * 4
        }
      }
    }
  }
  
  # Monthly backups for compliance
  rule {
    rule_name         = "monthly_backup"
    target_vault_name = aws_backup_vault.main.name
    schedule          = "cron(0 4 1 * ? *)" # First day of month at 4 AM
    start_window      = 60
    completion_window = 600 # 10 hours for monthly backups
    
    recovery_point_tags = merge(local.common_tags, {
      BackupType = "Monthly"
    })
    
    lifecycle {
      cold_storage_after = 30
      delete_after      = var.backup_retention_period * 12 # Keep monthly backups for years
    }
    
    dynamic "copy_action" {
      for_each = var.enable_cross_region_backup ? [1] : []
      content {
        destination_vault_arn = aws_backup_vault.cross_region[0].arn
        
        lifecycle {
          cold_storage_after = 30
          delete_after      = var.backup_retention_period * 12
        }
      }
    }
  }
  
  tags = local.common_tags
}

# ==========================================
# BACKUP SELECTION
# ==========================================

resource "aws_backup_selection" "database" {
  iam_role_arn = aws_iam_role.backup_role.arn
  name         = "${var.resource_prefix}-database-backup-selection"
  plan_id      = aws_backup_plan.main.id
  
  resources = [
    var.database_arn
  ]
  
  condition {
    string_equals {
      key   = "aws:ResourceTag/Environment"
      value = var.environment
    }
  }
  
  condition {
    string_equals {
      key   = "aws:ResourceTag/BackupRequired"
      value = "true"
    }
  }
}

# Backup selection for EFS (if used)
resource "aws_backup_selection" "efs" {
  count = length(var.efs_file_system_arns) > 0 ? 1 : 0
  
  iam_role_arn = aws_iam_role.backup_role.arn
  name         = "${var.resource_prefix}-efs-backup-selection"
  plan_id      = aws_backup_plan.main.id
  
  resources = var.efs_file_system_arns
  
  condition {
    string_equals {
      key   = "aws:ResourceTag/Environment"
      value = var.environment
    }
  }
}

# ==========================================
# BACKUP NOTIFICATIONS
# ==========================================

resource "aws_backup_vault_notifications" "main" {
  backup_vault_name   = aws_backup_vault.main.name
  sns_topic_arn       = var.sns_topic_arn
  backup_vault_events = [
    "BACKUP_JOB_STARTED",
    "BACKUP_JOB_COMPLETED",
    "BACKUP_JOB_SUCCESSFUL",
    "BACKUP_JOB_FAILED",
    "BACKUP_JOB_EXPIRED",
    "RESTORE_JOB_STARTED",
    "RESTORE_JOB_COMPLETED",
    "RESTORE_JOB_SUCCESSFUL",
    "RESTORE_JOB_FAILED",
    "COPY_JOB_STARTED",
    "COPY_JOB_SUCCESSFUL",
    "COPY_JOB_FAILED",
    "RECOVERY_POINT_MODIFIED"
  ]
}

# ==========================================
# CLOUDWATCH ALARMS FOR BACKUP MONITORING
# ==========================================

# Backup Job Failure Alarm
resource "aws_cloudwatch_metric_alarm" "backup_job_failed" {
  alarm_name          = "${var.resource_prefix}-backup-job-failed"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "1"
  metric_name         = "NumberOfBackupJobsFailed"
  namespace           = "AWS/Backup"
  period              = "300"
  statistic           = "Sum"
  threshold           = "0"
  alarm_description   = "This metric monitors failed backup jobs"
  alarm_actions       = [var.sns_topic_arn]
  
  dimensions = {
    BackupVaultName = aws_backup_vault.main.name
  }
  
  tags = local.common_tags
}

# Restore Job Failure Alarm
resource "aws_cloudwatch_metric_alarm" "restore_job_failed" {
  alarm_name          = "${var.resource_prefix}-restore-job-failed"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "1"
  metric_name         = "NumberOfRestoreJobsFailed"
  namespace           = "AWS/Backup"
  period              = "300"
  statistic           = "Sum"
  threshold           = "0"
  alarm_description   = "This metric monitors failed restore jobs"
  alarm_actions       = [var.sns_topic_arn]
  
  dimensions = {
    BackupVaultName = aws_backup_vault.main.name
  }
  
  tags = local.common_tags
}

# Copy Job Failure Alarm (for cross-region backups)
resource "aws_cloudwatch_metric_alarm" "copy_job_failed" {
  count = var.enable_cross_region_backup ? 1 : 0
  
  alarm_name          = "${var.resource_prefix}-copy-job-failed"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "1"
  metric_name         = "NumberOfCopyJobsFailed"
  namespace           = "AWS/Backup"
  period              = "300"
  statistic           = "Sum"
  threshold           = "0"
  alarm_description   = "This metric monitors failed copy jobs"
  alarm_actions       = [var.sns_topic_arn]
  
  dimensions = {
    BackupVaultName = aws_backup_vault.main.name
  }
  
  tags = local.common_tags
}

# ==========================================
# LAMBDA FUNCTION FOR BACKUP VALIDATION
# ==========================================

resource "aws_lambda_function" "backup_validator" {
  count = var.enable_backup_validation ? 1 : 0
  
  filename         = "backup_validator.zip"
  function_name    = "${var.resource_prefix}-backup-validator"
  role            = aws_iam_role.lambda_backup_validator[0].arn
  handler         = "index.handler"
  source_code_hash = data.archive_file.backup_validator[0].output_base64sha256
  runtime         = "python3.9"
  timeout         = 300
  
  environment {
    variables = {
      BACKUP_VAULT_NAME = aws_backup_vault.main.name
      SNS_TOPIC_ARN     = var.sns_topic_arn
      ENVIRONMENT       = var.environment
    }
  }
  
  tags = merge(local.common_tags, {
    Name = "${var.resource_prefix}-backup-validator"
  })
}

# Lambda function package
data "archive_file" "backup_validator" {
  count = var.enable_backup_validation ? 1 : 0
  
  type        = "zip"
  output_path = "backup_validator.zip"
  
  source {
    content = templatefile("${path.module}/templates/backup_validator.py", {
      environment = var.environment
    })
    filename = "index.py"
  }
}

# IAM role for Lambda backup validator
resource "aws_iam_role" "lambda_backup_validator" {
  count = var.enable_backup_validation ? 1 : 0
  
  name = "${var.resource_prefix}-backup-validator-role"
  
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })
  
  tags = local.common_tags
}

resource "aws_iam_role_policy_attachment" "lambda_backup_validator_basic" {
  count = var.enable_backup_validation ? 1 : 0
  
  role       = aws_iam_role.lambda_backup_validator[0].name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_iam_role_policy" "lambda_backup_validator" {
  count = var.enable_backup_validation ? 1 : 0
  
  name = "${var.resource_prefix}-backup-validator-policy"
  role = aws_iam_role.lambda_backup_validator[0].id
  
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "backup:ListRecoveryPoints",
          "backup:DescribeRecoveryPoint",
          "backup:ListBackupJobs",
          "backup:DescribeBackupJob"
        ]
        Resource = "*"
      },
      {
        Effect = "Allow"
        Action = [
          "sns:Publish"
        ]
        Resource = var.sns_topic_arn
      }
    ]
  })
}

# EventBridge rule to trigger backup validation
resource "aws_cloudwatch_event_rule" "backup_validation" {
  count = var.enable_backup_validation ? 1 : 0
  
  name                = "${var.resource_prefix}-backup-validation"
  description         = "Trigger backup validation daily"
  schedule_expression = "rate(24 hours)"
  
  tags = local.common_tags
}

resource "aws_cloudwatch_event_target" "backup_validation" {
  count = var.enable_backup_validation ? 1 : 0
  
  rule      = aws_cloudwatch_event_rule.backup_validation[0].name
  target_id = "BackupValidationTarget"
  arn       = aws_lambda_function.backup_validator[0].arn
}

resource "aws_lambda_permission" "allow_eventbridge" {
  count = var.enable_backup_validation ? 1 : 0
  
  statement_id  = "AllowExecutionFromEventBridge"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.backup_validator[0].function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.backup_validation[0].arn
}

# ==========================================
# DISASTER RECOVERY RUNBOOK
# ==========================================

resource "local_file" "disaster_recovery_runbook" {
  content = templatefile("${path.module}/templates/disaster_recovery_runbook.md", {
    environment             = var.environment
    backup_vault_name      = aws_backup_vault.main.name
    cross_region_vault_name = var.enable_cross_region_backup ? aws_backup_vault.cross_region[0].name : ""
    backup_destination_region = var.backup_destination_region
    database_arn           = var.database_arn
    resource_prefix        = var.resource_prefix
  })
  filename = "${path.root}/../docs/disaster_recovery_runbook_${var.environment}.md"
}

# ==========================================
# BACKUP TESTING SCHEDULE
# ==========================================

resource "aws_cloudwatch_event_rule" "backup_test" {
  count = var.enable_backup_testing ? 1 : 0
  
  name                = "${var.resource_prefix}-backup-test"
  description         = "Schedule automated backup testing"
  schedule_expression = var.backup_test_schedule
  
  tags = local.common_tags
}

# ==========================================
# S3 BUCKET FOR BACKUP REPORTS
# ==========================================

resource "aws_s3_bucket" "backup_reports" {
  bucket        = "${var.resource_prefix}-backup-reports-${random_id.bucket_suffix.hex}"
  force_destroy = var.environment != "prod"
  
  tags = merge(local.common_tags, {
    Name = "${var.resource_prefix}-backup-reports"
  })
}

resource "random_id" "bucket_suffix" {
  byte_length = 4
}

resource "aws_s3_bucket_versioning" "backup_reports" {
  bucket = aws_s3_bucket.backup_reports.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_encryption" "backup_reports" {
  bucket = aws_s3_bucket.backup_reports.id
  
  server_side_encryption_configuration {
    rule {
      apply_server_side_encryption_by_default {
        kms_master_key_id = var.backup_vault_kms_key_arn
        sse_algorithm     = "aws:kms"
      }
    }
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "backup_reports" {
  bucket = aws_s3_bucket.backup_reports.id
  
  rule {
    id     = "cleanup_old_reports"
    status = "Enabled"
    
    expiration {
      days = 90
    }
    
    noncurrent_version_expiration {
      noncurrent_days = 30
    }
  }
}
