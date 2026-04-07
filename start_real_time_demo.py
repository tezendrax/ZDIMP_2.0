#!/usr/bin/env python3
"""
ZDIMP Real-Time Migration Demo Startup Script
Starts both the main ZDIMP application and the real-time migration system
"""

import subprocess
import sys
import time
import webbrowser
import threading
from pathlib import Path

def print_banner():
    """Print startup banner"""
    print("="*80)
    print("🚀 ZDIMP REAL-TIME MIGRATION DEMO")
    print("="*80)
    print("Starting both ZDIMP main application and real-time migration system...")
    print("="*80)

def check_dependencies():
    """Check if required dependencies are installed"""
    print("🔍 Checking dependencies...")
    
    required_packages = [
        'fastapi', 'uvicorn', 'aiohttp', 'psutil', 'faker', 
        'flask', 'flask-cors', 'sqlalchemy'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package)
            print(f"  ✅ {package}")
        except ImportError:
            print(f"  ❌ {package}")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\n❌ Missing packages: {', '.join(missing_packages)}")
        print("Install them with: pip install -r requirements.txt")
        return False
    
    print("✅ All dependencies are installed!")
    return True

def start_real_time_app():
    """Start the real-time migration FastAPI application"""
    print("\n🚀 Starting Real-Time Migration API...")
    try:
        subprocess.run([
            sys.executable, "app_real_time.py"
        ], check=True)
    except subprocess.CalledProcessError as e:
        print(f"❌ Error starting real-time app: {e}")
    except KeyboardInterrupt:
        print("\n⏹️  Real-time app stopped")

def start_main_app():
    """Start the main ZDIMP Flask application"""
    print("\n🚀 Starting Main ZDIMP Application...")
    try:
        subprocess.run([
            sys.executable, "app.py"
        ], check=True)
    except subprocess.CalledProcessError as e:
        print(f"❌ Error starting main app: {e}")
    except KeyboardInterrupt:
        print("\n⏹️  Main app stopped")

def open_browsers():
    """Open web browsers to the applications"""
    time.sleep(3)  # Wait for apps to start
    
    print("\n🌐 Opening web browsers...")
    
    # Open real-time migration dashboard
    try:
        webbrowser.open("http://localhost:8000")
        print("  ✅ Real-Time Migration Dashboard: http://localhost:8000")
    except Exception as e:
        print(f"  ❌ Could not open real-time dashboard: {e}")
    
    # Open main ZDIMP dashboard
    try:
        webbrowser.open("http://localhost:5000")
        print("  ✅ Main ZDIMP Dashboard: http://localhost:5000")
    except Exception as e:
        print(f"  ❌ Could not open main dashboard: {e}")

def run_demo():
    """Run the command line demo"""
    print("\n🎮 Running Command Line Demo...")
    try:
        subprocess.run([
            sys.executable, "demo_real_time_migration.py"
        ], check=True)
    except subprocess.CalledProcessError as e:
        print(f"❌ Error running demo: {e}")
    except KeyboardInterrupt:
        print("\n⏹️  Demo stopped")

def main():
    """Main function"""
    print_banner()
    
    # Check dependencies
    if not check_dependencies():
        sys.exit(1)
    
    print("\n" + "="*80)
    print("CHOOSE YOUR DEMO MODE")
    print("="*80)
    print("1. 🌐 Web Dashboard Mode (Recommended)")
    print("   - Real-time migration dashboard")
    print("   - Interactive web interface")
    print("   - Live data visualization")
    print()
    print("2. 🎮 Command Line Demo")
    print("   - Terminal-based demonstration")
    print("   - Real-time progress updates")
    print("   - Live API data display")
    print()
    print("3. 🚀 Both Applications")
    print("   - Start both main ZDIMP and real-time migration")
    print("   - Full feature demonstration")
    print()
    print("4. 📚 API Setup Instructions")
    print("   - Show how to get free API keys")
    print("   - Configure real data sources")
    print()
    
    while True:
        try:
            choice = input("Enter your choice (1-4): ").strip()
            
            if choice == "1":
                print("\n🌐 Starting Web Dashboard Mode...")
                print("Real-Time Migration Dashboard will open in your browser")
                print("Press Ctrl+C to stop")
                
                # Start real-time app in a thread
                app_thread = threading.Thread(target=start_real_time_app)
                app_thread.daemon = True
                app_thread.start()
                
                # Open browser
                browser_thread = threading.Thread(target=open_browsers)
                browser_thread.daemon = True
                browser_thread.start()
                
                # Wait for user to stop
                try:
                    while True:
                        time.sleep(1)
                except KeyboardInterrupt:
                    print("\n⏹️  Stopping web dashboard...")
                    break
                    
            elif choice == "2":
                print("\n🎮 Starting Command Line Demo...")
                run_demo()
                break
                
            elif choice == "3":
                print("\n🚀 Starting Both Applications...")
                print("Both dashboards will open in your browser")
                print("Press Ctrl+C to stop")
                
                # Start both apps in threads
                real_time_thread = threading.Thread(target=start_real_time_app)
                real_time_thread.daemon = True
                real_time_thread.start()
                
                main_app_thread = threading.Thread(target=start_main_app)
                main_app_thread.daemon = True
                main_app_thread.start()
                
                # Open browsers
                browser_thread = threading.Thread(target=open_browsers)
                browser_thread.daemon = True
                browser_thread.start()
                
                # Wait for user to stop
                try:
                    while True:
                        time.sleep(1)
                except KeyboardInterrupt:
                    print("\n⏹️  Stopping applications...")
                    break
                    
            elif choice == "4":
                print("\n📚 API Setup Instructions")
                print("="*50)
                try:
                    subprocess.run([sys.executable, "config/api_keys.py"])
                except Exception as e:
                    print(f"Error showing API instructions: {e}")
                break
                
            else:
                print("❌ Invalid choice. Please enter 1, 2, 3, or 4.")
                
        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"❌ Error: {e}")
            break

if __name__ == "__main__":
    main()
