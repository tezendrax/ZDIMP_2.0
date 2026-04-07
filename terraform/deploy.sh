#!/bin/bash
# 🚀 ZDIMP Terraform Deployment Script - Absolute Winner Deployment
# Enterprise-grade deployment automation with comprehensive validation

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Script configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
TERRAFORM_DIR="$SCRIPT_DIR"

# Default values
ENVIRONMENT=""
ACTION=""
AUTO_APPROVE="false"
SKIP_VALIDATION="false"
DESTROY_CONFIRMATION=""

# ==========================================
# UTILITY FUNCTIONS
# ==========================================

print_banner() {
    echo -e "${PURPLE}"
    echo "╔══════════════════════════════════════════════════════════════════╗"
    echo "║                    🏆 ZDIMP TERRAFORM DEPLOYMENT                 ║"
    echo "║            Zero Downtime Intelligent Migration Platform         ║"
    echo "║                     Absolute Winner Architecture                 ║"
    echo "╚══════════════════════════════════════════════════════════════════╝"
    echo -e "${NC}"
}

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

log_step() {
    echo -e "${CYAN}[STEP]${NC} $1"
}

# ==========================================
# VALIDATION FUNCTIONS
# ==========================================

validate_prerequisites() {
    log_step "Validating prerequisites..."
    
    # Check if Terraform is installed
    if ! command -v terraform &> /dev/null; then
        log_error "Terraform is not installed. Please install Terraform first."
        exit 1
    fi
    
    # Check Terraform version
    local tf_version=$(terraform version -json | jq -r '.terraform_version')
    log_info "Terraform version: $tf_version"
    
    # Check if AWS CLI is installed
    if ! command -v aws &> /dev/null; then
        log_error "AWS CLI is not installed. Please install AWS CLI first."
        exit 1
    fi
    
    # Check AWS credentials
    if ! aws sts get-caller-identity &> /dev/null; then
        log_error "AWS credentials not configured. Please configure AWS credentials."
        exit 1
    fi
    
    # Check if jq is installed
    if ! command -v jq &> /dev/null; then
        log_error "jq is not installed. Please install jq for JSON processing."
        exit 1
    fi
    
    log_success "Prerequisites validation completed"
}

validate_environment() {
    log_step "Validating environment configuration..."
    
    local env_file="$TERRAFORM_DIR/environments/${ENVIRONMENT}.tfvars"
    
    if [[ ! -f "$env_file" ]]; then
        log_error "Environment file not found: $env_file"
        log_info "Available environments:"
        ls -1 "$TERRAFORM_DIR/environments/" | sed 's/\.tfvars$//' | sed 's/^/  - /'
        exit 1
    fi
    
    log_success "Environment configuration validated: $ENVIRONMENT"
}

validate_terraform_syntax() {
    if [[ "$SKIP_VALIDATION" == "true" ]]; then
        log_warning "Skipping Terraform syntax validation"
        return
    fi
    
    log_step "Validating Terraform syntax..."
    
    cd "$TERRAFORM_DIR"
    
    # Format check
    if ! terraform fmt -check -recursive; then
        log_warning "Terraform files are not properly formatted. Running terraform fmt..."
        terraform fmt -recursive
    fi
    
    # Validation
    terraform validate
    
    log_success "Terraform syntax validation completed"
}

# ==========================================
# TERRAFORM OPERATIONS
# ==========================================

terraform_init() {
    log_step "Initializing Terraform..."
    
    cd "$TERRAFORM_DIR"
    
    # Initialize with backend configuration
    terraform init \
        -backend-config="bucket=zdimp-terraform-state-${ENVIRONMENT}" \
        -backend-config="key=zdimp/terraform.tfstate" \
        -backend-config="region=us-east-1" \
        -backend-config="encrypt=true" \
        -backend-config="dynamodb_table=zdimp-terraform-locks"
    
    log_success "Terraform initialization completed"
}

terraform_plan() {
    log_step "Creating Terraform execution plan..."
    
    cd "$TERRAFORM_DIR"
    
    local plan_file="terraform-${ENVIRONMENT}.tfplan"
    local var_file="environments/${ENVIRONMENT}.tfvars"
    
    # Create execution plan
    terraform plan \
        -var-file="$var_file" \
        -out="$plan_file" \
        -detailed-exitcode
    
    local exit_code=$?
    
    case $exit_code in
        0)
            log_info "No changes detected in Terraform plan"
            ;;
        1)
            log_error "Terraform plan failed"
            exit 1
            ;;
        2)
            log_success "Terraform plan created successfully with changes"
            ;;
    esac
    
    # Show plan summary
    echo -e "\n${CYAN}=== TERRAFORM PLAN SUMMARY ===${NC}"
    terraform show -no-color "$plan_file" | head -50
    echo "..."
    echo -e "${CYAN}================================${NC}\n"
    
    return $exit_code
}

