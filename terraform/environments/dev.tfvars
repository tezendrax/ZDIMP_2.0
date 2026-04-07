# 🚀 ZDIMP Development Environment Configuration
# Optimized for development and testing

# ==========================================
# ENVIRONMENT CONFIGURATION
# ==========================================
environment = "dev"

# ==========================================
# REGION CONFIGURATION
# ==========================================
primary_region   = "us-east-1"
secondary_region = "us-west-2"

# ==========================================
# NETWORK CONFIGURATION
# ==========================================
vpc_cidr               = "10.0.0.0/16"
enable_nat_gateway     = true
enable_vpn_gateway     = false
allowed_cidr_blocks    = ["0.0.0.0/0"] # Restrict in production

# ==========================================
# DATABASE CONFIGURATION
# ==========================================
database_engine                = "mysql"
database_engine_version        = "8.0"
database_instance_class        = "db.t3.medium" # Cost-optimized for dev
database_allocated_storage     = 20
database_max_allocated_storage = 100
database_master_username       = "zdimp_admin"
database_backup_retention_period = 1 # Minimal backup for dev
enable_database_encryption     = true
enable_performance_insights    = false # Disabled for cost savings

# ==========================================
# APPLICATION CONFIGURATION
# ==========================================
app_image        = "zdimp:dev"
app_port         = 5000
app_cpu          = 512  # Lower CPU for dev
app_memory       = 1024 # Lower memory for dev
min_capacity     = 1
max_capacity     = 3
desired_capacity = 1

# ==========================================
# SECURITY CONFIGURATION
# ==========================================
enable_waf           = false # Disabled for cost savings in dev
enable_shield        = false
domain_name          = "" # No custom domain in dev
enable_secrets_manager = true
kms_key_rotation     = false # Disabled for dev

# ==========================================
# MONITORING CONFIGURATION
# ==========================================
enable_cloudwatch_logs     = true
log_retention_days          = 7 # Short retention for dev
enable_xray_tracing        = false # Disabled for cost savings
notification_email          = "" # No notifications in dev
enable_detailed_monitoring  = false

# ==========================================
# BACKUP CONFIGURATION
# ==========================================
enable_automated_backups    = false # Disabled for dev
backup_schedule             = "cron(0 6 * * ? *)" # 6 AM UTC
backup_retention_period     = 1
enable_cross_region_backup  = false

# ==========================================
# CI/CD CONFIGURATION
# ==========================================
github_repository           = ""
github_branch               = "develop"
enable_auto_deployment      = false
deployment_approval_required = false

# ==========================================
# COST OPTIMIZATION
# ==========================================
enable_cost_optimization = true
enable_spot_instances    = true # Use spot instances for cost savings
schedule_start_stop      = true # Enable start/stop scheduling

# ==========================================
# FEATURE FLAGS
# ==========================================
enable_multi_az      = false # Single AZ for dev
enable_read_replica  = false
enable_caching      = false # Disabled for cost savings
enable_cdn          = false

# ==========================================
# ADVANCED CONFIGURATION
# ==========================================
enable_enhanced_monitoring = false
monitoring_interval        = 0 # Disabled
enable_deletion_protection = false # Allow easy cleanup in dev
force_ssl                 = false
enable_query_logging       = false

# ==========================================
# TAGS
# ==========================================
additional_tags = {
  Environment = "development"
  Purpose     = "testing"
  AutoShutdown = "true"
}

cost_center = "Engineering"
owner       = "ZDIMP-Dev-Team"
