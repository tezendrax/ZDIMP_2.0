# 🔄 ZDIMP CI/CD Module - Deployment Automation Pipeline
# Enterprise-grade continuous integration and deployment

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
    Module = "cicd"
  })
}

# ==========================================
# S3 BUCKET FOR ARTIFACTS
# ==========================================

resource "aws_s3_bucket" "artifacts" {
  bucket        = "${var.resource_prefix}-cicd-artifacts-${random_id.bucket_suffix.hex}"
  force_destroy = var.environment != "prod"
  
  tags = merge(local.common_tags, {
    Name = "${var.resource_prefix}-cicd-artifacts"
  })
}

resource "random_id" "bucket_suffix" {
  byte_length = 4
}

resource "aws_s3_bucket_versioning" "artifacts" {
  bucket = aws_s3_bucket.artifacts.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_encryption" "artifacts" {
  bucket = aws_s3_bucket.artifacts.id
  
  server_side_encryption_configuration {
    rule {
      apply_server_side_encryption_by_default {
        kms_master_key_id = var.kms_key_id
        sse_algorithm     = "aws:kms"
      }
    }
  }
}

resource "aws_s3_bucket_public_access_block" "artifacts" {
  bucket = aws_s3_bucket.artifacts.id
  
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_lifecycle_configuration" "artifacts" {
  bucket = aws_s3_bucket.artifacts.id
  
  rule {
    id     = "cleanup_old_artifacts"
    status = "Enabled"
    
    expiration {
      days = var.artifact_retention_days
    }
    
    noncurrent_version_expiration {
      noncurrent_days = 7
    }
    
    abort_incomplete_multipart_upload {
      days_after_initiation = 1
    }
  }
}

# ==========================================
# ECR REPOSITORY (if not provided)
# ==========================================

resource "aws_ecr_repository" "app" {
  count = var.ecr_repository_url == "" ? 1 : 0
  
  name                 = "${var.resource_prefix}-app"
  image_tag_mutability = "MUTABLE"
  
  image_scanning_configuration {
    scan_on_push = true
  }
  
  encryption_configuration {
    encryption_type = "AES256"
  }
  
  tags = merge(local.common_tags, {
    Name = "${var.resource_prefix}-app-repository"
  })
}

resource "aws_ecr_lifecycle_policy" "app" {
  count = var.ecr_repository_url == "" ? 1 : 0
  
  repository = aws_ecr_repository.app[0].name
  
  policy = jsonencode({
    rules = [
      {
        rulePriority = 1
        description  = "Keep last 30 production images"
        selection = {
          tagStatus     = "tagged"
          tagPrefixList = ["prod", "v"]
          countType     = "imageCountMoreThan"
          countNumber   = 30
        }
        action = {
          type = "expire"
        }
      },
      {
        rulePriority = 2
        description  = "Keep last 10 development images"
        selection = {
          tagStatus     = "tagged"
          tagPrefixList = ["dev", "staging"]
          countType     = "imageCountMoreThan"
          countNumber   = 10
        }
        action = {
          type = "expire"
        }
      },
      {
        rulePriority = 3
        description  = "Delete untagged images older than 1 day"
        selection = {
          tagStatus   = "untagged"
          countType   = "sinceImagePushed"
          countUnit   = "days"
          countNumber = 1
        }
        action = {
          type = "expire"
        }
      }
    ]
  })
}

# ==========================================
# CODEBUILD PROJECT
# ==========================================

resource "aws_codebuild_project" "app" {
  name         = "${var.resource_prefix}-build"
  description  = "Build project for ZDIMP application"
  service_role = var.codebuild_role_arn
  
  artifacts {
    type = "CODEPIPELINE"
  }
  
  environment {
    compute_type                = var.build_compute_type
    image                      = var.build_image
    type                       = "LINUX_CONTAINER"
    image_pull_credentials_type = "CODEBUILD"
    privileged_mode            = true
    
    environment_variable {
      name  = "AWS_DEFAULT_REGION"
      value = local.region
    }
    
    environment_variable {
      name  = "AWS_ACCOUNT_ID"
      value = local.account_id
    }
    
    environment_variable {
      name  = "IMAGE_REPO_NAME"
      value = var.ecr_repository_url != "" ? split("/", var.ecr_repository_url)[1] : aws_ecr_repository.app[0].name
    }
    
    environment_variable {
      name  = "IMAGE_URI"
      value = var.ecr_repository_url != "" ? var.ecr_repository_url : aws_ecr_repository.app[0].repository_url
    }
    
    environment_variable {
      name  = "ENVIRONMENT"
      value = var.environment
    }
  }
  
  source {
    type = "CODEPIPELINE"
    buildspec = "buildspec.yml"
  }
  
  logs_config {
    cloudwatch_logs {
      group_name  = aws_cloudwatch_log_group.codebuild.name
      stream_name = "build"
    }
  }
  
  tags = merge(local.common_tags, {
    Name = "${var.resource_prefix}-codebuild-project"
  })
}

