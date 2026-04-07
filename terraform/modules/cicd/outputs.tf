# 🔄 ZDIMP CI/CD Module Outputs
# CI/CD pipeline outputs for integration

# ==========================================
# CODEBUILD OUTPUTS
# ==========================================

output "codebuild_project_name" {
  description = "CodeBuild project name"
  value       = aws_codebuild_project.app.name
}

output "codebuild_project_arn" {
  description = "CodeBuild project ARN"
  value       = aws_codebuild_project.app.arn
}

output "codebuild_log_group_name" {
  description = "CodeBuild log group name"
  value       = aws_cloudwatch_log_group.codebuild.name
}

# ==========================================
# CODEPIPELINE OUTPUTS
# ==========================================

output "codepipeline_name" {
  description = "CodePipeline name"
  value       = aws_codepipeline.main.name
}

output "codepipeline_arn" {
  description = "CodePipeline ARN"
  value       = aws_codepipeline.main.arn
}

output "codepipeline_url" {
  description = "CodePipeline console URL"
  value       = "https://${data.aws_region.current.name}.console.aws.amazon.com/codesuite/codepipeline/pipelines/${aws_codepipeline.main.name}/view"
}

# ==========================================
# ECR OUTPUTS
# ==========================================

output "ecr_repository_url" {
  description = "ECR repository URL"
  value       = var.ecr_repository_url != "" ? var.ecr_repository_url : (length(aws_ecr_repository.app) > 0 ? aws_ecr_repository.app[0].repository_url : "")
}

output "ecr_repository_arn" {
  description = "ECR repository ARN"
  value       = length(aws_ecr_repository.app) > 0 ? aws_ecr_repository.app[0].arn : ""
}

output "ecr_repository_name" {
  description = "ECR repository name"
  value       = length(aws_ecr_repository.app) > 0 ? aws_ecr_repository.app[0].name : ""
}

# ==========================================
# S3 ARTIFACTS OUTPUTS
# ==========================================

output "artifacts_bucket_name" {
  description = "S3 artifacts bucket name"
  value       = aws_s3_bucket.artifacts.id
}

output "artifacts_bucket_arn" {
  description = "S3 artifacts bucket ARN"
  value       = aws_s3_bucket.artifacts.arn
}

# ==========================================
# WEBHOOK OUTPUTS
# ==========================================

output "github_webhook_url" {
  description = "GitHub webhook URL"
  value       = var.enable_github_source ? aws_codepipeline_webhook.github[0].url : null
}

output "github_webhook_secret" {
  description = "GitHub webhook secret"
  value       = var.enable_github_source ? var.github_webhook_secret : null
  sensitive   = true
}

# ==========================================
# CLOUDWATCH OUTPUTS
# ==========================================

output "pipeline_alarms" {
  description = "Pipeline CloudWatch alarm ARNs"
  value = {
    pipeline_failures = aws_cloudwatch_metric_alarm.pipeline_failures.arn
    build_failures   = aws_cloudwatch_metric_alarm.build_failures.arn
  }
}

output "event_rules" {
  description = "EventBridge rule information"
  value = {
    pipeline_state_change = aws_cloudwatch_event_rule.pipeline_state_change.name
    build_state_change   = aws_cloudwatch_event_rule.build_state_change.name
  }
}

# ==========================================
# LAMBDA OUTPUTS
# ==========================================

output "deployment_handler_function_name" {
  description = "Deployment handler Lambda function name"
  value       = var.enable_custom_deployment ? aws_lambda_function.deployment_handler[0].function_name : null
}

output "deployment_handler_function_arn" {
  description = "Deployment handler Lambda function ARN"
  value       = var.enable_custom_deployment ? aws_lambda_function.deployment_handler[0].arn : null
}

# ==========================================
# DEPLOYMENT INFORMATION
# ==========================================

output "deployment_commands" {
  description = "Commands to trigger deployment"
  value = {
    start_pipeline = "aws codepipeline start-pipeline-execution --name ${aws_codepipeline.main.name}"
    start_build    = "aws codebuild start-build --project-name ${aws_codebuild_project.app.name}"
    get_pipeline_status = "aws codepipeline get-pipeline-state --name ${aws_codepipeline.main.name}"
    get_build_status = "aws codebuild batch-get-builds --ids $(aws codebuild list-builds-for-project --project-name ${aws_codebuild_project.app.name} --query 'ids[0]' --output text)"
  }
}

# ==========================================
# BUILDSPEC INFORMATION
# ==========================================

output "buildspec_location" {
  description = "Location of generated buildspec file"
  value       = "${path.root}/../buildspec.yml"
}

output "deploy_script_location" {
  description = "Location of deployment script"
  value       = "${path.root}/../scripts/deploy.sh"
}

# ==========================================
# INTEGRATION INFORMATION
# ==========================================

output "pipeline_integration" {
  description = "Pipeline integration information for application"
  value = {
    pipeline_name     = aws_codepipeline.main.name
    build_project     = aws_codebuild_project.app.name
    ecr_repository    = var.ecr_repository_url != "" ? var.ecr_repository_url : (length(aws_ecr_repository.app) > 0 ? aws_ecr_repository.app[0].repository_url : "")
    artifacts_bucket  = aws_s3_bucket.artifacts.id
    github_enabled    = var.enable_github_source
    manual_approval   = var.enable_manual_approval
    custom_deployment = var.enable_custom_deployment
  }
}

# ==========================================
# CI/CD SUMMARY
# ==========================================

output "cicd_summary" {
  description = "Summary of CI/CD resources created"
  value = {
    codebuild_project_created  = true
    codepipeline_created      = true
    ecr_repository_created    = length(aws_ecr_repository.app) > 0
    artifacts_bucket_created  = true
    github_webhook_created    = var.enable_github_source
    lambda_handler_created    = var.enable_custom_deployment
    alarms_created           = 2
    event_rules_created      = 2
    buildspec_generated      = true
    deploy_script_generated  = true
  }
}
