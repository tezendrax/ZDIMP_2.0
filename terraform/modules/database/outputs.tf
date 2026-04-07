# 💾 ZDIMP Database Module Outputs
# Comprehensive database outputs for application integration

output "endpoint" {
  description = "RDS instance endpoint"
  value       = aws_db_instance.main.endpoint
}

output "port" {
  description = "RDS instance port"
  value       = aws_db_instance.main.port
}

output "database_name" {
  description = "Database name"
  value       = aws_db_instance.main.db_name
}

output "username" {
  description = "Database master username"
  value       = aws_db_instance.main.username
  sensitive   = true
}

output "password_secret_arn" {
  description = "ARN of the secret containing database password"
  value       = aws_secretsmanager_secret.database_credentials.arn
}

output "db_instance_id" {
  description = "RDS instance ID"
  value       = aws_db_instance.main.id
}

output "db_instance_arn" {
  description = "RDS instance ARN"
  value       = aws_db_instance.main.arn
}

output "security_group_id" {
  description = "Security group ID for database"
  value       = aws_security_group.database.id
}

output "subnet_group_name" {
  description = "Database subnet group name"
  value       = aws_db_subnet_group.main.name
}

output "parameter_group_name" {
  description = "Database parameter group name"
  value       = aws_db_parameter_group.main.name
}

output "option_group_name" {
  description = "Database option group name"
  value       = var.engine == "mysql" ? aws_db_option_group.main[0].name : null
}

output "read_replica_endpoint" {
  description = "Read replica endpoint"
  value       = var.create_read_replica ? aws_db_instance.read_replica[0].endpoint : null
}

output "read_replica_id" {
  description = "Read replica instance ID"
  value       = var.create_read_replica ? aws_db_instance.read_replica[0].id : null
}

output "cloudwatch_alarms" {
  description = "CloudWatch alarm information"
  value = {
    cpu_alarm         = aws_cloudwatch_metric_alarm.database_cpu.arn
    connections_alarm = aws_cloudwatch_metric_alarm.database_connections.arn
    storage_alarm     = aws_cloudwatch_metric_alarm.database_storage.arn
    read_latency_alarm = aws_cloudwatch_metric_alarm.database_read_latency.arn
    write_latency_alarm = aws_cloudwatch_metric_alarm.database_write_latency.arn
  }
}

output "connection_string" {
  description = "Database connection string for application"
  value = {
    mysql = var.engine == "mysql" ? "mysql://${aws_db_instance.main.username}:${urlencode(coalesce(var.master_password, random_password.master_password.result))}@${aws_db_instance.main.endpoint}:${aws_db_instance.main.port}/${aws_db_instance.main.db_name}" : null
    postgres = var.engine == "postgres" ? "postgresql://${aws_db_instance.main.username}:${urlencode(coalesce(var.master_password, random_password.master_password.result))}@${aws_db_instance.main.endpoint}:${aws_db_instance.main.port}/${aws_db_instance.main.db_name}" : null
  }
  sensitive = true
}