# CloudWatch Log Group for CodeBuild
resource "aws_cloudwatch_log_group" "codebuild" {
  name              = "/aws/codebuild/${var.resource_prefix}-build"
  retention_in_days = 14
  
  tags = local.common_tags
}

# ==========================================
# CODEPIPELINE
# ==========================================

resource "aws_codepipeline" "main" {
  name     = "${var.resource_prefix}-pipeline"
  role_arn = var.codepipeline_role_arn
  
  artifact_store {
    location = aws_s3_bucket.artifacts.bucket
    type     = "S3"
    
    encryption_key {
      id   = var.kms_key_id
      type = "KMS"
    }
  }
  
  stage {
    name = "Source"
    
    action {
      name             = "Source"
      category         = "Source"
      owner            = "AWS"
      provider         = "S3"
      version          = "1"
      output_artifacts = ["source_output"]
      
      configuration = {
        S3Bucket    = var.source_bucket_name
        S3ObjectKey = var.source_object_key
      }
    }
  }
  
  dynamic "stage" {
    for_each = var.enable_github_source ? [1] : []
    content {
      name = "GitHubSource"
      
      action {
        name             = "GitHubSource"
        category         = "Source"
        owner            = "ThirdParty"
        provider         = "GitHub"
        version          = "1"
        output_artifacts = ["github_source_output"]
        
        configuration = {
          Owner      = var.github_owner
          Repo       = var.github_repository
          Branch     = var.github_branch
          OAuthToken = var.github_token
        }
      }
    }
  }
  
  stage {
    name = "Build"
    
    action {
      name             = "Build"
      category         = "Build"
      owner            = "AWS"
      provider         = "CodeBuild"
      input_artifacts  = var.enable_github_source ? ["github_source_output"] : ["source_output"]
      output_artifacts = ["build_output"]
      version          = "1"
      
      configuration = {
        ProjectName = aws_codebuild_project.app.name
      }
    }
  }
  
  dynamic "stage" {
    for_each = var.enable_manual_approval ? [1] : []
    content {
      name = "Approval"
      
      action {
        name     = "ManualApproval"
        category = "Approval"
        owner    = "AWS"
        provider = "Manual"
        version  = "1"
        
        configuration = {
          CustomData = "Please review the build artifacts and approve deployment to ${var.environment}"
          NotificationArn = var.sns_topic_arn
        }
      }
    }
  }
  
  stage {
    name = "Deploy"
    
    action {
      name            = "Deploy"
      category        = "Deploy"
      owner           = "AWS"
      provider        = "ECS"
      input_artifacts = ["build_output"]
      version         = "1"
      
      configuration = {
        ClusterName = var.ecs_cluster_name
        ServiceName = var.ecs_service_name
        FileName    = "imagedefinitions.json"
      }
    }
  }
  
  tags = merge(local.common_tags, {
    Name = "${var.resource_prefix}-codepipeline"
  })
}

# ==========================================
# CODEPIPELINE WEBHOOK (for GitHub)
# ==========================================

resource "aws_codepipeline_webhook" "github" {
  count = var.enable_github_source ? 1 : 0
  
  name            = "${var.resource_prefix}-github-webhook"
  authentication  = "GITHUB_HMAC"
  target_action   = "GitHubSource"
  target_pipeline = aws_codepipeline.main.name
  
  authentication_configuration {
    secret_token = var.github_webhook_secret
  }
  
  filter {
    json_path    = "$.ref"
    match_equals = "refs/heads/${var.github_branch}"
  }
  
  tags = local.common_tags
}

# ==========================================
# CLOUDWATCH EVENTS FOR PIPELINE
# ==========================================

# Pipeline State Change Rule
resource "aws_cloudwatch_event_rule" "pipeline_state_change" {
  name        = "${var.resource_prefix}-pipeline-state-change"
  description = "Capture pipeline state changes"
  
  event_pattern = jsonencode({
    source      = ["aws.codepipeline"]
    detail-type = ["CodePipeline Pipeline Execution State Change"]
    detail = {
      pipeline = [aws_codepipeline.main.name]
    }
  })
  
  tags = local.common_tags
}

# Pipeline State Change Target
resource "aws_cloudwatch_event_target" "pipeline_state_sns" {
  rule      = aws_cloudwatch_event_rule.pipeline_state_change.name
  target_id = "SendToSNS"
  arn       = var.sns_topic_arn
  
  input_transformer {
    input_paths = {
      pipeline = "$.detail.pipeline"
      state    = "$.detail.state"
    }
    input_template = "\"Pipeline <pipeline> has changed state to <state>\""
  }
}

