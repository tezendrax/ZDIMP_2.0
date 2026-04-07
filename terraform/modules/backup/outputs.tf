# 💾 ZDIMP Backup Module Outputs
# Disaster recovery and backup outputs

# ==========================================
# BACKUP VAULT OUTPUTS
# ==========================================

output "backup_vault_name" {
  description = "Backup vault name"
  value       = aws_backup_vault.main.name
}

output "backup_vault_arn" {
  description = "Backup vault ARN"
  value       = aws_backup_vault.main.arn
}

output "backup_vault_recovery_points" {
  description = "Backup vault recovery points count"
  value       = aws_backup_vault.main.recovery_points
}

output "cross_region_backup_vault_name" {
  description = "Cross-region backup vault name"
  value       = var.enable_cross_region_backup ? aws_backup_vault.cross_region[0].name : null
}

output "cross_region_backup_vault_arn" {
  description = "Cross-region backup vault ARN"
  value       = var.enable_cross_region_backup ? aws_backup_vault.cross_region[0].arn : null
}

# ==========================================
# BACKUP PLAN OUTPUTS
# ==========================================

output "backup_plan_id" {
  description = "Backup plan ID"
  value       = aws_backup_plan.main.id
}

output "backup_plan_arn" {
  description = "Backup plan ARN"
  value       = aws_backup_plan.main.arn
}

output "backup_plan_version" {
  description = "Backup plan version"
  value       = aws_backup_plan.main.version
}

# ==========================================
# BACKUP SELECTION OUTPUTS
# ==========================================

output "database_backup_selection_id" {
  description = "Database backup selection ID"
  value       = aws_backup_selection.database.id
}

output "efs_backup_selection_id" {
  description = "EFS backup selection ID"
  value       = length(aws_backup_selection.efs) > 0 ? aws_backup_selection.efs[0].id : null
}

# ==========================================
# IAM ROLE OUTPUTS
# ==========================================

output "backup_role_arn" {
  description = "Backup service role ARN"
  value       = aws_iam_role.backup_role.arn
}

output "backup_role_name" {
  description = "Backup service role name"
  value       = aws_iam_role.backup_role.name
}

# ==========================================
# MONITORING OUTPUTS
# ==========================================

output "backup_alarms" {
  description = "Backup CloudWatch alarm ARNs"
  value = {
    backup_job_failed  = aws_cloudwatch_metric_alarm.backup_job_failed.arn
    restore_job_failed = aws_cloudwatch_metric_alarm.restore_job_failed.arn
    copy_job_failed    = var.enable_cross_region_backup ? aws_cloudwatch_metric_alarm.copy_job_failed[0].arn : null
  }
}

# ==========================================
# LAMBDA FUNCTION OUTPUTS
# ==========================================

output "backup_validator_function_name" {
  description = "Backup validator Lambda function name"
  value       = var.enable_backup_validation ? aws_lambda_function.backup_validator[0].function_name : null
}

output "backup_validator_function_arn" {
  description = "Backup validator Lambda function ARN"
  value       = var.enable_backup_validation ? aws_lambda_function.backup_validator[0].arn : null
}

# ==========================================
# S3 BUCKET OUTPUTS
# ==========================================

output "backup_reports_bucket_name" {
  description = "Backup reports S3 bucket name"
  value       = aws_s3_bucket.backup_reports.id
}

output "backup_reports_bucket_arn" {
  description = "Backup reports S3 bucket ARN"
  value       = aws_s3_bucket.backup_reports.arn
}

# ==========================================
# EVENTBRIDGE OUTPUTS
# ==========================================

output "backup_validation_rule_name" {
  description = "Backup validation EventBridge rule name"
  value       = var.enable_backup_validation ? aws_cloudwatch_event_rule.backup_validation[0].name : null
}

output "backup_test_rule_name" {
  description = "Backup test EventBridge rule name"
  value       = var.enable_backup_testing ? aws_cloudwatch_event_rule.backup_test[0].name : null
}

# ==========================================
# DISASTER RECOVERY OUTPUTS
# ==========================================

output "disaster_recovery_runbook_path" {
  description = "Path to disaster recovery runbook"
  value       = "${path.root}/../docs/disaster_recovery_runbook_${var.environment}.md"
}

output "backup_configuration" {
  description = "Backup configuration summary"
  value = {
    backup_schedule           = var.backup_schedule
    retention_period         = var.backup_retention_period
    cross_region_enabled     = var.enable_cross_region_backup
    destination_region       = var.backup_destination_region
    validation_enabled       = var.enable_backup_validation
    testing_enabled         = var.enable_backup_testing
  }
}

# ==========================================
# RECOVERY COMMANDS
# ==========================================

output "recovery_commands" {
  description = "Common recovery commands"
  value = {
    list_recovery_points = "aws backup list-recovery-points-by-backup-vault --backup-vault-name ${aws_backup_vault.main.name}"
    describe_backup_job  = "aws backup describe-backup-job --backup-job-id <JOB_ID>"
    start_restore_job    = "aws backup start-restore-job --recovery-point-arn <RECOVERY_POINT_ARN> --metadata <METADATA> --iam-role-arn ${aws_iam_role.backup_role.arn}"
    list_backup_jobs     = "aws backup list-backup-jobs --by-backup-vault-name ${aws_backup_vault.main.name}"
  }
}

# ==========================================
# COMPLIANCE INFORMATION
# ==========================================

output "compliance_information" {
  description = "Backup compliance information"
  value = {
    encryption_enabled     = true
    cross_region_enabled   = var.enable_cross_region_backup
    vault_lock_enabled     = var.environment == "prod"
    automated_testing      = var.enable_backup_testing
    monitoring_enabled     = true
    notification_enabled   = true
    retention_policy       = "${var.backup_retention_period} days"
  }
}

# ==========================================
# BACKUP SUMMARY
# ==========================================

output "backup_summary" {
  description = "Summary of backup resources created"
  value = {
    backup_vaults_created        = var.enable_cross_region_backup ? 2 : 1
    backup_plans_created         = 1
    backup_selections_created    = length(var.efs_file_system_arns) > 0 ? 2 : 1
    iam_roles_created           = 1 + (var.enable_backup_validation ? 1 : 0)
    lambda_functions_created    = var.enable_backup_validation ? 1 : 0
    cloudwatch_alarms_created   = var.enable_cross_region_backup ? 3 : 2
    s3_buckets_created          = 1
    eventbridge_rules_created   = (var.enable_backup_validation ? 1 : 0) + (var.enable_backup_testing ? 1 : 0)
    vault_lock_configured       = var.environment == "prod"
    notifications_configured    = true
  }
}
