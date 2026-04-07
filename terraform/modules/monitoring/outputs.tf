# 📊 ZDIMP Monitoring Module Outputs
# Comprehensive monitoring outputs for integration

# ==========================================
# LOG GROUP OUTPUTS
# ==========================================

output "application_log_group_name" {
  description = "Application log group name"
  value       = aws_cloudwatch_log_group.application.name
}

output "application_log_group_arn" {
  description = "Application log group ARN"
  value       = aws_cloudwatch_log_group.application.arn
}

output "database_log_group_name" {
  description = "Database log group name"
  value       = aws_cloudwatch_log_group.database.name
}

output "database_log_group_arn" {
  description = "Database log group ARN"
  value       = aws_cloudwatch_log_group.database.arn
}

output "migration_log_group_name" {
  description = "Migration log group name"
  value       = aws_cloudwatch_log_group.migration.name
}

output "migration_log_group_arn" {
  description = "Migration log group ARN"
  value       = aws_cloudwatch_log_group.migration.arn
}

output "infrastructure_log_group_name" {
  description = "Infrastructure log group name"
  value       = aws_cloudwatch_log_group.infrastructure.name
}

output "infrastructure_log_group_arn" {
  description = "Infrastructure log group ARN"
  value       = aws_cloudwatch_log_group.infrastructure.arn
}

# ==========================================
# SNS TOPIC OUTPUTS
# ==========================================

output "sns_topic_arn" {
  description = "General notifications SNS topic ARN"
  value       = aws_sns_topic.notifications.arn
}

output "critical_alerts_topic_arn" {
  description = "Critical alerts SNS topic ARN"
  value       = aws_sns_topic.critical_alerts.arn
}

output "deployment_notifications_topic_arn" {
  description = "Deployment notifications SNS topic ARN"
  value       = aws_sns_topic.deployment_notifications.arn
}

# ==========================================
# DASHBOARD OUTPUTS
# ==========================================

output "executive_dashboard_url" {
  description = "Executive dashboard URL"
  value = var.create_dashboards ? "https://${data.aws_region.current.name}.console.aws.amazon.com/cloudwatch/home?region=${data.aws_region.current.name}#dashboards:name=${aws_cloudwatch_dashboard.executive[0].dashboard_name}" : null
}

output "operations_dashboard_url" {
  description = "Operations dashboard URL"
  value = var.create_dashboards ? "https://${data.aws_region.current.name}.console.aws.amazon.com/cloudwatch/home?region=${data.aws_region.current.name}#dashboards:name=${aws_cloudwatch_dashboard.operations[0].dashboard_name}" : null
}

output "dashboard_url" {
  description = "Main dashboard URL (alias for executive dashboard)"
  value = var.create_dashboards ? "https://${data.aws_region.current.name}.console.aws.amazon.com/cloudwatch/home?region=${data.aws_region.current.name}#dashboards:name=${aws_cloudwatch_dashboard.executive[0].dashboard_name}" : null
}

# ==========================================
# ALARM OUTPUTS
# ==========================================

output "application_alarms" {
  description = "Application alarm ARNs"
  value = var.enable_application_alarms ? {
    high_response_time = aws_cloudwatch_metric_alarm.high_response_time[0].arn
    high_error_rate    = aws_cloudwatch_metric_alarm.high_error_rate[0].arn
    ecs_cpu_high      = aws_cloudwatch_metric_alarm.ecs_cpu_high[0].arn
    ecs_memory_high   = aws_cloudwatch_metric_alarm.ecs_memory_high[0].arn
  } : {}
}

output "infrastructure_alarms" {
  description = "Infrastructure alarm ARNs"
  value = var.enable_infrastructure_alarms ? {
    vpc_flow_logs_error = aws_cloudwatch_metric_alarm.vpc_flow_logs_error[0].arn
  } : {}
}

output "composite_alarms" {
  description = "Composite alarm ARNs"
  value = var.enable_application_alarms ? {
    application_health = aws_cloudwatch_composite_alarm.application_health[0].arn
  } : {}
}

# ==========================================
# METRIC FILTER OUTPUTS
# ==========================================

output "custom_metrics" {
  description = "Custom metric filter information"
  value = {
    migration_progress = aws_cloudwatch_log_metric_filter.migration_progress.name
    migration_errors   = aws_cloudwatch_log_metric_filter.migration_errors.name
    app_performance    = aws_cloudwatch_log_metric_filter.app_performance.name
  }
}

# ==========================================
# X-RAY OUTPUTS
# ==========================================

output "xray_sampling_rule" {
  description = "X-Ray sampling rule ARN"
  value = var.enable_xray_tracing ? aws_xray_sampling_rule.main[0].arn : null
}

# ==========================================
# INSIGHTS QUERIES
# ==========================================

output "insights_queries" {
  description = "CloudWatch Insights query information"
  value = {
    error_analysis       = aws_cloudwatch_query_definition.error_analysis.name
    performance_analysis = aws_cloudwatch_query_definition.performance_analysis.name
    migration_analysis   = aws_cloudwatch_query_definition.migration_analysis.name
  }
}

# ==========================================
# EVENTBRIDGE OUTPUTS
# ==========================================

output "eventbridge_rules" {
  description = "EventBridge rule information"
  value = {
    ecs_task_state_change = aws_cloudwatch_event_rule.ecs_task_state_change.name
    rds_events           = aws_cloudwatch_event_rule.rds_events.name
  }
}

# ==========================================
# MONITORING SUMMARY
# ==========================================

output "monitoring_summary" {
  description = "Summary of monitoring resources created"
  value = {
    log_groups_created     = 4
    sns_topics_created     = 3
    dashboards_created     = var.create_dashboards ? 2 : 0
    alarms_created        = (var.enable_application_alarms ? 4 : 0) + (var.enable_infrastructure_alarms ? 1 : 0)
    composite_alarms_created = var.enable_application_alarms ? 1 : 0
    metric_filters_created = 3
    xray_enabled          = var.enable_xray_tracing
    insights_queries_created = 3
    eventbridge_rules_created = 2
  }
}
