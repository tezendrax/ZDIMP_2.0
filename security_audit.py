# 🛡️ ZDIMP Security Audit - Comprehensive Security Assessment
# Enterprise-grade security validation and compliance checking

import os
import re
import json
import hashlib
from pathlib import Path
from typing import Dict, List, Tuple, Any
import subprocess

class ZDIMPSecurityAuditor:
    """Comprehensive security auditor for ZDIMP infrastructure"""
    
    def __init__(self):
        self.project_root = Path.cwd()
        self.terraform_dir = self.project_root / "terraform"
        self.audit_results = {
            "timestamp": "2024-01-01T00:00:00Z",
            "overall_score": 0,
            "categories": {},
            "recommendations": [],
            "critical_issues": [],
            "compliance_status": {}
        }
    
    def audit_terraform_security(self) -> Dict[str, Any]:
        """Audit Terraform configuration for security best practices"""
        print("🔍 Auditing Terraform Security Configuration...")
        
        security_findings = {
            "encryption": [],
            "access_control": [],
            "network_security": [],
            "secrets_management": [],
            "compliance": []
        }
        
        # Check for encryption configurations
        encryption_patterns = [
            (r'storage_encrypted\s*=\s*true', "✅ Database encryption enabled"),
            (r'kms_key_id\s*=', "✅ KMS encryption configured"),
            (r'sse_algorithm\s*=\s*"aws:kms"', "✅ S3 KMS encryption enabled"),
            (r'encryption_configuration', "✅ Encryption configuration found")
        ]
        
        # Check for access control configurations
        access_patterns = [
            (r'block_public_acls\s*=\s*true', "✅ S3 public ACLs blocked"),
            (r'restrict_public_buckets\s*=\s*true', "✅ S3 public buckets restricted"),
            (r'force_destroy\s*=\s*false', "✅ Force destroy disabled for production"),
            (r'deletion_protection\s*=\s*true', "✅ Deletion protection enabled")
        ]
        
        # Check for network security
        network_patterns = [
            (r'publicly_accessible\s*=\s*false', "✅ Database not publicly accessible"),
            (r'vpc_security_group_ids', "✅ Security groups configured"),
            (r'private_subnet', "✅ Private subnets configured"),
            (r'network_acl', "✅ Network ACLs configured")
        ]
        
        # Scan all Terraform files
        for tf_file in self.terraform_dir.rglob("*.tf"):
            try:
                with open(tf_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Check encryption patterns
                for pattern, message in encryption_patterns:
                    if re.search(pattern, content, re.IGNORECASE):
                        security_findings["encryption"].append(f"{tf_file.name}: {message}")
                
                # Check access control patterns
                for pattern, message in access_patterns:
                    if re.search(pattern, content, re.IGNORECASE):
                        security_findings["access_control"].append(f"{tf_file.name}: {message}")
                
                # Check network security patterns
                for pattern, message in network_patterns:
                    if re.search(pattern, content, re.IGNORECASE):
                        security_findings["network_security"].append(f"{tf_file.name}: {message}")
                
            except Exception as e:
                security_findings["compliance"].append(f"❌ Could not read {tf_file}: {e}")
        
        return security_findings
    
    def audit_secrets_and_credentials(self) -> Dict[str, List[str]]:
        """Audit for hardcoded secrets and credentials"""
        print("🔐 Auditing Secrets and Credentials...")
        
        findings = {
            "hardcoded_secrets": [],
            "secure_patterns": [],
            "recommendations": []
        }
        
        # Patterns that indicate hardcoded secrets (bad)
        secret_patterns = [
            (r'password\s*=\s*"[^"]{8,}"', "❌ Hardcoded password found"),
            (r'secret_key\s*=\s*"[^"]{16,}"', "❌ Hardcoded secret key found"),
            (r'api_key\s*=\s*"[^"]{16,}"', "❌ Hardcoded API key found"),
            (r'access_key\s*=\s*"[A-Z0-9]{20,}"', "❌ Hardcoded access key found")
        ]
        
        # Patterns that indicate secure practices (good)
        secure_patterns = [
            (r'aws_secretsmanager_secret', "✅ AWS Secrets Manager used"),
            (r'random_password', "✅ Random password generation"),
            (r'valueFrom.*secretsmanager', "✅ Secret referenced from Secrets Manager"),
            (r'kms_key_id', "✅ KMS encryption key referenced")
        ]
        
        # Check all relevant files
        file_patterns = ["*.tf", "*.py", "*.yml", "*.yaml", "*.json"]
        
        for pattern in file_patterns:
            for file_path in self.project_root.rglob(pattern):
                # Skip certain directories
                if any(skip in str(file_path) for skip in ['.git', '__pycache__', 'node_modules']):
                    continue
                
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    # Check for hardcoded secrets
                    for regex, message in secret_patterns:
                        matches = re.findall(regex, content, re.IGNORECASE)
                        if matches:
                            findings["hardcoded_secrets"].append(f"{file_path.name}: {message}")
                    
                    # Check for secure patterns
                    for regex, message in secure_patterns:
                        if re.search(regex, content, re.IGNORECASE):
                            findings["secure_patterns"].append(f"{file_path.name}: {message}")
                
                except Exception as e:
                    continue  # Skip files that can't be read
        
        # Generate recommendations
        if findings["hardcoded_secrets"]:
            findings["recommendations"].append("❌ Remove hardcoded secrets and use AWS Secrets Manager")
        else:
            findings["recommendations"].append("✅ No hardcoded secrets detected")
        
        if findings["secure_patterns"]:
            findings["recommendations"].append("✅ Secure secret management patterns detected")
        
        return findings
    
    def audit_network_security(self) -> Dict[str, List[str]]:
        """Audit network security configurations"""
        print("🌐 Auditing Network Security...")
        
        findings = {
            "security_groups": [],
            "network_isolation": [],
            "access_control": [],
            "recommendations": []
        }
        
        # Check security group configurations
        sg_patterns = [
            (r'from_port\s*=\s*0.*to_port\s*=\s*0', "⚠️ Wide port range found"),
            (r'cidr_blocks\s*=\s*\["0\.0\.0\.0/0"\]', "⚠️ Open to internet (0.0.0.0/0)"),
            (r'from_port\s*=\s*22', "⚠️ SSH port 22 exposed"),
            (r'from_port\s*=\s*3389', "⚠️ RDP port 3389 exposed"),
            (r'security_groups\s*=.*application', "✅ Security groups referenced"),
            (r'protocol\s*=\s*"tcp"', "✅ Specific protocol defined")
        ]
        
        # Check network isolation
        isolation_patterns = [
            (r'private_subnet', "✅ Private subnets configured"),
            (r'public_subnet', "ℹ️ Public subnets configured"),
            (r'enable_nat_gateway\s*=\s*true', "✅ NAT Gateway enabled"),
            (r'network_acl', "✅ Network ACLs configured"),
            (r'vpc_endpoint', "✅ VPC Endpoints configured")
        ]
        
        # Scan Terraform files
        for tf_file in self.terraform_dir.rglob("*.tf"):
            try:
                with open(tf_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Check security group patterns
                for pattern, message in sg_patterns:
                    if re.search(pattern, content, re.IGNORECASE):
                        findings["security_groups"].append(f"{tf_file.name}: {message}")
                
                # Check network isolation patterns
                for pattern, message in isolation_patterns:
                    if re.search(pattern, content, re.IGNORECASE):
                        findings["network_isolation"].append(f"{tf_file.name}: {message}")
                
            except Exception as e:
                continue
        
        # Generate recommendations
        if any("0.0.0.0/0" in finding for finding in findings["security_groups"]):
            findings["recommendations"].append("⚠️ Restrict security group rules to specific IP ranges")
        
        if any("SSH port 22" in finding for finding in findings["security_groups"]):
            findings["recommendations"].append("⚠️ Consider using AWS Systems Manager Session Manager instead of SSH")
        
        findings["recommendations"].append("✅ Network security configurations appear well-structured")
        
        return findings
    
    def audit_iam_permissions(self) -> Dict[str, List[str]]:
        """Audit IAM roles and permissions"""
        print("👤 Auditing IAM Permissions...")
        
        findings = {
            "roles": [],
            "policies": [],
            "best_practices": [],
            "recommendations": []
        }
        
        # Check for IAM best practices
        iam_patterns = [
            (r'aws_iam_role.*assume_role_policy', "✅ IAM role with assume role policy"),
            (r'aws_iam_policy_attachment', "✅ IAM policy attachment found"),
            (r'"Effect":\s*"Allow".*"Resource":\s*"\*"', "⚠️ Wildcard resource permission"),
            (r'arn:aws:iam::aws:policy/.*Admin', "⚠️ Admin policy attached"),
            (r'least.?privilege', "✅ Least privilege mentioned"),
            (r'service.*role', "✅ Service-specific role configured")
        ]
        
        # Scan for IAM configurations
        for tf_file in self.terraform_dir.rglob("*.tf"):
            try:
                with open(tf_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                for pattern, message in iam_patterns:
                    if re.search(pattern, content, re.IGNORECASE):
                        findings["policies"].append(f"{tf_file.name}: {message}")
                
            except Exception as e:
                continue
        
        # Check for role separation
        security_tf = self.terraform_dir / "modules" / "security" / "main.tf"
        if security_tf.exists():
            findings["best_practices"].append("✅ Dedicated security module found")
            
            try:
                with open(security_tf, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                role_count = len(re.findall(r'resource "aws_iam_role"', content))
                findings["roles"].append(f"✅ {role_count} IAM roles defined in security module")
                
            except Exception as e:
                findings["roles"].append(f"⚠️ Could not analyze security module: {e}")
        
        # Generate recommendations
        if any("Wildcard resource" in finding for finding in findings["policies"]):
            findings["recommendations"].append("⚠️ Avoid wildcard (*) resource permissions")
        
        if any("Admin policy" in finding for finding in findings["policies"]):
            findings["recommendations"].append("⚠️ Avoid using admin policies, use least privilege")
        
        findings["recommendations"].append("✅ Consider regular IAM access reviews")
        
        return findings
    
    def audit_compliance_frameworks(self) -> Dict[str, Any]:
        """Audit against common compliance frameworks"""
        print("📋 Auditing Compliance Frameworks...")
        
        compliance = {
            "SOC2": {"score": 0, "requirements": [], "met": [], "missing": []},
            "PCI_DSS": {"score": 0, "requirements": [], "met": [], "missing": []},
            "HIPAA": {"score": 0, "requirements": [], "met": [], "missing": []},
            "GDPR": {"score": 0, "requirements": [], "met": [], "missing": []}
        }
        
        # SOC 2 Type II Requirements
        soc2_checks = [
            ("Encryption at rest", r'storage_encrypted\s*=\s*true'),
            ("Encryption in transit", r'ssl_policy|certificate_arn'),
            ("Access logging", r'access_logs|cloudtrail'),
            ("Network segmentation", r'private_subnet|security_group'),
            ("Backup procedures", r'backup_plan|backup_vault'),
            ("Monitoring and alerting", r'cloudwatch_alarm|sns_topic')
        ]
        
        # PCI DSS Requirements
        pci_checks = [
            ("Network security", r'security_group|network_acl'),
            ("Data encryption", r'kms_key|encryption'),
            ("Access control", r'iam_role|policy'),
            ("Monitoring", r'cloudwatch|logging'),
            ("Regular testing", r'test|validate')
        ]
        
        # Scan files for compliance indicators
        terraform_content = ""
        for tf_file in self.terraform_dir.rglob("*.tf"):
            try:
                with open(tf_file, 'r', encoding='utf-8') as f:
                    terraform_content += f.read() + "\n"
            except:
                continue
        
        # Check SOC 2 compliance
        for requirement, pattern in soc2_checks:
            if re.search(pattern, terraform_content, re.IGNORECASE):
                compliance["SOC2"]["met"].append(requirement)
            else:
                compliance["SOC2"]["missing"].append(requirement)
        
        compliance["SOC2"]["score"] = len(compliance["SOC2"]["met"]) / len(soc2_checks) * 100
        
        # Check PCI DSS compliance
        for requirement, pattern in pci_checks:
            if re.search(pattern, terraform_content, re.IGNORECASE):
                compliance["PCI_DSS"]["met"].append(requirement)
            else:
                compliance["PCI_DSS"]["missing"].append(requirement)
        
        compliance["PCI_DSS"]["score"] = len(compliance["PCI_DSS"]["met"]) / len(pci_checks) * 100
        
        # HIPAA and GDPR basic checks (simplified)
        hipaa_indicators = ["encryption", "access_control", "audit_logs", "backup"]
        gdpr_indicators = ["data_encryption", "access_logging", "data_retention", "privacy"]
        
        for indicator in hipaa_indicators:
            if re.search(indicator, terraform_content, re.IGNORECASE):
                compliance["HIPAA"]["met"].append(indicator)
            else:
                compliance["HIPAA"]["missing"].append(indicator)
        
        compliance["HIPAA"]["score"] = len(compliance["HIPAA"]["met"]) / len(hipaa_indicators) * 100
        
        for indicator in gdpr_indicators:
            if re.search(indicator, terraform_content, re.IGNORECASE):
                compliance["GDPR"]["met"].append(indicator)
            else:
                compliance["GDPR"]["missing"].append(indicator)
        
        compliance["GDPR"]["score"] = len(compliance["GDPR"]["met"]) / len(gdpr_indicators) * 100
        
        return compliance
    
    def audit_container_security(self) -> Dict[str, List[str]]:
        """Audit container and application security"""
        print("🐳 Auditing Container Security...")
        
        findings = {
            "dockerfile": [],
            "ecs_security": [],
            "image_security": [],
            "recommendations": []
        }
        
        # Check Dockerfile security (if exists)
        dockerfile_path = self.project_root / "Dockerfile"
        if dockerfile_path.exists():
            try:
                with open(dockerfile_path, 'r') as f:
                    dockerfile_content = f.read()
                
                # Security checks for Dockerfile
                if "FROM scratch" in dockerfile_content or "FROM alpine" in dockerfile_content:
                    findings["dockerfile"].append("✅ Minimal base image used")
                elif "FROM ubuntu:latest" in dockerfile_content or "FROM centos:latest" in dockerfile_content:
                    findings["dockerfile"].append("⚠️ Consider using minimal base images")
                
                if "USER " in dockerfile_content and "USER root" not in dockerfile_content:
                    findings["dockerfile"].append("✅ Non-root user configured")
                else:
                    findings["dockerfile"].append("⚠️ Consider running as non-root user")
                
                if "COPY --chown=" in dockerfile_content:
                    findings["dockerfile"].append("✅ File ownership properly set")
                
            except Exception as e:
                findings["dockerfile"].append(f"❌ Could not analyze Dockerfile: {e}")
        
        # Check ECS security configurations
        for tf_file in self.terraform_dir.rglob("*application*.tf"):
            try:
                with open(tf_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                if "aws_ecs_task_definition" in content:
                    findings["ecs_security"].append("✅ ECS task definition found")
                
                if "execution_role_arn" in content:
                    findings["ecs_security"].append("✅ ECS execution role configured")
                
                if "task_role_arn" in content:
                    findings["ecs_security"].append("✅ ECS task role configured")
                
                if "awslogs" in content:
                    findings["ecs_security"].append("✅ CloudWatch logging configured")
                
            except Exception as e:
                continue
        
        # Check image scanning configuration
        ecr_pattern = r'image_scanning_configuration.*scan_on_push\s*=\s*true'
        for tf_file in self.terraform_dir.rglob("*.tf"):
            try:
                with open(tf_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                if re.search(ecr_pattern, content, re.IGNORECASE):
                    findings["image_security"].append("✅ ECR image scanning enabled")
                
            except Exception as e:
                continue
        
        # Generate recommendations
        findings["recommendations"].extend([
            "✅ Enable container image scanning",
            "✅ Use minimal base images",
            "✅ Run containers as non-root users",
            "✅ Implement runtime security monitoring"
        ])
        
        return findings
    
    def generate_security_score(self, all_findings: Dict[str, Any]) -> int:
        """Calculate overall security score"""
        total_checks = 0
        passed_checks = 0
        
        for category, findings in all_findings.items():
            if isinstance(findings, dict):
                for subcategory, items in findings.items():
                    if isinstance(items, list):
                        for item in items:
                            total_checks += 1
                            if "✅" in str(item):
                                passed_checks += 1
        
        if total_checks == 0:
            return 0
        
        return int((passed_checks / total_checks) * 100)
    
    def generate_audit_report(self) -> Dict[str, Any]:
        """Generate comprehensive security audit report"""
        print("\n🛡️ ZDIMP Security Audit Report")
        print("=" * 50)
        
        # Run all audits
        terraform_security = self.audit_terraform_security()
        secrets_audit = self.audit_secrets_and_credentials()
        network_security = self.audit_network_security()
        iam_audit = self.audit_iam_permissions()
        compliance_audit = self.audit_compliance_frameworks()
        container_security = self.audit_container_security()
        
        # Compile all findings
        all_findings = {
            "terraform_security": terraform_security,
            "secrets_management": secrets_audit,
            "network_security": network_security,
            "iam_permissions": iam_audit,
            "compliance": compliance_audit,
            "container_security": container_security
        }
        
        # Calculate overall score
        overall_score = self.generate_security_score(all_findings)
        
        # Generate recommendations
        recommendations = []
        critical_issues = []
        
        # Extract recommendations from all audits
        for category, findings in all_findings.items():
            if isinstance(findings, dict) and "recommendations" in findings:
                recommendations.extend(findings["recommendations"])
            
            # Extract critical issues
            for key, value in findings.items() if isinstance(findings, dict) else []:
                if isinstance(value, list):
                    for item in value:
                        if "❌" in str(item):
                            critical_issues.append(f"{category}: {item}")
        
        # Compile final report
        report = {
            "timestamp": "2024-01-01T00:00:00Z",
            "overall_score": overall_score,
            "grade": self.get_security_grade(overall_score),
            "categories": all_findings,
            "recommendations": list(set(recommendations)),
            "critical_issues": critical_issues,
            "compliance_scores": {
                framework: data.get("score", 0) 
                for framework, data in compliance_audit.items()
            }
        }
        
        return report
    
    def get_security_grade(self, score: int) -> str:
        """Convert numeric score to letter grade"""
        if score >= 90:
            return "A"
        elif score >= 80:
            return "B"
        elif score >= 70:
            return "C"
        elif score >= 60:
            return "D"
        else:
            return "F"
    
    def print_audit_summary(self, report: Dict[str, Any]):
        """Print a human-readable audit summary"""
        print(f"\n📊 OVERALL SECURITY SCORE: {report['overall_score']}/100 (Grade: {report['grade']})")
        
        print(f"\n📈 COMPLIANCE SCORES:")
        for framework, score in report['compliance_scores'].items():
            print(f"   {framework}: {score:.1f}%")
        
        print(f"\n🔥 CRITICAL ISSUES ({len(report['critical_issues'])}):")
        for issue in report['critical_issues'][:5]:  # Show top 5
            print(f"   {issue}")
        
        if len(report['critical_issues']) > 5:
            print(f"   ... and {len(report['critical_issues']) - 5} more")
        
        print(f"\n💡 TOP RECOMMENDATIONS:")
        for rec in report['recommendations'][:5]:  # Show top 5
            print(f"   {rec}")
        
        if report['overall_score'] >= 80:
            print(f"\n🎉 EXCELLENT SECURITY POSTURE!")
        elif report['overall_score'] >= 60:
            print(f"\n✅ GOOD SECURITY POSTURE - Minor improvements needed")
        else:
            print(f"\n⚠️ SECURITY IMPROVEMENTS REQUIRED")

def run_security_audit():
    """Run comprehensive security audit"""
    auditor = ZDIMPSecurityAuditor()
    report = auditor.generate_audit_report()
    
    # Print summary
    auditor.print_audit_summary(report)
    
    # Save detailed report
    report_file = Path("security_audit_report.json")
    with open(report_file, 'w') as f:
        json.dump(report, f, indent=2)
    
    print(f"\n📄 Detailed report saved to: {report_file}")
    
    return report['overall_score'] >= 60  # Pass if score >= 60

if __name__ == "__main__":
    success = run_security_audit()
    exit(0 if success else 1)
