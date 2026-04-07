# 🚀 ZDIMP Application Module Outputs
# Application hosting outputs for integration

# ==========================================
# ECR OUTPUTS
# ==========================================

output "ecr_repository_url" {
  description = "ECR repository URL"
  value       = aws_ecr_repository.app.repository_url
}

output "ecr_repository_arn" {
  description = "ECR repository ARN"
  value       = aws_ecr_repository.app.arn
}

# ==========================================
# ECS OUTPUTS
# ==========================================

output "ecs_cluster_name" {
  description = "ECS cluster name"
  value       = aws_ecs_cluster.main.name
}

output "ecs_cluster_arn" {
  description = "ECS cluster ARN"
  value       = aws_ecs_cluster.main.arn
}

output "ecs_service_name" {
  description = "ECS service name"
  value       = aws_ecs_service.app.name
}

output "ecs_service_arn" {
  description = "ECS service ARN"
  value       = aws_ecs_service.app.id
}

output "ecs_task_definition_arn" {
  description = "ECS task definition ARN"
  value       = aws_ecs_task_definition.app.arn
}

# ==========================================
# LOAD BALANCER OUTPUTS
# ==========================================

output "load_balancer_arn" {
  description = "Application Load Balancer ARN"
  value       = aws_lb.main.arn
}

output "load_balancer_dns_name" {
  description = "Application Load Balancer DNS name"
  value       = aws_lb.main.dns_name
}

output "load_balancer_zone_id" {
  description = "Application Load Balancer hosted zone ID"
  value       = aws_lb.main.zone_id
}

output "target_group_arn" {
  description = "Target group ARN"
  value       = aws_lb_target_group.app.arn
}

output "target_group_name" {
  description = "Target group name"
  value       = aws_lb_target_group.app.name
}

# ==========================================
# CLOUDFRONT OUTPUTS
# ==========================================

output "cloudfront_distribution_id" {
  description = "CloudFront distribution ID"
  value       = var.enable_cdn ? aws_cloudfront_distribution.main[0].id : null
}

output "cloudfront_distribution_arn" {
  description = "CloudFront distribution ARN"
  value       = var.enable_cdn ? aws_cloudfront_distribution.main[0].arn : null
}

output "cloudfront_domain_name" {
  description = "CloudFront distribution domain name"
  value       = var.enable_cdn ? aws_cloudfront_distribution.main[0].domain_name : null
}

output "cloudfront_hosted_zone_id" {
  description = "CloudFront distribution hosted zone ID"
  value       = var.enable_cdn ? aws_cloudfront_distribution.main[0].hosted_zone_id : null
}

# ==========================================
# AUTO SCALING OUTPUTS
# ==========================================

output "autoscaling_target_arn" {
  description = "Auto scaling target ARN"
  value       = aws_appautoscaling_target.ecs_target.arn
}

output "autoscaling_policies" {
  description = "Auto scaling policy ARNs"
  value = {
    cpu_policy      = aws_appautoscaling_policy.ecs_policy_cpu.arn
    memory_policy   = aws_appautoscaling_policy.ecs_policy_memory.arn
    requests_policy = aws_appautoscaling_policy.ecs_policy_requests.arn
  }
}

# ==========================================
# LOGGING OUTPUTS
# ==========================================

output "log_group_name" {
  description = "Application log group name"
  value       = aws_cloudwatch_log_group.app.name
}

output "log_group_arn" {
  description = "Application log group ARN"
  value       = aws_cloudwatch_log_group.app.arn
}

output "exec_log_group_name" {
  description = "ECS exec log group name"
  value       = aws_cloudwatch_log_group.ecs_exec.name
}

# ==========================================
# S3 OUTPUTS
# ==========================================

output "alb_logs_bucket_name" {
  description = "ALB access logs S3 bucket name"
  value       = aws_s3_bucket.alb_logs.id
}

output "alb_logs_bucket_arn" {
  description = "ALB access logs S3 bucket ARN"
  value       = aws_s3_bucket.alb_logs.arn
}

# ==========================================
# ROUTE 53 OUTPUTS
# ==========================================

output "route53_record_name" {
  description = "Route 53 record name"
  value       = var.domain_name != "" && var.hosted_zone_id != "" ? aws_route53_record.main[0].name : null
}

output "route53_record_fqdn" {
  description = "Route 53 record FQDN"
  value       = var.domain_name != "" && var.hosted_zone_id != "" ? aws_route53_record.main[0].fqdn : null
}

# ==========================================
# APPLICATION ENDPOINTS
# ==========================================

output "application_url" {
  description = "Application URL"
  value = var.domain_name != "" ? (
    var.certificate_arn != "" ? "https://${var.domain_name}" : "http://${var.domain_name}"
  ) : (
    var.certificate_arn != "" ? "https://${aws_lb.main.dns_name}" : "http://${aws_lb.main.dns_name}"
  )
}

output "health_check_url" {
  description = "Health check URL"
  value = var.domain_name != "" ? (
    var.certificate_arn != "" ? "https://${var.domain_name}/health" : "http://${var.domain_name}/health"
  ) : (
    var.certificate_arn != "" ? "https://${aws_lb.main.dns_name}/health" : "http://${aws_lb.main.dns_name}/health"
  )
}

# ==========================================
# CAPACITY INFORMATION
# ==========================================

output "capacity_configuration" {
  description = "ECS service capacity configuration"
  value = {
    min_capacity     = var.min_capacity
    max_capacity     = var.max_capacity
    desired_capacity = var.desired_capacity
    current_capacity = aws_ecs_service.app.desired_count
  }
}

# ==========================================
# APPLICATION SUMMARY
# ==========================================

output "application_summary" {
  description = "Summary of application resources created"
  value = {
    ecr_repository_created     = true
    ecs_cluster_created       = true
    ecs_service_created       = true
    load_balancer_created     = true
    target_group_created      = true
    cloudfront_created        = var.enable_cdn
    route53_record_created    = var.domain_name != "" && var.hosted_zone_id != ""
    autoscaling_enabled       = true
    ssl_enabled              = var.certificate_arn != ""
    custom_domain_configured = var.domain_name != ""
  }
}
