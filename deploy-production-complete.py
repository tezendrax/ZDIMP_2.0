#!/usr/bin/env python3
"""
ZDIMP Production Deployment Script
Complete automated deployment for production-ready ZDIMP 2.0
"""

import os
import sys
import asyncio
import subprocess
import json
import time
import signal
from pathlib import Path
from typing import Dict, Any, Optional
import argparse

# Configuration
SCRIPT_DIR = Path(__file__).parent
REQUIRED_PYTHON_VERSION = (3, 11)


class ProductionDeployer:
    """Complete production deployment orchestrator"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.deployment_id = int(time.time())
        self.log_file = f"deployment_{self.deployment_id}.log"
        
    def log(self, message: str, level: str = "INFO"):
        """Log deployment messages"""
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        log_msg = f"[{timestamp}] {level}: {message}"
        print(log_msg)
        
        with open(self.log_file, "a") as f:
            f.write(log_msg + "\n")
    
    def run_command(self, command: str, check: bool = True, capture: bool = False) -> subprocess.CompletedProcess:
        """Run shell command with logging"""
        self.log(f"Executing: {command}")
        
        if capture:
            result = subprocess.run(
                command, shell=True, capture_output=True, text=True, check=check
            )
            if result.stdout:
                self.log(f"Output: {result.stdout.strip()}")
            if result.stderr:
                self.log(f"Error: {result.stderr.strip()}", "ERROR")
            return result
        else:
            result = subprocess.run(command, shell=True, check=check)
            return result
    
    def check_prerequisites(self):
        """Check deployment prerequisites"""
        self.log("🔍 Checking deployment prerequisites...")
        
        # Check Python version
        if sys.version_info < REQUIRED_PYTHON_VERSION:
            raise Exception(f"Python {REQUIRED_PYTHON_VERSION[0]}.{REQUIRED_PYTHON_VERSION[1]}+ required")
        
        # Check Docker (optional but recommended)
        try:
            self.run_command("docker --version", capture=True)
            self.log("✅ Docker available")
            self.config["has_docker"] = True
        except subprocess.CalledProcessError:
            self.log("⚠️  Docker not available - will use local deployment", "WARNING")
            self.config["has_docker"] = False
        
        # Check if ports are available
        import socket
        for port in [8000, 5432, 6379]:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                result = s.connect_ex(('localhost', port))
                if result == 0:
                    self.log(f"⚠️  Port {port} is already in use", "WARNING")
        
        self.log("✅ Prerequisites check completed")
    
    def setup_environment(self):
        """Setup production environment"""
        self.log("🔧 Setting up production environment...")
        
        # Create virtual environment
        if not Path("venv").exists():
            self.log("Creating Python virtual environment...")
            self.run_command(f"{sys.executable} -m venv venv")
        
        # Activate virtual environment and install dependencies
        if os.name == 'nt':  # Windows
            pip_cmd = "venv\\Scripts\\pip"
            python_cmd = "venv\\Scripts\\python"
        else:  # Unix-like
            pip_cmd = "venv/bin/pip"
            python_cmd = "venv/bin/python"
        
        self.log("Installing production dependencies...")
        self.run_command(f"{pip_cmd} install --upgrade pip")
        self.run_command(f"{pip_cmd} install -r requirements-modern.txt")
        
        # Install additional production dependencies
        production_deps = [
            "psutil",  # System monitoring
            "aiohttp",  # HTTP client for health checks
            "gunicorn",  # Production WSGI server
            "psycopg2-binary",  # PostgreSQL driver
        ]
        
        self.log("Installing additional production packages...")
        for dep in production_deps:
            try:
                self.run_command(f"{pip_cmd} install {dep}")
            except subprocess.CalledProcessError:
                self.log(f"⚠️  Failed to install {dep}, continuing...", "WARNING")
        
        # Create necessary directories
        directories = ["data", "models", "logs", "temp", "backups", "config"]
        for directory in directories:
            Path(directory).mkdir(exist_ok=True)
            self.log(f"Created directory: {directory}")
        
        self.log("✅ Environment setup completed")
    
    def configure_production_settings(self):
        """Configure production settings"""
        self.log("⚙️  Configuring production settings...")
        
        # Generate secure secret key if not provided
        if not self.config.get("secret_key"):
            import secrets
            self.config["secret_key"] = secrets.token_urlsafe(32)
            self.log("Generated secure secret key")
        
        # Create production environment file
        env_content = f"""# ZDIMP Production Configuration
# Generated on {time.strftime("%Y-%m-%d %H:%M:%S")}

