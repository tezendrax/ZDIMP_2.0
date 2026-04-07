# 🏆 ZDIMP Production Environment Configuration
# Enterprise-grade production deployment with maximum reliability

# ==========================================
# ENVIRONMENT CONFIGURATION
# ==========================================
environment = "prod"

# ==========================================
# REGION CONFIGURATION
# ==========================================
primary_region   = "us-east-1"
secondary_region = "us-west-2"

# ==========================================
# NETWORK CONFIGURATION
# ==========================================
vpc_cidr               = "10.1.0.0/16"
enable_nat_gateway     = true
enable_vpn_gateway     = true # Enable for enterprise connectivity
allowed_cidr_blocks    = ["10.0.0.0/8", "172.16.0.0/12"] # Restrict to private networks

# ==========================================
# DATABASE CONFIGURATION
# ==========================================
database_engine                = "mysql"
database_engine_version        = "8.0"
database_instance_class        = "db.r6g.xlarge" # High-performance instance
database_allocated_storage     = 500
database_max_allocated_storage = 2000
database_master_username       = "zdimp_admin"
database_backup_retention_period = 30 # Extended backup retention
enable_database_encryption     = true
enable_performance_insights    = true

# ==========================================
# APPLICATION CONFIGURATION
# ==========================================
app_image        = "zdimp:latest"
app_port         = 5000
app_cpu          = 2048 # High CPU for production
app_memory       = 4096 # High memory for production
min_capacity     = 3    # Minimum 3 instances for HA
max_capacity     = 20   # Scale up to 20 instances
desired_capacity = 5    # Start with 5 instances

# ==========================================
# SECURITY CONFIGURATION
# ==========================================
enable_waf           = true
enable_shield        = true # Enable DDoS protection
domain_name          = "zdimp.company.com" # Production domain
enable_secrets_manager = true
kms_key_rotation     = true

# ==========================================
# MONITORING CONFIGURATION
# ==========================================
enable_cloudwatch_logs     = true
log_retention_days          = 90 # Extended log retention
enable_xray_tracing        = true
notification_email          = "alerts@company.com"
slack_webhook_url           = "https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK"
enable_detailed_monitoring  = true

# ==========================================
# BACKUP CONFIGURATION
# ==========================================
enable_automated_backups    = true
backup_schedule             = "cron(0 2 * * ? *)" # 2 AM UTC daily
backup_retention_period     = 35 # Maximum retention
enable_cross_region_backup  = true

# ==========================================
# CI/CD CONFIGURATION
# ==========================================
github_repository           = "company/zdimp"
github_branch               = "main"
enable_auto_deployment      = true
deployment_approval_required = true # Require approval for prod

# ==========================================
# COST OPTIMIZATION
# ==========================================
enable_cost_optimization = true
enable_spot_instances    = false # No spot instances in production
schedule_start_stop      = false # Always running in production

# ==========================================
# FEATURE FLAGS
# ==========================================
enable_multi_az      = true # Multi-AZ for high availability
enable_read_replica  = true # Enable read replicas
enable_caching      = true # Enable Redis caching
enable_cdn          = true # Enable CloudFront CDN

# ==========================================
# ADVANCED CONFIGURATION
# ==========================================
enable_enhanced_monitoring = true
monitoring_interval        = 60 # 1-minute monitoring
enable_deletion_protection = true # Protect against accidental deletion
force_ssl                 = true
enable_query_logging       = true

# ==========================================
# TAGS
# ==========================================
additional_tags = {
  Environment     = "production"
  BusinessUnit    = "Engineering"
  Compliance      = "SOX,GDPR,HIPAA"
  BackupRequired  = "true"
  MonitoringLevel = "enhanced"
  CriticalSystem  = "true"
}

cost_center = "Production-Engineering"
owner       = "ZDIMP-Production-Team"
