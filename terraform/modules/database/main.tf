# 💾 ZDIMP Database Module - High Availability RDS Setup
# Enterprise-grade database infrastructure with advanced features

terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.1"
    }
  }
}

# Data sources
data "aws_region" "current" {}

# Local values
locals {
  # Database configuration
  is_production = var.environment == "prod"
  
  # Engine-specific configurations
  engine_configs = {
    mysql = {
      port                = 3306
      parameter_group_family = "mysql8.0"
      log_types          = ["error", "general", "slow-query"]
      backup_window      = "03:00-04:00"
      maintenance_window = "sun:04:00-sun:05:00"
    }
    postgres = {
      port                = 5432
      parameter_group_family = "postgres14"
      log_types          = ["postgresql"]
      backup_window      = "03:00-04:00"
      maintenance_window = "sun:04:00-sun:05:00"
    }
  }
  
  current_engine_config = local.engine_configs[var.engine]
  
  # Common tags
  common_tags = merge(var.tags, {
    Module = "database"
  })
}

# ==========================================
# RANDOM PASSWORD GENERATION
# ==========================================

resource "random_password" "master_password" {
  length  = 32
  special = true
  
  # Ensure password meets RDS requirements
  min_lower   = 1
  min_upper   = 1
  min_numeric = 1
  min_special = 1
  
  # Avoid characters that might cause issues
  override_special = "!#$%&*()-_=+[]{}<>:?"
}

# ==========================================
# DATABASE SUBNET GROUP
# ==========================================

resource "aws_db_subnet_group" "main" {
  name       = "${var.resource_prefix}-db-subnet-group"
  subnet_ids = var.database_subnet_ids
  
  tags = merge(local.common_tags, {
    Name = "${var.resource_prefix}-db-subnet-group"
  })
}

# ==========================================
# DATABASE PARAMETER GROUP
# ==========================================

resource "aws_db_parameter_group" "main" {
  family = local.current_engine_config.parameter_group_family
  name   = "${var.resource_prefix}-db-parameter-group"
  
  # MySQL-specific parameters
  dynamic "parameter" {
    for_each = var.engine == "mysql" ? [1] : []
    content {
      name  = "innodb_buffer_pool_size"
      value = "{DBInstanceClassMemory*3/4}"
    }
  }
  
  dynamic "parameter" {
    for_each = var.engine == "mysql" ? [1] : []
    content {
      name  = "slow_query_log"
      value = "1"
    }
  }
  
  dynamic "parameter" {
    for_each = var.engine == "mysql" ? [1] : []
    content {
      name  = "long_query_time"
      value = "2"
    }
  }
  
  dynamic "parameter" {
    for_each = var.engine == "mysql" ? [1] : []
    content {
      name  = "log_queries_not_using_indexes"
      value = "1"
    }
  }
  
  # PostgreSQL-specific parameters
  dynamic "parameter" {
    for_each = var.engine == "postgres" ? [1] : []
    content {
      name  = "shared_preload_libraries"
      value = "pg_stat_statements"
    }
  }
  
  dynamic "parameter" {
    for_each = var.engine == "postgres" ? [1] : []
    content {
      name  = "log_statement"
      value = "all"
    }
  }
  
  dynamic "parameter" {
    for_each = var.engine == "postgres" ? [1] : []
    content {
      name  = "log_min_duration_statement"
      value = "1000"
    }
  }
  
  tags = merge(local.common_tags, {
    Name = "${var.resource_prefix}-db-parameter-group"
  })
  
  lifecycle {
    create_before_destroy = true
  }
}

# ==========================================
# DATABASE OPTION GROUP (MySQL only)
# ==========================================

resource "aws_db_option_group" "main" {
  count = var.engine == "mysql" ? 1 : 0
  
  name                     = "${var.resource_prefix}-db-option-group"
  option_group_description = "Option group for ${var.resource_prefix}"
  engine_name              = var.engine
  major_engine_version     = split(".", var.engine_version)[0]
  
  tags = merge(local.common_tags, {
    Name = "${var.resource_prefix}-db-option-group"
  })
  
  lifecycle {
    create_before_destroy = true
  }
}

# ==========================================
# DATABASE SECURITY GROUP
# ==========================================