# Build State Change Rule
resource "aws_cloudwatch_event_rule" "build_state_change" {
  name        = "${var.resource_prefix}-build-state-change"
  description = "Capture build state changes"
  
  event_pattern = jsonencode({
    source      = ["aws.codebuild"]
    detail-type = ["CodeBuild Build State Change"]
    detail = {
      project-name = [aws_codebuild_project.app.name]
    }
  })
  
  tags = local.common_tags
}

# Build State Change Target
resource "aws_cloudwatch_event_target" "build_state_sns" {
  rule      = aws_cloudwatch_event_rule.build_state_change.name
  target_id = "SendToSNS"
  arn       = var.sns_topic_arn
  
  input_transformer {
    input_paths = {
      project = "$.detail.project-name"
      state   = "$.detail.build-status"
    }
    input_template = "\"Build project <project> has changed state to <state>\""
  }
}

# ==========================================
# CLOUDWATCH ALARMS
# ==========================================

# Pipeline Failure Alarm
resource "aws_cloudwatch_metric_alarm" "pipeline_failures" {
  alarm_name          = "${var.resource_prefix}-pipeline-failures"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "1"
  metric_name         = "PipelineExecutionFailure"
  namespace           = "AWS/CodePipeline"
  period              = "300"
  statistic           = "Sum"
  threshold           = "0"
  alarm_description   = "This metric monitors pipeline failures"
  alarm_actions       = [var.sns_topic_arn]
  
  dimensions = {
    PipelineName = aws_codepipeline.main.name
  }
  
  tags = local.common_tags
}

# Build Failure Alarm
resource "aws_cloudwatch_metric_alarm" "build_failures" {
  alarm_name          = "${var.resource_prefix}-build-failures"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "1"
  metric_name         = "FailedBuilds"
  namespace           = "AWS/CodeBuild"
  period              = "300"
  statistic           = "Sum"
  threshold           = "0"
  alarm_description   = "This metric monitors build failures"
  alarm_actions       = [var.sns_topic_arn]
  
  dimensions = {
    ProjectName = aws_codebuild_project.app.name
  }
  
  tags = local.common_tags
}

# ==========================================
# LAMBDA FUNCTION FOR CUSTOM DEPLOYMENT LOGIC
# ==========================================

resource "aws_lambda_function" "deployment_handler" {
  count = var.enable_custom_deployment ? 1 : 0
  
  filename         = "deployment_handler.zip"
  function_name    = "${var.resource_prefix}-deployment-handler"
  role            = var.lambda_execution_role_arn
  handler         = "index.handler"
  source_code_hash = data.archive_file.deployment_handler[0].output_base64sha256
  runtime         = "python3.9"
  timeout         = 300
  
  environment {
    variables = {
      ENVIRONMENT        = var.environment
      ECS_CLUSTER_NAME   = var.ecs_cluster_name
      ECS_SERVICE_NAME   = var.ecs_service_name
      SNS_TOPIC_ARN      = var.sns_topic_arn
    }
  }
  
  tags = merge(local.common_tags, {
    Name = "${var.resource_prefix}-deployment-handler"
  })
}

# Lambda deployment package
data "archive_file" "deployment_handler" {
  count = var.enable_custom_deployment ? 1 : 0
  
  type        = "zip"
  output_path = "deployment_handler.zip"
  
  source {
    content = templatefile("${path.module}/templates/deployment_handler.py", {
      environment = var.environment
    })
    filename = "index.py"
  }
}

# CloudWatch Log Group for Lambda
resource "aws_cloudwatch_log_group" "deployment_handler" {
  count = var.enable_custom_deployment ? 1 : 0
  
  name              = "/aws/lambda/${var.resource_prefix}-deployment-handler"
  retention_in_days = 14
  
  tags = local.common_tags
}

# ==========================================
# BUILDSPEC TEMPLATE
# ==========================================

resource "local_file" "buildspec" {
  content = templatefile("${path.module}/templates/buildspec.yml", {
    environment           = var.environment
    ecr_repository_url   = var.ecr_repository_url != "" ? var.ecr_repository_url : aws_ecr_repository.app[0].repository_url
    app_name             = var.resource_prefix
    region               = local.region
    account_id           = local.account_id
  })
  filename = "${path.root}/../buildspec.yml"
}

# ==========================================
# DEPLOYMENT SCRIPTS
# ==========================================

resource "local_file" "deploy_script" {
  content = templatefile("${path.module}/templates/deploy.sh", {
    environment        = var.environment
    pipeline_name      = aws_codepipeline.main.name
    build_project_name = aws_codebuild_project.app.name
    region            = local.region
  })
  filename = "${path.root}/../scripts/deploy.sh"
  
  provisioner "local-exec" {
    command = "chmod +x ${path.root}/../scripts/deploy.sh"
  }
}