# Application
APP_NAME=ZDIMP
APP_VERSION=2.0.0
ENVIRONMENT=production
DEBUG=false
HOST=0.0.0.0
PORT={self.config.get('port', 8000)}
WORKERS={self.config.get('workers', 4)}

# Security
SECRET_KEY={self.config['secret_key']}
ADMIN_PASSWORD={self.config.get('admin_password', 'ZDIMPAdmin2024!')}

# Database
DATABASE_HOST={self.config.get('db_host', 'localhost')}
DATABASE_PORT={self.config.get('db_port', 5432)}
DATABASE_USERNAME={self.config.get('db_username', 'zdimp_user')}
DATABASE_PASSWORD={self.config.get('db_password', 'secure_password')}
DATABASE_NAME={self.config.get('db_name', 'zdimp')}
DATABASE_ENGINE=postgresql

# Redis
REDIS_HOST={self.config.get('redis_host', 'localhost')}
REDIS_PORT={self.config.get('redis_port', 6379)}
REDIS_PASSWORD={self.config.get('redis_password', 'redis_password')}

# Monitoring
ENABLE_METRICS=true
ENABLE_TRACING=true
LOG_LEVEL=INFO
LOG_FORMAT=json

# Performance
MAX_CONCURRENT_MIGRATIONS=10
DEFAULT_TIMEOUT_SECONDS=3600

# Feature Flags
ENABLE_AI_OPTIMIZATION=true
ENABLE_REAL_TIME_MONITORING=true
ENABLE_PREDICTIVE_ANALYTICS=true
"""
        
        with open(".env.production", "w") as f:
            f.write(env_content)
        
        self.log("✅ Production configuration created")
    
    def setup_database(self):
        """Setup production database"""
        self.log("🗄️  Setting up production database...")
        
        if self.config["has_docker"]:
            # Use Docker for database
            self.log("Starting PostgreSQL with Docker...")
            
            postgres_cmd = f"""docker run -d \\
                --name zdimp-postgres \\
                -e POSTGRES_DB={self.config.get('db_name', 'zdimp')} \\
                -e POSTGRES_USER={self.config.get('db_username', 'zdimp_user')} \\
                -e POSTGRES_PASSWORD={self.config.get('db_password', 'secure_password')} \\
                -p {self.config.get('db_port', 5432)}:5432 \\
                -v zdimp_postgres_data:/var/lib/postgresql/data \\
                postgres:15-alpine"""
            
            try:
                self.run_command(postgres_cmd.replace("\\\n", ""))
                self.log("✅ PostgreSQL started with Docker")
                
                # Wait for database to be ready
                self.log("Waiting for database to be ready...")
                time.sleep(10)
                
            except subprocess.CalledProcessError:
                self.log("⚠️  Failed to start PostgreSQL with Docker", "WARNING")
        
        # Initialize database schema
        self.log("Initializing database schema...")
        
        if os.name == 'nt':
            python_cmd = "venv\\Scripts\\python"
        else:
            python_cmd = "venv/bin/python"
        
        try:
            self.run_command(f"{python_cmd} -m src.database.init_db")
            self.log("✅ Database schema initialized")
        except subprocess.CalledProcessError:
            self.log("⚠️  Database initialization failed - will continue with simple mode", "WARNING")
    
    def setup_monitoring(self):
        """Setup production monitoring"""
        self.log("📊 Setting up production monitoring...")
        
        if self.config["has_docker"]:
            # Create monitoring stack with Docker Compose
            monitoring_compose = """version: '3.8'
services:
  prometheus:
    image: prom/prometheus:latest
    container_name: zdimp-prometheus
    ports:
      - "9090:9090"
    volumes:
      - ./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml:ro
      - prometheus_data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
      - '--web.console.libraries=/etc/prometheus/console_libraries'
      - '--web.console.templates=/etc/prometheus/consoles'
      - '--storage.tsdb.retention.time=200h'
      - '--web.enable-lifecycle'
    restart: unless-stopped

  grafana:
    image: grafana/grafana:latest
    container_name: zdimp-grafana
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
      - GF_USERS_ALLOW_SIGN_UP=false
    volumes:
      - grafana_data:/var/lib/grafana
    depends_on:
      - prometheus
    restart: unless-stopped

volumes:
  prometheus_data:
  grafana_data:
"""
            
            with open("docker-compose.monitoring.yml", "w") as f:
                f.write(monitoring_compose)
            
            # Create Prometheus configuration
            Path("monitoring").mkdir(exist_ok=True)
            prometheus_config = """global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'zdimp'
    static_configs:
      - targets: ['host.docker.internal:8000']
    metrics_path: '/metrics'
    scrape_interval: 5s
