# 📊 ZDIMP Monitoring Module - Comprehensive Observability Stack
# Enterprise-grade monitoring with AI-powered insights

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
    Module = "monitoring"
  })
}

# ==========================================
# CLOUDWATCH LOG GROUPS
# ==========================================

# Application Log Group
resource "aws_cloudwatch_log_group" "application" {
  name              = "/aws/ecs/${var.resource_prefix}-app"
  retention_in_days = var.log_retention_in_days
  
  tags = merge(local.common_tags, {
    Name = "${var.resource_prefix}-application-logs"
    Type = "Application"
  })
}

# Database Log Group
resource "aws_cloudwatch_log_group" "database" {
  name              = "/aws/rds/${var.resource_prefix}-database"
  retention_in_days = var.log_retention_in_days
  
  tags = merge(local.common_tags, {
    Name = "${var.resource_prefix}-database-logs"
    Type = "Database"
  })
}

# Migration Log Group
resource "aws_cloudwatch_log_group" "migration" {
  name              = "/aws/ecs/${var.resource_prefix}-migration"
  retention_in_days = var.log_retention_in_days
  
  tags = merge(local.common_tags, {
    Name = "${var.resource_prefix}-migration-logs"
    Type = "Migration"
  })
}

# Infrastructure Log Group
resource "aws_cloudwatch_log_group" "infrastructure" {
  name              = "/aws/infrastructure/${var.resource_prefix}"
  retention_in_days = var.log_retention_in_days
  
  tags = merge(local.common_tags, {
    Name = "${var.resource_prefix}-infrastructure-logs"
    Type = "Infrastructure"
  })
}

# ==========================================
# SNS TOPICS FOR NOTIFICATIONS
# ==========================================

# General Notifications Topic
resource "aws_sns_topic" "notifications" {
  name = "${var.resource_prefix}-notifications"
  
  tags = local.common_tags
}

# Critical Alerts Topic
resource "aws_sns_topic" "critical_alerts" {
  name = "${var.resource_prefix}-critical-alerts"
  
  tags = merge(local.common_tags, {
    Priority = "Critical"
  })
}

# Deployment Notifications Topic
resource "aws_sns_topic" "deployment_notifications" {
  name = "${var.resource_prefix}-deployment-notifications"
  
  tags = merge(local.common_tags, {
    Type = "Deployment"
  })
}

# ==========================================
# SNS SUBSCRIPTIONS
# ==========================================

# Email subscription for notifications
resource "aws_sns_topic_subscription" "email_notifications" {
  count = var.notification_email != "" ? 1 : 0
  
  topic_arn = aws_sns_topic.notifications.arn
  protocol  = "email"
  endpoint  = var.notification_email
}

# Email subscription for critical alerts
resource "aws_sns_topic_subscription" "email_critical" {
  count = var.notification_email != "" ? 1 : 0
  
  topic_arn = aws_sns_topic.critical_alerts.arn
  protocol  = "email"
  endpoint  = var.notification_email
}

# Slack webhook for notifications (if provided)
resource "aws_sns_topic_subscription" "slack_notifications" {
  count = var.slack_webhook_url != "" ? 1 : 0
  
  topic_arn = aws_sns_topic.notifications.arn
  protocol  = "https"
  endpoint  = var.slack_webhook_url
}

# ==========================================
# CLOUDWATCH DASHBOARDS
# ==========================================

