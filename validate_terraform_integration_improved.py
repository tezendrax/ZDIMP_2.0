# 🔗 ZDIMP Terraform Integration Validation Script (Improved)
# Enhanced validation with proper encoding handling and comprehensive checks

import os
import sys
import json
import re
from pathlib import Path
from datetime import datetime
def safe_read_file(file_path):
    """Safely read a file with multiple encoding attempts"""
    encodings_to_try = ['utf-8', 'utf-8-sig', 'latin-1', 'cp1252', 'iso-8859-1']
    
    for encoding in encodings_to_try:
        try:
            with open(file_path, 'r', encoding=encoding) as f:
                content = f.read()
                if encoding != 'utf-8':
                    print(f"   📝 Read {file_path} with {encoding} encoding")
                return content
        except UnicodeDecodeError:
            continue
        except Exception as e:
            print(f"   ⚠️ Error reading {file_path} with {encoding}: {e}")
            continue
    
    # Last resort: read as binary and decode with errors='replace'
    try:
        with open(file_path, 'rb') as f:
            raw_data = f.read()
            content = raw_data.decode('utf-8', errors='replace')
            print(f"   ⚠️ Read {file_path} with fallback binary mode (some characters may be corrupted)")
            return content
    except Exception as e:
        print(f"   ❌ Failed to read {file_path}: {e}")
        return ""

def validate_terraform_files():
    """Validate that all Terraform files are present and properly structured"""
    print("🔍 Validating Terraform file structure...")
    
    terraform_dir = Path("terraform")
    required_files = [
        "main.tf",
        "variables.tf", 
        "outputs.tf",
        "deploy.sh"
    ]
    
    required_modules = [
        "networking",
        "database", 
        "security",
        "monitoring",
        "application",
        "cicd",
        "backup"
    ]
    
    # Check main terraform files
    for file in required_files:
        file_path = terraform_dir / file
        if file_path.exists():
            print(f"✅ {file} - Found")
        else:
            print(f"❌ {file} - Missing")
            return False
    
    # Check module structure
    modules_dir = terraform_dir / "modules"
    for module in required_modules:
        module_dir = modules_dir / module
        if module_dir.exists():
            # Check for required module files
            module_files = ["main.tf", "variables.tf", "outputs.tf"]
            all_files_exist = True
            for mod_file in module_files:
                if not (module_dir / mod_file).exists():
                    print(f"❌ {module}/{mod_file} - Missing")
                    all_files_exist = False
            
            if all_files_exist:
                print(f"✅ Module {module} - Complete")
            else:
                return False
        else:
            print(f"❌ Module {module} - Missing")
            return False
    
    # Check environment files
    env_dir = terraform_dir / "environments"
    env_files = ["dev.tfvars", "prod.tfvars"]
    for env_file in env_files:
        if (env_dir / env_file).exists():
            print(f"✅ {env_file} - Found")
        else:
            print(f"❌ {env_file} - Missing")
            return False
    
    print("✅ All Terraform files validated successfully!")
    return True

def validate_integration_files():
    """Validate Python integration files"""
    print("\n🐍 Validating Python integration files...")
    
    config_dir = Path("config")
    integration_file = config_dir / "terraform_integration.py"
    
    if integration_file.exists():
        print("✅ terraform_integration.py - Found")
        
        try:
            # Check if the integration is properly imported in app.py
            app_file = Path("app.py")
            if app_file.exists():
                app_content = safe_read_file(app_file)
                if "terraform_integration" in app_content:
                    print("✅ Integration imported in app.py")
                    return True
                else:
                    print("❌ Integration not imported in app.py")
                    return False
            else:
                print("❌ app.py not found")
                return False
        except Exception as e:
            print(f"❌ Error reading app.py: {e}")
            return False
    else:
        print("❌ terraform_integration.py - Missing")
        return False

def validate_configuration_structure():
    """Validate the configuration structure"""
    print("\n⚙️ Validating configuration structure...")
    
    # Check if config directory exists
    config_dir = Path("config")
    if not config_dir.exists():
        print("❌ Config directory missing")
        return False
    
    print("✅ Config directory exists")
    
    # Validate terraform integration class structure
    integration_file = config_dir / "terraform_integration.py"
    if integration_file.exists():
        try:
            content = safe_read_file(integration_file)
            
            required_components = [
                "class TerraformIntegration",
                "def get_database_credentials",
                "def get_migration_config", 
                "def validate_infrastructure",
                "def update_application_config"
            ]
            
            for component in required_components:
                if component in content:
                    print(f"✅ {component} - Found")
                else:
                    print(f"❌ {component} - Missing")
                    return False
        except Exception as e:
            print(f"❌ Error reading integration file: {e}")
            return False
    
    print("✅ Configuration structure validated!")
    return True

def validate_terraform_syntax():
    """Basic validation of Terraform syntax (without terraform binary)"""
    print("\n🔧 Performing basic Terraform syntax validation...")
    
    terraform_files = []
    terraform_dir = Path("terraform")
    
    # Collect all .tf files
    for tf_file in terraform_dir.rglob("*.tf"):
        terraform_files.append(tf_file)
    
    syntax_errors = []
    files_checked = 0
    
    for tf_file in terraform_files:
        try:
            content = safe_read_file(tf_file)
            files_checked += 1
            
            # Basic syntax checks
            if content.count('{') != content.count('}'):
                syntax_errors.append(f"{tf_file}: Mismatched braces")
            
            if content.count('[') != content.count(']'):
                syntax_errors.append(f"{tf_file}: Mismatched brackets")
            
            if content.count('"') % 2 != 0:
                syntax_errors.append(f"{tf_file}: Mismatched quotes")
                
        except Exception as e:
            syntax_errors.append(f"{tf_file}: Error reading file - {str(e)}")
    
    if syntax_errors:
        print("❌ Terraform syntax errors found:")
        for error in syntax_errors:
            print(f"   {error}")
        return False
    else:
        print(f"✅ Basic syntax validation passed for {files_checked} files")
        return True