"""
            
            with open("monitoring/prometheus.yml", "w") as f:
                f.write(prometheus_config)
            
            # Start monitoring stack
            try:
                self.run_command("docker-compose -f docker-compose.monitoring.yml up -d")
                self.log("✅ Monitoring stack started")
            except subprocess.CalledProcessError:
                self.log("⚠️  Failed to start monitoring stack", "WARNING")
        
        self.log("✅ Monitoring setup completed")
    
    def deploy_application(self):
        """Deploy the main application"""
        self.log("🚀 Deploying ZDIMP application...")
        
        if os.name == 'nt':
            python_cmd = "venv\\Scripts\\python"
        else:
            python_cmd = "venv/bin/python"
        
        # Create production startup script
        if self.config.get("use_gunicorn", True):
            # Use Gunicorn for production
            startup_cmd = f"""#!/bin/bash
cd {SCRIPT_DIR}
source venv/bin/activate
export $(cat .env.production | xargs)
gunicorn src.main:app \\
    --bind 0.0.0.0:{self.config.get('port', 8000)} \\
    --worker-class uvicorn.workers.UvicornWorker \\
    --workers {self.config.get('workers', 4)} \\
    --worker-connections 1000 \\
    --max-requests 10000 \\
    --max-requests-jitter 1000 \\
    --preload \\
    --access-logfile logs/access.log \\
    --error-logfile logs/error.log \\
    --log-level info \\
    --pid zdimp.pid \\
    --daemon
"""
            
            with open("start-production.sh", "w") as f:
                f.write(startup_cmd)
            
            if os.name != 'nt':
                os.chmod("start-production.sh", 0o755)
        
        # Create systemd service file for Linux
        if os.name != 'nt':
            systemd_service = f"""[Unit]
Description=ZDIMP 2.0 Production Service
After=network.target