# Executive Dashboard
resource "aws_cloudwatch_dashboard" "executive" {
  count = var.create_dashboards ? 1 : 0
  
  dashboard_name = "${var.resource_prefix}-executive-dashboard"
  
  dashboard_body = jsonencode({
    widgets = [
      {
        type   = "metric"
        x      = 0
        y      = 0
        width  = 12
        height = 6
        
        properties = {
          metrics = [
            ["AWS/ApplicationELB", "TargetResponseTime", "LoadBalancer", "${var.resource_prefix}-alb"],
            [".", "RequestCount", ".", "."],
            [".", "HTTPCode_Target_2XX_Count", ".", "."],
            [".", "HTTPCode_Target_4XX_Count", ".", "."],
            [".", "HTTPCode_Target_5XX_Count", ".", "."]
          ]
          view    = "timeSeries"
          stacked = false
          region  = local.region
          title   = "Application Performance Overview"
          period  = 300
        }
      },
      {
        type   = "metric"
        x      = 0
        y      = 6
        width  = 12
        height = 6
        
        properties = {
          metrics = [
            ["AWS/RDS", "CPUUtilization", "DBInstanceIdentifier", "${var.resource_prefix}-database"],
            [".", "DatabaseConnections", ".", "."],
            [".", "ReadLatency", ".", "."],
            [".", "WriteLatency", ".", "."]
          ]
          view    = "timeSeries"
          stacked = false
          region  = local.region
          title   = "Database Performance"
          period  = 300
        }
      }
    ]
  })
  
  tags = local.common_tags
}

# Operations Dashboard
resource "aws_cloudwatch_dashboard" "operations" {
  count = var.create_dashboards ? 1 : 0
  
  dashboard_name = "${var.resource_prefix}-operations-dashboard"
  
  dashboard_body = jsonencode({
    widgets = [
      {
        type   = "metric"
        x      = 0
        y      = 0
        width  = 8
        height = 6
        
        properties = {
          metrics = [
            ["AWS/ECS", "CPUUtilization", "ServiceName", "${var.resource_prefix}-service", "ClusterName", "${var.resource_prefix}-cluster"],
            [".", "MemoryUtilization", ".", ".", ".", "."]
          ]
          view    = "timeSeries"
          stacked = false
          region  = local.region
          title   = "ECS Service Metrics"
          period  = 300
        }
      },
      {
        type   = "log"
        x      = 8
        y      = 0
        width  = 16
        height = 6
        
        properties = {
          query   = "SOURCE '/aws/ecs/${var.resource_prefix}-app' | fields @timestamp, @message | sort @timestamp desc | limit 100"
          region  = local.region
          title   = "Recent Application Logs"
        }
      }
    ]
  })
  
  tags = local.common_tags
}

# ==========================================
# APPLICATION ALARMS
# ==========================================

# High Response Time Alarm
resource "aws_cloudwatch_metric_alarm" "high_response_time" {
  count = var.enable_application_alarms ? 1 : 0
  
  alarm_name          = "${var.resource_prefix}-high-response-time"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "2"
  metric_name         = "TargetResponseTime"
  namespace           = "AWS/ApplicationELB"
  period              = "300"
  statistic           = "Average"
  threshold           = "2"
  alarm_description   = "This metric monitors application response time"
  alarm_actions       = [aws_sns_topic.notifications.arn]
  ok_actions          = [aws_sns_topic.notifications.arn]
  
  dimensions = {
    LoadBalancer = "${var.resource_prefix}-alb"
  }
  
  tags = local.common_tags
}

# High Error Rate Alarm
resource "aws_cloudwatch_metric_alarm" "high_error_rate" {
  count = var.enable_application_alarms ? 1 : 0
  
  alarm_name          = "${var.resource_prefix}-high-error-rate"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "2"
  metric_name         = "HTTPCode_Target_5XX_Count"
  namespace           = "AWS/ApplicationELB"
  period              = "300"
  statistic           = "Sum"
  threshold           = "10"
  alarm_description   = "This metric monitors application error rate"
  alarm_actions       = [aws_sns_topic.critical_alerts.arn]
  
  dimensions = {
    LoadBalancer = "${var.resource_prefix}-alb"
  }
  
  tags = local.common_tags
}

# ECS Service CPU Utilization
resource "aws_cloudwatch_metric_alarm" "ecs_cpu_high" {
  count = var.enable_application_alarms ? 1 : 0
  
  alarm_name          = "${var.resource_prefix}-ecs-cpu-high"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "2"
  metric_name         = "CPUUtilization"
  namespace           = "AWS/ECS"
  period              = "300"
  statistic           = "Average"
  threshold           = "80"
  alarm_description   = "This metric monitors ECS service CPU utilization"
  alarm_actions       = [aws_sns_topic.notifications.arn]
  
  dimensions = {
    ServiceName = "${var.resource_prefix}-service"
    ClusterName = "${var.resource_prefix}-cluster"
  }
  
  tags = local.common_tags
}