resource "aws_security_group" "database" {
  name_prefix = "${var.resource_prefix}-database-"
  vpc_id      = var.vpc_id
  description = "Security group for RDS database"
  
  # Inbound rules - Allow from private subnets only
  dynamic "ingress" {
    for_each = var.private_subnet_ids
    content {
      from_port       = local.current_engine_config.port
      to_port         = local.current_engine_config.port
      protocol        = "tcp"
      cidr_blocks     = [data.aws_subnet.private[ingress.key].cidr_block]
      description     = "Database access from private subnet ${ingress.key + 1}"
    }
  }
  
  # Outbound rules - None needed for database
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
    description = "All outbound traffic"
  }
  
  tags = merge(local.common_tags, {
    Name = "${var.resource_prefix}-database-sg"
  })
  
  lifecycle {
    create_before_destroy = true
  }
}

# Data source for private subnets
data "aws_subnet" "private" {
  count = length(var.private_subnet_ids)
  id    = var.private_subnet_ids[count.index]
}

# ==========================================
# SECRETS MANAGER FOR DATABASE CREDENTIALS
# ==========================================

resource "aws_secretsmanager_secret" "database_credentials" {
  name        = "${var.resource_prefix}-database-credentials"
  description = "Database credentials for ${var.resource_prefix}"
  
  # Enable automatic rotation
  replica {
    region = data.aws_region.current.name
  }
  
  tags = merge(local.common_tags, {
    Name = "${var.resource_prefix}-database-credentials"
  })
}

resource "aws_secretsmanager_secret_version" "database_credentials" {
  secret_id = aws_secretsmanager_secret.database_credentials.id
  secret_string = jsonencode({
    username = var.master_username
    password = coalesce(var.master_password, random_password.master_password.result)
    engine   = var.engine
    host     = aws_db_instance.main.endpoint
    port     = local.current_engine_config.port
    dbname   = aws_db_instance.main.db_name
  })
  
  depends_on = [aws_db_instance.main]
}

# ==========================================
# RDS INSTANCE
# ==========================================

resource "aws_db_instance" "main" {
  # Basic configuration
  identifier     = "${var.resource_prefix}-database"
  engine         = var.engine
  engine_version = var.engine_version
  instance_class = var.instance_class
  
  # Storage configuration
  allocated_storage     = var.allocated_storage
  max_allocated_storage = var.max_allocated_storage
  storage_type          = "gp3"
  storage_encrypted     = var.storage_encrypted
  kms_key_id           = var.kms_key_id
  
  # Database configuration
  db_name  = var.database_name
  username = var.master_username
  password = coalesce(var.master_password, random_password.master_password.result)
  port     = local.current_engine_config.port
  
  # Network configuration
  db_subnet_group_name   = aws_db_subnet_group.main.name
  vpc_security_group_ids = [aws_security_group.database.id]
  publicly_accessible    = false
  
  # High availability configuration
  multi_az               = var.multi_az
  availability_zone      = var.multi_az ? null : var.availability_zone
  
  # Backup configuration
  backup_retention_period = var.backup_retention_period
  backup_window          = var.backup_window
  copy_tags_to_snapshot  = true
  delete_automated_backups = false
  
  # Maintenance configuration
  maintenance_window         = var.maintenance_window
  auto_minor_version_upgrade = var.auto_minor_version_upgrade
  allow_major_version_upgrade = false
  
  # Parameter and option groups
  parameter_group_name = aws_db_parameter_group.main.name
  option_group_name    = var.engine == "mysql" ? aws_db_option_group.main[0].name : null
  
  # Monitoring configuration
  monitoring_interval = var.monitoring_interval
  monitoring_role_arn = var.monitoring_role_arn
  
  # Performance Insights
  performance_insights_enabled          = var.performance_insights_enabled
  performance_insights_kms_key_id      = var.kms_key_id
  performance_insights_retention_period = var.performance_insights_retention_period
  
  # Logging configuration
  enabled_cloudwatch_logs_exports = var.enabled_cloudwatch_logs_exports
  
  # Security configuration
  deletion_protection = var.deletion_protection
  skip_final_snapshot = !var.deletion_protection
  final_snapshot_identifier = var.deletion_protection ? "${var.resource_prefix}-final-snapshot-${formatdate("YYYY-MM-DD-hhmm", timestamp())}" : null
  
  # Apply changes immediately in non-production
  apply_immediately = !local.is_production
  
  tags = merge(local.common_tags, {
    Name = "${var.resource_prefix}-database"
  })
  
  depends_on = [
    aws_db_parameter_group.main,
    aws_db_subnet_group.main
  ]
}

