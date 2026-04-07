# 🛡️ ZDIMP Security Module Outputs
# Zero-trust security outputs for integration

# ==========================================
# KMS OUTPUTS
# ==========================================

output "kms_key_id" {
  description = "Main KMS key ID"
  value       = aws_kms_key.main.key_id
}

output "kms_key_arn" {
  description = "Main KMS key ARN"
  value       = aws_kms_key.main.arn
}

output "backup_kms_key_id" {
  description = "Backup KMS key ID"
  value       = aws_kms_key.backup.key_id
}

output "backup_kms_key_arn" {
  description = "Backup KMS key ARN"
  value       = aws_kms_key.backup.arn
}

# ==========================================
# IAM ROLE OUTPUTS
# ==========================================

output "ecs_execution_role_arn" {
  description = "ECS execution role ARN"
  value       = var.create_application_roles ? aws_iam_role.ecs_execution[0].arn : null
}

output "ecs_task_role_arn" {
  description = "ECS task role ARN"
  value       = var.create_application_roles ? aws_iam_role.ecs_task[0].arn : null
}

output "migration_role_arn" {
  description = "Migration role ARN"
  value       = var.create_migration_roles ? aws_iam_role.migration[0].arn : null
}

output "monitoring_role_arn" {
  description = "Monitoring role ARN"
  value       = var.create_monitoring_roles ? aws_iam_role.monitoring[0].arn : null
}

output "rds_monitoring_role_arn" {
  description = "RDS monitoring role ARN"
  value       = var.create_monitoring_roles ? aws_iam_role.monitoring[0].arn : null
}

output "codebuild_role_arn" {
  description = "CodeBuild role ARN"
  value       = aws_iam_role.codebuild.arn
}

output "codepipeline_role_arn" {
  description = "CodePipeline role ARN"
  value       = aws_iam_role.codepipeline.arn
}

# ==========================================
# SECURITY GROUP OUTPUTS
# ==========================================

output "application_security_group_id" {
  description = "Application security group ID"
  value       = aws_security_group.application.id
}

output "load_balancer_security_group_id" {
  description = "Load balancer security group ID"
  value       = aws_security_group.load_balancer.id
}

# ==========================================
# SSL CERTIFICATE OUTPUTS
# ==========================================

output "certificate_arn" {
  description = "SSL certificate ARN"
  value       = var.domain_name != "" ? aws_acm_certificate.main[0].arn : null
}

output "certificate_domain_validation_options" {
  description = "Certificate domain validation options"
  value       = var.domain_name != "" ? aws_acm_certificate.main[0].domain_validation_options : null
}

# ==========================================
# WAF OUTPUTS
# ==========================================

output "waf_web_acl_arn" {
  description = "WAF Web ACL ARN"
  value       = var.enable_waf ? aws_wafv2_web_acl.main[0].arn : null
}

output "waf_web_acl_id" {
  description = "WAF Web ACL ID"
  value       = var.enable_waf ? aws_wafv2_web_acl.main[0].id : null
}

# ==========================================
# SECRETS MANAGER OUTPUTS
# ==========================================

output "application_secrets_arn" {
  description = "Application secrets ARN"
  value       = var.enable_secrets_manager ? aws_secretsmanager_secret.app_secrets[0].arn : null
}

output "database_secret_arn" {
  description = "Database secret ARN (placeholder for integration)"
  value       = var.enable_secrets_manager ? aws_secretsmanager_secret.app_secrets[0].arn : null
}

# ==========================================
# SECURITY SUMMARY
# ==========================================

output "security_summary" {
  description = "Summary of security resources created"
  value = {
    kms_keys_created           = 2
    iam_roles_created         = 4 + (var.create_application_roles ? 2 : 0) + (var.create_migration_roles ? 1 : 0) + (var.create_monitoring_roles ? 1 : 0)
    security_groups_created   = 2
    ssl_certificate_created   = var.domain_name != "" ? true : false
    waf_enabled              = var.enable_waf
    secrets_manager_enabled  = var.enable_secrets_manager
  }
}