# ECS Service Memory Utilization
resource "aws_cloudwatch_metric_alarm" "ecs_memory_high" {
  count = var.enable_application_alarms ? 1 : 0
  
  alarm_name          = "${var.resource_prefix}-ecs-memory-high"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "2"
  metric_name         = "MemoryUtilization"
  namespace           = "AWS/ECS"
  period              = "300"
  statistic           = "Average"
  threshold           = "80"
  alarm_description   = "This metric monitors ECS service memory utilization"
  alarm_actions       = [aws_sns_topic.notifications.arn]
  
  dimensions = {
    ServiceName = "${var.resource_prefix}-service"
    ClusterName = "${var.resource_prefix}-cluster"
  }
  
  tags = local.common_tags
}

# ==========================================
# INFRASTRUCTURE ALARMS
# ==========================================

# VPC Flow Logs Error Alarm
resource "aws_cloudwatch_metric_alarm" "vpc_flow_logs_error" {
  count = var.enable_infrastructure_alarms ? 1 : 0
  
  alarm_name          = "${var.resource_prefix}-vpc-flow-logs-error"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "1"
  metric_name         = "ErrorCount"
  namespace           = "AWS/Logs"
  period              = "300"
  statistic           = "Sum"
  threshold           = "5"
  alarm_description   = "This metric monitors VPC flow logs errors"
  alarm_actions       = [aws_sns_topic.notifications.arn]
  
  tags = local.common_tags
}

# ==========================================
# CUSTOM METRICS
# ==========================================

# Migration Progress Metric
resource "aws_cloudwatch_log_metric_filter" "migration_progress" {
  name           = "${var.resource_prefix}-migration-progress"
  log_group_name = aws_cloudwatch_log_group.migration.name
  pattern        = "[timestamp, request_id, level=\"INFO\", message=\"Migration progress:*\", progress]"
  
  metric_transformation {
    name      = "MigrationProgress"
    namespace = "ZDIMP/Migration"
    value     = "$progress"
  }
}

# Migration Error Metric
resource "aws_cloudwatch_log_metric_filter" "migration_errors" {
  name           = "${var.resource_prefix}-migration-errors"
  log_group_name = aws_cloudwatch_log_group.migration.name
  pattern        = "[timestamp, request_id, level=\"ERROR\", ...]"
  
  metric_transformation {
    name      = "MigrationErrors"
    namespace = "ZDIMP/Migration"
    value     = "1"
  }
}

# Application Performance Metric
resource "aws_cloudwatch_log_metric_filter" "app_performance" {
  name           = "${var.resource_prefix}-app-performance"
  log_group_name = aws_cloudwatch_log_group.application.name
  pattern        = "[timestamp, request_id, level, message=\"Request completed\", duration]"
  
  metric_transformation {
    name      = "RequestDuration"
    namespace = "ZDIMP/Application"
    value     = "$duration"
  }
}

# ==========================================
# X-RAY TRACING
# ==========================================

# X-Ray Sampling Rule
resource "aws_xray_sampling_rule" "main" {
  count = var.enable_xray_tracing ? 1 : 0
  
  rule_name      = "${var.resource_prefix}-sampling-rule"
  priority       = 9000
  version        = 1
  reservoir_size = 1
  fixed_rate     = 0.1
  url_path       = "*"
  host           = "*"
  http_method    = "*"
  service_type   = "*"
  service_name   = "*"
  resource_arn   = "*"
  
  tags = local.common_tags
}

# ==========================================
# CLOUDWATCH INSIGHTS QUERIES
# ==========================================

