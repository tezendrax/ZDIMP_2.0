#!/usr/bin/env python3
"""
ZDIMP Demo Runner
Cost-effective real-time migration demonstration
"""

import asyncio
import sys
import os
import subprocess
import time
from pathlib import Path

def check_python_version():
    """Check if Python version is compatible"""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8+ is required")
        sys.exit(1)
    print(f"✅ Python {sys.version.split()[0]} detected")

def install_requirements():
    """Install required packages"""
    print("📦 Installing demo requirements...")
    try:
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "-r", "requirements_demo.txt"
        ])
        print("✅ Requirements installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install requirements: {e}")
        return False

def create_directories():
    """Create necessary directories"""
    directories = ["static", "templates", "logs"]
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
    print("✅ Directories created")

def run_demo():
    """Run the demo application"""
    print("🚀 Starting ZDIMP Demo...")
    print("=" * 50)
    print("🎯 DEMO FEATURES:")
    print("• Real-time data migration with SQLite")
    print("• Live system metrics and monitoring")
    print("• WebSocket-based real-time updates")
    print("• Free API data sources (weather, crypto, news)")
    print("• Interactive dashboard with charts")
    print("• Cost-effective alternative to AWS")
    print("=" * 50)
    print()
    print("🌐 Access the demo at: http://localhost:8000")
    print("📊 API documentation: http://localhost:8000/docs")
    print("🔧 Health check: http://localhost:8000/health")
    print()
    print("Press Ctrl+C to stop the demo")
    print("=" * 50)
    
    try:
        # Import and run the demo API
        from src.demo_api import app
        import uvicorn
        
        uvicorn.run(
            app,
            host="0.0.0.0",
            port=8000,
            log_level="info",
            reload=False
        )
    except KeyboardInterrupt:
        print("\n🛑 Demo stopped by user")
    except Exception as e:
        print(f"❌ Error running demo: {e}")
        sys.exit(1)

def main():
    """Main function"""
    print("🎉 ZDIMP Demo Platform")
    print("Cost-effective real-time migration demonstration")
    print("=" * 50)
    
    # Check Python version
    check_python_version()
    
    # Create directories
    create_directories()
    
    # Install requirements
    if not install_requirements():
        sys.exit(1)
    
    # Run demo
    run_demo()

if __name__ == "__main__":
    main()