# ==========================================
# READ REPLICA (Optional)
# ==========================================

resource "aws_db_instance" "read_replica" {
  count = var.create_read_replica ? 1 : 0
  
  identifier                = "${var.resource_prefix}-database-read-replica"
  replicate_source_db      = aws_db_instance.main.identifier
  instance_class           = var.read_replica_instance_class
  
  # Storage configuration
  storage_encrypted = var.storage_encrypted
  kms_key_id       = var.kms_key_id
  
  # Network configuration
  vpc_security_group_ids = [aws_security_group.database.id]
  publicly_accessible    = false
  
  # Monitoring configuration
  monitoring_interval = var.monitoring_interval
  monitoring_role_arn = var.monitoring_role_arn
  
  # Performance Insights
  performance_insights_enabled          = var.performance_insights_enabled
  performance_insights_kms_key_id      = var.kms_key_id
  performance_insights_retention_period = var.performance_insights_retention_period
  
  # Security configuration
  deletion_protection = var.deletion_protection
  skip_final_snapshot = !var.deletion_protection
  
  # Apply changes immediately in non-production
  apply_immediately = !local.is_production
  
  tags = merge(local.common_tags, {
    Name = "${var.resource_prefix}-database-read-replica"
    Type = "ReadReplica"
  })
}

# ==========================================
# CLOUDWATCH ALARMS
# ==========================================

# CPU Utilization Alarm
resource "aws_cloudwatch_metric_alarm" "database_cpu" {
  alarm_name          = "${var.resource_prefix}-database-cpu-utilization"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "2"
  metric_name         = "CPUUtilization"
  namespace           = "AWS/RDS"
  period              = "300"
  statistic           = "Average"
  threshold           = "80"
  alarm_description   = "This metric monitors database CPU utilization"
  alarm_actions       = var.alarm_actions
  
  dimensions = {
    DBInstanceIdentifier = aws_db_instance.main.id
  }
  
  tags = local.common_tags
}

# Database Connection Count Alarm
resource "aws_cloudwatch_metric_alarm" "database_connections" {
  alarm_name          = "${var.resource_prefix}-database-connections"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "2"
  metric_name         = "DatabaseConnections"
  namespace           = "AWS/RDS"
  period              = "300"
  statistic           = "Average"
  threshold           = "80"
  alarm_description   = "This metric monitors database connection count"
  alarm_actions       = var.alarm_actions
  
  dimensions = {
    DBInstanceIdentifier = aws_db_instance.main.id
  }
  
  tags = local.common_tags
}

# Free Storage Space Alarm
resource "aws_cloudwatch_metric_alarm" "database_storage" {
  alarm_name          = "${var.resource_prefix}-database-storage"
  comparison_operator = "LessThanThreshold"
  evaluation_periods  = "1"
  metric_name         = "FreeStorageSpace"
  namespace           = "AWS/RDS"
  period              = "300"
  statistic           = "Average"
  threshold           = "2000000000" # 2GB in bytes
  alarm_description   = "This metric monitors database free storage space"
  alarm_actions       = var.alarm_actions
  
  dimensions = {
    DBInstanceIdentifier = aws_db_instance.main.id
  }
  
  tags = local.common_tags
}

# Read Latency Alarm
resource "aws_cloudwatch_metric_alarm" "database_read_latency" {
  alarm_name          = "${var.resource_prefix}-database-read-latency"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "2"
  metric_name         = "ReadLatency"
  namespace           = "AWS/RDS"
  period              = "300"
  statistic           = "Average"
  threshold           = "0.2"
  alarm_description   = "This metric monitors database read latency"
  alarm_actions       = var.alarm_actions
  
  dimensions = {
    DBInstanceIdentifier = aws_db_instance.main.id
  }
  
  tags = local.common_tags
}

# Write Latency Alarm
resource "aws_cloudwatch_metric_alarm" "database_write_latency" {
  alarm_name          = "${var.resource_prefix}-database-write-latency"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "2"
  metric_name         = "WriteLatency"
  namespace           = "AWS/RDS"
  period              = "300"
  statistic           = "Average"
  threshold           = "0.2"
  alarm_description   = "This metric monitors database write latency"
  alarm_actions       = var.alarm_actions
  
  dimensions = {
    DBInstanceIdentifier = aws_db_instance.main.id
  }
  
  tags = local.common_tags
}