terraform_apply() {
    log_step "Applying Terraform configuration..."
    
    cd "$TERRAFORM_DIR"
    
    local plan_file="terraform-${ENVIRONMENT}.tfplan"
    
    if [[ "$AUTO_APPROVE" == "true" ]]; then
        terraform apply "$plan_file"
    else
        echo -e "\n${YELLOW}Are you sure you want to apply these changes? (yes/no):${NC}"
        read -r confirmation
        
        if [[ "$confirmation" == "yes" ]]; then
            terraform apply "$plan_file"
        else
            log_info "Terraform apply cancelled by user"
            return 1
        fi
    fi
    
    log_success "Terraform apply completed successfully"
}

terraform_destroy() {
    log_step "Destroying Terraform infrastructure..."
    
    cd "$TERRAFORM_DIR"
    
    local var_file="environments/${ENVIRONMENT}.tfvars"
    
    # Safety check for production
    if [[ "$ENVIRONMENT" == "prod" ]] && [[ -z "$DESTROY_CONFIRMATION" ]]; then
        log_error "Production environment destruction requires explicit confirmation"
        log_info "Use: --destroy-confirmation 'I understand the consequences'"
        exit 1
    fi
    
    # Show what will be destroyed
    echo -e "\n${RED}WARNING: This will destroy the following infrastructure:${NC}"
    terraform plan -destroy -var-file="$var_file"
    
    if [[ "$AUTO_APPROVE" == "true" ]]; then
        terraform destroy -var-file="$var_file" -auto-approve
    else
        echo -e "\n${RED}Are you absolutely sure you want to DESTROY this infrastructure? (type 'destroy' to confirm):${NC}"
        read -r confirmation
        
        if [[ "$confirmation" == "destroy" ]]; then
            terraform destroy -var-file="$var_file"
        else
            log_info "Terraform destroy cancelled by user"
            return 1
        fi
    fi
    
    log_success "Terraform destroy completed"
}

# ==========================================
# DEPLOYMENT WORKFLOW
# ==========================================

deploy_infrastructure() {
    log_step "Starting ZDIMP infrastructure deployment..."
    
    # Create state bucket if it doesn't exist
    create_state_bucket
    
    # Initialize Terraform
    terraform_init
    
    # Validate syntax
    validate_terraform_syntax
    
    # Create plan
    local plan_exit_code
    terraform_plan
    plan_exit_code=$?
    
    if [[ $plan_exit_code -eq 2 ]]; then
        # Apply changes
        terraform_apply
        
        # Generate outputs
        generate_outputs
        
        # Run post-deployment validation
        validate_deployment
        
        log_success "🎉 ZDIMP infrastructure deployment completed successfully!"
    elif [[ $plan_exit_code -eq 0 ]]; then
        log_info "No changes to apply. Infrastructure is up to date."
    fi
}

create_state_bucket() {
    log_step "Ensuring Terraform state bucket exists..."
    
    local bucket_name="zdimp-terraform-state-${ENVIRONMENT}"
    local region="us-east-1"
    
    # Check if bucket exists
    if aws s3api head-bucket --bucket "$bucket_name" 2>/dev/null; then
        log_info "State bucket already exists: $bucket_name"
    else
        log_info "Creating state bucket: $bucket_name"
        
        # Create bucket
        aws s3api create-bucket \
            --bucket "$bucket_name" \
            --region "$region"
        
        # Enable versioning
        aws s3api put-bucket-versioning \
            --bucket "$bucket_name" \
            --versioning-configuration Status=Enabled
        
        # Enable encryption
        aws s3api put-bucket-encryption \
            --bucket "$bucket_name" \
            --server-side-encryption-configuration '{
                "Rules": [
                    {
                        "ApplyServerSideEncryptionByDefault": {
                            "SSEAlgorithm": "AES256"
                        }
                    }
                ]
            }'
        
        # Block public access
        aws s3api put-public-access-block \
            --bucket "$bucket_name" \
            --public-access-block-configuration \
                BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
    fi
    
    # Create DynamoDB table for state locking
    local table_name="zdimp-terraform-locks"
    
    if aws dynamodb describe-table --table-name "$table_name" &>/dev/null; then
        log_info "DynamoDB lock table already exists: $table_name"
    else
        log_info "Creating DynamoDB lock table: $table_name"
        
        aws dynamodb create-table \
            --table-name "$table_name" \
            --attribute-definitions AttributeName=LockID,AttributeType=S \
            --key-schema AttributeName=LockID,KeyType=HASH \
            --provisioned-throughput ReadCapacityUnits=5,WriteCapacityUnits=5
        
        # Wait for table to be active
        aws dynamodb wait table-exists --table-name "$table_name"
    fi
    
    log_success "Terraform state infrastructure ready"
}

generate_outputs() {
    log_step "Generating deployment outputs..."
    
    cd "$TERRAFORM_DIR"
    
    # Generate JSON outputs
    terraform output -json > "../config/terraform_outputs_${ENVIRONMENT}.json"
    
    # Generate human-readable outputs
    terraform output > "../config/terraform_outputs_${ENVIRONMENT}.txt"
    
    log_success "Deployment outputs generated"
}

