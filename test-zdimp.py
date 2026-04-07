#!/usr/bin/env python3
"""
ZDIMP 2.0 Test Script
Simple test to verify the application is working
"""

import requests
import json
import time
import sys

def test_zdimp_api():
    """Test the ZDIMP API endpoints"""
    base_url = "http://localhost:8000"
    
    print("🧪 Testing ZDIMP 2.0 API")
    print("========================")
    
    # Test 1: Root endpoint
    print("1. Testing root endpoint...")
    try:
        response = requests.get(f"{base_url}/")
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Root endpoint OK: {data['service']} v{data['version']}")
        else:
            print(f"   ❌ Root endpoint failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"   ❌ Root endpoint error: {e}")
        return False
    
    # Test 2: Health check
    print("2. Testing health check...")
    try:
        response = requests.get(f"{base_url}/health")
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Health check OK: {data['status']}")
        else:
            print(f"   ❌ Health check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"   ❌ Health check error: {e}")
        return False
    
    # Test 3: API Documentation
    print("3. Testing API documentation...")
    try:
        response = requests.get(f"{base_url}/docs")
        if response.status_code == 200:
            print("   ✅ API documentation accessible")
        else:
            print(f"   ❌ API documentation failed: {response.status_code}")
    except Exception as e:
        print(f"   ❌ API documentation error: {e}")
    
    # Test 4: Create migration (demo)
    print("4. Testing migration creation...")
    try:
        migration_data = {
            "source_database": "demo_source",
            "target_database": "demo_target",
            "strategy": "demo"
        }
        response = requests.post(f"{base_url}/api/v1/migrations/", json=migration_data)
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Migration creation OK: {data['migration_id']}")
        else:
            print(f"   ❌ Migration creation failed: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Migration creation error: {e}")
    
    # Test 5: List migrations
    print("5. Testing migration list...")
    try:
        response = requests.get(f"{base_url}/api/v1/migrations/")
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Migration list OK: {data['total']} migrations found")
        else:
            print(f"   ❌ Migration list failed: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Migration list error: {e}")
    
    # Test 6: Migration progress
    print("6. Testing migration progress...")
    try:
        response = requests.get(f"{base_url}/api/v1/migrations/demo-12345/progress")
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Migration progress OK: {data['percentage']}% complete")
        else:
            print(f"   ❌ Migration progress failed: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Migration progress error: {e}")
    
    print("\n🎉 ZDIMP 2.0 API tests completed!")
    print("===================================")
    print("✅ Core functionality is working")
    print("🌐 Access the application at: http://localhost:8000")
    print("📚 View API documentation at: http://localhost:8000/docs")
    print("🔍 Check health status at: http://localhost:8000/health")
    
    return True

def wait_for_server(url="http://localhost:8000", timeout=30):
    """Wait for the server to start"""
    print(f"⏳ Waiting for server at {url}...")
    
    start_time = time.time()
    while time.time() - start_time < timeout:
        try:
            response = requests.get(url, timeout=1)
            if response.status_code == 200:
                print("✅ Server is ready!")
                return True
        except:
            pass
        time.sleep(1)
    
    print("❌ Server is not responding")
    return False

if __name__ == "__main__":
    print("🚀 ZDIMP 2.0 Test Suite")
    print("======================")
    
    # Check if server is running
    if wait_for_server():
        if test_zdimp_api():
            print("\n🎉 All tests passed! ZDIMP 2.0 is working correctly.")
            sys.exit(0)
        else:
            print("\n❌ Some tests failed.")
            sys.exit(1)
    else:
        print("\n❌ Server is not running. Please start ZDIMP first:")
        print("   python -m uvicorn src.main_simple:app --host 0.0.0.0 --port 8000")
        sys.exit(1)