# Predefined Insights Queries
resource "aws_cloudwatch_query_definition" "error_analysis" {
  name = "${var.resource_prefix}-error-analysis"
  
  log_group_names = [
    aws_cloudwatch_log_group.application.name,
    aws_cloudwatch_log_group.migration.name
  ]
  
  query_string = <<EOF
fields @timestamp, @message
| filter @message like /ERROR/
| stats count() by bin(5m)
| sort @timestamp desc
EOF
}

resource "aws_cloudwatch_query_definition" "performance_analysis" {
  name = "${var.resource_prefix}-performance-analysis"
  
  log_group_names = [
    aws_cloudwatch_log_group.application.name
  ]
  
  query_string = <<EOF
fields @timestamp, @message
| filter @message like /Request completed/
| parse @message "duration: * ms" as duration
| stats avg(duration), max(duration), min(duration) by bin(5m)
| sort @timestamp desc
EOF
}

resource "aws_cloudwatch_query_definition" "migration_analysis" {
  name = "${var.resource_prefix}-migration-analysis"
  
  log_group_names = [
    aws_cloudwatch_log_group.migration.name
  ]
  
  query_string = <<EOF
fields @timestamp, @message
| filter @message like /Migration/
| parse @message "progress: *%" as progress
| stats latest(progress) by bin(1m)
| sort @timestamp desc
EOF
}

# ==========================================
# COMPOSITE ALARMS
# ==========================================

# Application Health Composite Alarm
resource "aws_cloudwatch_composite_alarm" "application_health" {
  count = var.enable_application_alarms ? 1 : 0
  
  alarm_name          = "${var.resource_prefix}-application-health"
  alarm_description   = "Composite alarm for overall application health"
  
  alarm_rule = join(" OR ", compact([
    var.enable_application_alarms ? "ALARM(${aws_cloudwatch_metric_alarm.high_response_time[0].alarm_name})" : "",
    var.enable_application_alarms ? "ALARM(${aws_cloudwatch_metric_alarm.high_error_rate[0].alarm_name})" : "",
    var.enable_application_alarms ? "ALARM(${aws_cloudwatch_metric_alarm.ecs_cpu_high[0].alarm_name})" : "",
    var.enable_application_alarms ? "ALARM(${aws_cloudwatch_metric_alarm.ecs_memory_high[0].alarm_name})" : ""
  ]))
  
  alarm_actions = [aws_sns_topic.critical_alerts.arn]
  ok_actions    = [aws_sns_topic.notifications.arn]
  
  tags = local.common_tags
}

# ==========================================
# EVENTBRIDGE RULES
# ==========================================

# ECS Task State Change Rule
resource "aws_cloudwatch_event_rule" "ecs_task_state_change" {
  name        = "${var.resource_prefix}-ecs-task-state-change"
  description = "Capture ECS task state changes"
  
  event_pattern = jsonencode({
    source      = ["aws.ecs"]
    detail-type = ["ECS Task State Change"]
    detail = {
      clusterArn = ["arn:aws:ecs:${local.region}:${local.account_id}:cluster/${var.resource_prefix}-cluster"]
    }
  })
  
  tags = local.common_tags
}

# ECS Task State Change Target
resource "aws_cloudwatch_event_target" "ecs_task_state_sns" {
  rule      = aws_cloudwatch_event_rule.ecs_task_state_change.name
  target_id = "SendToSNS"
  arn       = aws_sns_topic.notifications.arn
}

# RDS Event Rule
resource "aws_cloudwatch_event_rule" "rds_events" {
  name        = "${var.resource_prefix}-rds-events"
  description = "Capture RDS events"
  
  event_pattern = jsonencode({
    source      = ["aws.rds"]
    detail-type = ["RDS DB Instance Event", "RDS DB Cluster Event"]
  })
  
  tags = local.common_tags
}

# RDS Event Target
resource "aws_cloudwatch_event_target" "rds_events_sns" {
  rule      = aws_cloudwatch_event_rule.rds_events.name
  target_id = "SendToSNS"
  arn       = aws_sns_topic.notifications.arn
}