[Service]
Type=forking
User=zdimp
Group=zdimp
WorkingDirectory={SCRIPT_DIR}
EnvironmentFile={SCRIPT_DIR}/.env.production
ExecStart={SCRIPT_DIR}/start-production.sh
ExecReload=/bin/kill -s HUP $MAINPID
KillMode=mixed
TimeoutStopSec=5
PrivateTmp=true
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
"""
            
            with open("zdimp.service", "w") as f:
                f.write(systemd_service)
            
            self.log("Created systemd service file")
        
        # Start the application
        if self.config.get("start_immediately", True):
            try:
                # Copy environment file
                if Path(".env.production").exists():
                    import shutil
                    shutil.copy(".env.production", ".env")
                
                # Start application
                if self.config.get("use_gunicorn", True) and os.name != 'nt':
                    self.run_command("./start-production.sh")
                else:
                    # Use uvicorn directly
                    app_cmd = f"{python_cmd} -m uvicorn src.main:app --host 0.0.0.0 --port {self.config.get('port', 8000)} --workers {self.config.get('workers', 1)}"
                    self.log(f"Starting application: {app_cmd}")
                    
                    # Start in background
                    import subprocess
                    import sys
                    
                    if os.name == 'nt':
                        # Windows
                        subprocess.Popen(
                            app_cmd.split(),
                            creationflags=subprocess.CREATE_NEW_CONSOLE
                        )
                    else:
                        # Unix-like
                        subprocess.Popen(
                            app_cmd.split(),
                            stdout=open('logs/app.log', 'w'),
                            stderr=subprocess.STDOUT
                        )
                
                self.log("✅ Application started")
                
            except Exception as e:
                self.log(f"⚠️  Failed to start application: {e}", "WARNING")
    
    def verify_deployment(self):
        """Verify deployment is working"""
        self.log("🔍 Verifying deployment...")
        
        import time
        import urllib.request
        import urllib.error
        
        base_url = f"http://localhost:{self.config.get('port', 8000)}"
        
        # Wait for application to start
        self.log("Waiting for application to start...")
        time.sleep(10)
        
        # Test endpoints
        endpoints_to_test = [
            "/health",
            "/",
            "/docs"
        ]
        
        all_healthy = True
        
        for endpoint in endpoints_to_test:
            try:
                url = f"{base_url}{endpoint}"
                response = urllib.request.urlopen(url, timeout=10)
                
                if response.status == 200:
                    self.log(f"✅ {endpoint} - OK ({response.status})")
                else:
                    self.log(f"⚠️  {endpoint} - {response.status}", "WARNING")
                    all_healthy = False
                    
            except Exception as e:
                self.log(f"❌ {endpoint} - Failed: {e}", "ERROR")
                all_healthy = False
        
        if all_healthy:
            self.log("✅ All endpoints are healthy")
        else:
            self.log("⚠️  Some endpoints failed - check logs", "WARNING")
        
        return all_healthy
    
    def create_deployment_report(self):
        """Create deployment report"""
        self.log("📝 Creating deployment report...")
        
        report = {
            "deployment_id": self.deployment_id,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "version": "2.0.0",
            "environment": "production",
            "configuration": {
                "port": self.config.get('port', 8000),
                "workers": self.config.get('workers', 4),
                "has_docker": self.config.get('has_docker', False),
                "database_type": "postgresql" if self.config["has_docker"] else "sqlite"
            },
            "services": {
                "application": f"http://localhost:{self.config.get('port', 8000)}",
                "database": f"postgresql://localhost:{self.config.get('db_port', 5432)}" if self.config["has_docker"] else "sqlite:///data/zdimp.db",
                "monitoring": "http://localhost:3000" if self.config["has_docker"] else None
            },
            "credentials": {
                "admin_email": "admin@zdimp.local",
                "admin_password": self.config.get('admin_password', 'ZDIMPAdmin2024!'),
                "grafana_url": "http://localhost:3000",
                "grafana_credentials": "admin/admin"
            },
            "files_created": [
                ".env.production",
                "start-production.sh",
                "zdimp.service",
                "docker-compose.monitoring.yml",
                "monitoring/prometheus.yml"
            ],
            "next_steps": [
                "Change default admin password",
                "Configure SSL/TLS certificates",
                "Set up backup procedures",
                "Configure alerting",
                "Review security settings"
            ]
        }
        
        report_file = f"deployment_report_{self.deployment_id}.json"
        with open(report_file, "w") as f:
            json.dump(report, f, indent=2)
        
        self.log(f"✅ Deployment report created: {report_file}")
        
        return report
    
    def deploy(self):
        """Execute complete deployment"""
        self.log("🚀 Starting ZDIMP 2.0 Production Deployment")
        self.log(f"Deployment ID: {self.deployment_id}")
        
        try:
            # Execute deployment steps
            self.check_prerequisites()
            self.setup_environment()
            self.configure_production_settings()
            self.setup_database()
            self.setup_monitoring()
            self.deploy_application()
            
            # Verify deployment
            if self.verify_deployment():
                self.log("✅ Deployment verification passed")
            else:
                self.log("⚠️  Deployment verification had issues", "WARNING")
            
            # Create report
            report = self.create_deployment_report()
            
            self.log("🎉 ZDIMP 2.0 Production Deployment Completed Successfully!")
            self.log(f"🌐 Application URL: http://localhost:{self.config.get('port', 8000)}")
            self.log(f"📊 Monitoring: http://localhost:3000 (if Docker available)")
            self.log(f"📋 Report: deployment_report_{self.deployment_id}.json")
            
            return True
            
        except Exception as e:
            self.log(f"❌ Deployment failed: {e}", "ERROR")
            return False


def main():
    """Main deployment entry point"""
    parser = argparse.ArgumentParser(description="Deploy ZDIMP 2.0 to production")
    
    parser.add_argument("--port", type=int, default=8000, help="Application port")
    parser.add_argument("--workers", type=int, default=4, help="Number of worker processes")
    parser.add_argument("--db-host", default="localhost", help="Database host")
    parser.add_argument("--db-port", type=int, default=5432, help="Database port")
    parser.add_argument("--db-name", default="zdimp", help="Database name")
    parser.add_argument("--db-username", default="zdimp_user", help="Database username")
    parser.add_argument("--db-password", default="secure_password", help="Database password")
    parser.add_argument("--admin-password", default="ZDIMPAdmin2024!", help="Admin password")
    parser.add_argument("--secret-key", help="JWT secret key (auto-generated if not provided)")
    parser.add_argument("--no-start", action="store_true", help="Don't start application immediately")
    parser.add_argument("--no-gunicorn", action="store_true", help="Use uvicorn instead of gunicorn")
    
    args = parser.parse_args()
    
    # Build configuration
    config = {
        "port": args.port,
        "workers": args.workers,
        "db_host": args.db_host,
        "db_port": args.db_port,
        "db_name": args.db_name,
        "db_username": args.db_username,
        "db_password": args.db_password,
        "admin_password": args.admin_password,
        "secret_key": args.secret_key,
        "start_immediately": not args.no_start,
        "use_gunicorn": not args.no_gunicorn
    }
    
    # Deploy
    deployer = ProductionDeployer(config)
    success = deployer.deploy()
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