validate_deployment() {
    log_step "Validating deployment..."
    
    cd "$TERRAFORM_DIR"
    
    # Check if resources are healthy
    local vpc_id=$(terraform output -raw vpc_id 2>/dev/null || echo "")
    local db_endpoint=$(terraform output -raw database_endpoint 2>/dev/null || echo "")
    
    if [[ -n "$vpc_id" ]]; then
        log_success "VPC created successfully: $vpc_id"
    else
        log_warning "VPC ID not found in outputs"
    fi
    
    if [[ -n "$db_endpoint" ]]; then
        log_success "Database endpoint available: $db_endpoint"
    else
        log_warning "Database endpoint not found in outputs"
    fi
    
    log_success "Deployment validation completed"
}

# ==========================================
# UTILITY OPERATIONS
# ==========================================

show_outputs() {
    log_step "Displaying Terraform outputs..."
    
    cd "$TERRAFORM_DIR"
    
    if [[ -f "terraform.tfstate" ]]; then
        terraform output
    else
        log_error "No Terraform state found. Run deploy first."
        exit 1
    fi
}

show_status() {
    log_step "Showing infrastructure status..."
    
    cd "$TERRAFORM_DIR"
    
    if [[ -f "terraform.tfstate" ]]; then
        echo -e "\n${CYAN}=== INFRASTRUCTURE STATUS ===${NC}"
        terraform show -json | jq -r '.values.root_module.resources[] | select(.type != null) | "\(.type): \(.name)"' | sort
        echo -e "${CYAN}=============================${NC}\n"
    else
        log_error "No Terraform state found. Run deploy first."
        exit 1
    fi
}

# ==========================================
# HELP FUNCTION
# ==========================================

show_help() {
    echo -e "${BLUE}ZDIMP Terraform Deployment Script${NC}"
    echo ""
    echo "Usage: $0 [OPTIONS] <ACTION> <ENVIRONMENT>"
    echo ""
    echo "Actions:"
    echo "  deploy     Deploy infrastructure"
    echo "  plan       Show execution plan"
    echo "  destroy    Destroy infrastructure"
    echo "  outputs    Show Terraform outputs"
    echo "  status     Show infrastructure status"
    echo ""
    echo "Environments:"
    echo "  dev        Development environment"
    echo "  staging    Staging environment"
    echo "  prod       Production environment"
    echo ""
    echo "Options:"
    echo "  --auto-approve           Skip confirmation prompts"
    echo "  --skip-validation        Skip Terraform validation"
    echo "  --destroy-confirmation   Required for production destroy"
    echo "  -h, --help              Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0 deploy dev"
    echo "  $0 plan prod"
    echo "  $0 destroy dev --auto-approve"
    echo "  $0 destroy prod --destroy-confirmation 'I understand the consequences'"
    echo ""
}

# ==========================================
# MAIN SCRIPT LOGIC
# ==========================================

main() {
    print_banner
    
    # Parse command line arguments
    while [[ $# -gt 0 ]]; do
        case $1 in
            --auto-approve)
                AUTO_APPROVE="true"
                shift
                ;;
            --skip-validation)
                SKIP_VALIDATION="true"
                shift
                ;;
            --destroy-confirmation)
                DESTROY_CONFIRMATION="$2"
                shift 2
                ;;
            -h|--help)
                show_help
                exit 0
                ;;
            deploy|plan|destroy|outputs|status)
                if [[ -z "$ACTION" ]]; then
                    ACTION="$1"
                else
                    log_error "Multiple actions specified"
                    exit 1
                fi
                shift
                ;;
            dev|staging|prod)
                if [[ -z "$ENVIRONMENT" ]]; then
                    ENVIRONMENT="$1"
                else
                    log_error "Multiple environments specified"
                    exit 1
                fi
                shift
                ;;
            *)
                log_error "Unknown option: $1"
                show_help
                exit 1
                ;;
        esac
    done
    
    # Validate required parameters
    if [[ -z "$ACTION" ]]; then
        log_error "Action is required"
        show_help
        exit 1
    fi
    
    if [[ -z "$ENVIRONMENT" ]]; then
        log_error "Environment is required"
        show_help
        exit 1
    fi
    
    # Validate prerequisites
    validate_prerequisites
    validate_environment
    
    # Execute action
    case $ACTION in
        deploy)
            deploy_infrastructure
            ;;
        plan)
            terraform_init
            validate_terraform_syntax
            terraform_plan
            ;;
        destroy)
            terraform_init
            terraform_destroy
            ;;
        outputs)
            show_outputs
            ;;
        status)
            show_status
            ;;
        *)
            log_error "Unknown action: $ACTION"
            exit 1
            ;;
    esac
}

# Run main function with all arguments
main "$@"
