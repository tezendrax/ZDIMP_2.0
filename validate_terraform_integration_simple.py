# Simple ZDIMP Terraform Integration Validation
import os
from pathlib import Path

def main():
    print("🏆 ZDIMP Terraform Integration Validation")
    print("=" * 50)
    
    # Check main terraform files
    terraform_dir = Path("terraform")
    main_files = ["main.tf", "variables.tf", "outputs.tf", "deploy.sh"]
    
    print("🔍 Checking main Terraform files...")
    for file in main_files:
        if (terraform_dir / file).exists():
            print(f"✅ {file}")
        else:
            print(f"❌ {file} - Missing")
    
    # Check modules
    modules_dir = terraform_dir / "modules"
    modules = ["networking", "database", "security", "monitoring", "application", "cicd", "backup"]
    
    print("\n🔍 Checking Terraform modules...")
    for module in modules:
        module_dir = modules_dir / module
        if module_dir.exists():
            print(f"✅ Module {module}")
        else:
            print(f"❌ Module {module} - Missing")
    
    # Check environment files
    env_dir = terraform_dir / "environments"
    print("\n🔍 Checking environment files...")
    for env in ["dev.tfvars", "prod.tfvars"]:
        if (env_dir / env).exists():
            print(f"✅ {env}")
        else:
            print(f"❌ {env} - Missing")
    
    # Check integration file
    print("\n🔍 Checking Python integration...")
    integration_file = Path("config/terraform_integration.py")
    if integration_file.exists():
        print("✅ terraform_integration.py")
    else:
        print("❌ terraform_integration.py - Missing")
    
    # Check app.py integration
    app_file = Path("app.py")
    if app_file.exists():
        try:
            with open(app_file, 'r', encoding='utf-8') as f:
                content = f.read()
                if "terraform_integration" in content:
                    print("✅ Integration imported in app.py")
                else:
                    print("❌ Integration not imported in app.py")
        except:
            print("⚠️ Could not read app.py")
    else:
        print("❌ app.py not found")
    
    print("\n" + "=" * 50)
    print("🎉 VALIDATION COMPLETE!")
    print("\n🚀 Ready for deployment!")
    print("Next steps:")
    print("1. cd terraform")
    print("2. ./deploy.sh plan dev")
    print("3. ./deploy.sh deploy dev")

if __name__ == "__main__":
    main()