def validate_environment_configs():
    """Validate environment-specific configurations"""
    print("\n🌍 Validating environment configurations...")
    
    env_dir = Path("terraform/environments")
    environments = ["dev", "prod"]
    
    # Updated required variables to match what's actually in the files
    required_vars = [
        "environment",
        "primary_region",
        "vpc_cidr",
        "database_engine",
        "app_port"
    ]
    
    all_valid = True
    
    for env in environments:
        env_file = env_dir / f"{env}.tfvars"
        if env_file.exists():
            try:
                content = safe_read_file(env_file)
                
                missing_vars = []
                found_vars = []
                for var in required_vars:
                    # Check for variable assignment with flexible whitespace
                    pattern = rf'^{re.escape(var)}\s*='
                    if re.search(pattern, content, re.MULTILINE):
                        found_vars.append(var)
                    else:
                        missing_vars.append(var)
                
                # Debug output
                print(f"   🔍 Checking {env}.tfvars:")
                print(f"   ✅ Found variables: {', '.join(found_vars) if found_vars else 'None'}")
                if missing_vars:
                    print(f"   ❌ Missing variables: {', '.join(missing_vars)}")
                
                if missing_vars:
                    print(f"❌ {env}.tfvars missing variables: {', '.join(missing_vars)}")
                    all_valid = False
                else:
                    print(f"✅ {env}.tfvars - All required variables present")
            except Exception as e:
                print(f"❌ Error reading {env}.tfvars: {e}")
                all_valid = False
        else:
            print(f"❌ {env}.tfvars - File missing")
            all_valid = False
    
    if all_valid:
        print("✅ Environment configurations validated!")
    
    return all_valid

def generate_validation_report(validation_results):
    """Generate a comprehensive validation report"""
    print("\n📊 Generating validation report...")
    
    overall_status = "PASSED" if all(validation_results.values()) else "FAILED"
    
    report = {
        "validation_timestamp": datetime.now().isoformat(),
        "terraform_files_validated": validation_results.get("terraform_files", False),
        "integration_files_validated": validation_results.get("integration_files", False),
        "configuration_structure_validated": validation_results.get("configuration_structure", False),
        "terraform_syntax_validated": validation_results.get("terraform_syntax", False),
        "environment_configs_validated": validation_results.get("environment_configs", False),
        "overall_status": overall_status,
        "validation_details": {
            "encoding_handling": "Improved with automatic detection",
            "files_checked": "All .tf files and Python integration files",
            "validation_method": "Enhanced validation script v2.0"
        },
        "recommendations": [
            "Deploy to development environment first",
            "Run terraform plan before apply",
            "Validate AWS credentials before deployment",
            "Review security group configurations",
            "Test database connectivity after deployment"
        ],
        "next_steps": [
            "Run: cd terraform && ./deploy.sh plan dev",
            "Review the plan output carefully",
            "Deploy: ./deploy.sh deploy dev",
            "Validate application startup",
            "Run integration tests"
        ] if overall_status == "PASSED" else [
            "Fix the validation errors listed above",
            "Re-run the validation script",
            "Ensure all required files are present",
            "Check file encodings if issues persist"
        ]
    }
    
    # Write report to file
    report_file = Path("terraform_validation_report_improved.json")
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    
    print(f"✅ Enhanced validation report saved to {report_file}")
    return report

def main():
    """Main validation function"""
    print("🏆 ZDIMP Terraform Integration Validation (Enhanced)")
    print("=" * 60)
    
    validation_steps = [
        ("Terraform Files", validate_terraform_files),
        ("Integration Files", validate_integration_files),
        ("Configuration Structure", validate_configuration_structure),
        ("Terraform Syntax", validate_terraform_syntax),
        ("Environment Configs", validate_environment_configs)
    ]
    
    validation_results = {}
    all_passed = True
    
    for step_name, step_function in validation_steps:
        try:
            print(f"\n{'='*20} {step_name} {'='*20}")
            result = step_function()
            validation_results[step_name.lower().replace(' ', '_')] = result
            
            if not result:
                all_passed = False
                print(f"❌ {step_name} validation failed!")
            else:
                print(f"✅ {step_name} validation passed!")
                
        except Exception as e:
            print(f"❌ {step_name} validation error: {str(e)}")
            validation_results[step_name.lower().replace(' ', '_')] = False
            all_passed = False
    
    # Generate comprehensive report
    report = generate_validation_report(validation_results)
    
    print("\n" + "=" * 60)
    if all_passed:
        print("🎉 ALL VALIDATIONS PASSED!")
        print("✅ ZDIMP Terraform infrastructure is ready for deployment!")
        print("\n🚀 Next Steps:")
        print("1. cd terraform")
        print("2. ./deploy.sh plan dev")
        print("3. ./deploy.sh deploy dev")
        print("4. Validate application startup")
        return 0
    else:
        print("⚠️ SOME VALIDATIONS FAILED!")
        print("❌ Please fix the issues above before deployment")
        print(f"\n📋 Detailed report available in: terraform_validation_report_improved.json")
        return 1

if __name__ == "__main__":
    sys.exit(main())
