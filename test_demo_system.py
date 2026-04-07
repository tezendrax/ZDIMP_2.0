#!/usr/bin/env python3
"""
ZDIMP Demo System Test
Test the complete demo system with real data
"""

import asyncio
import requests
import time
import json
import sys
from datetime import datetime

class DemoSystemTester:
    """Test the ZDIMP demo system"""
    
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
        self.session = requests.Session()
        
    def test_health_check(self):
        """Test health check endpoint"""
        print("🔍 Testing health check...")
        try:
            response = self.session.get(f"{self.base_url}/health")
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Health check passed: {data['status']}")
                return True
            else:
                print(f"❌ Health check failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Health check error: {e}")
            return False
    
    def test_initialize_demo(self):
        """Test demo initialization"""
        print("🔍 Testing demo initialization...")
        try:
            response = self.session.post(f"{self.base_url}/api/v1/demo/initialize")
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Demo initialized: {data['message']}")
                return True
            else:
                print(f"❌ Demo initialization failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Demo initialization error: {e}")
            return False
    
    def test_database_stats(self):
        """Test database statistics"""
        print("🔍 Testing database statistics...")
        try:
            response = self.session.get(f"{self.base_url}/api/v1/demo/database/stats")
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Database stats retrieved:")
                print(f"   Source: {data['source_database']['total']} records")
                print(f"   Target: {data['target_database']['total']} records")
                return True
            else:
                print(f"❌ Database stats failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Database stats error: {e}")
            return False
    
    def test_real_time_data(self):
        """Test real-time data sources"""
        print("🔍 Testing real-time data sources...")
        try:
            response = self.session.get(f"{self.base_url}/api/v1/demo/real-time-data")
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Real-time data retrieved:")
                if 'weather' in data:
                    print(f"   Weather: {data['weather']['city']} - {data['weather']['temperature']}°C")
                if 'crypto' in data:
                    print(f"   Bitcoin: ${data['crypto']['bitcoin']['usd']:.2f}")
                if 'news' in data:
                    print(f"   News: {len(data['news'])} articles")
                return True
            else:
                print(f"❌ Real-time data failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Real-time data error: {e}")
            return False
    
    def test_system_metrics(self):
        """Test system metrics"""
        print("🔍 Testing system metrics...")
        try:
            response = self.session.get(f"{self.base_url}/api/v1/demo/metrics")
            if response.status_code == 200:
                data = response.json()
                print(f"✅ System metrics retrieved:")
                print(f"   CPU: {data['system']['cpu_percent']:.1f}%")
                print(f"   Memory: {data['system']['memory_percent']:.1f}%")
                print(f"   Disk: {data['system']['disk_percent']:.1f}%")
                return True
            else:
                print(f"❌ System metrics failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ System metrics error: {e}")
            return False
    
    def test_migration_lifecycle(self):
        """Test complete migration lifecycle"""
        print("🔍 Testing migration lifecycle...")
        
        # Start migration
        print("   Starting migration...")
        try:
            response = self.session.post(f"{self.base_url}/api/v1/demo/migrations/start", 
                                       json={
                                           "source_config": {"type": "sqlite", "host": "localhost"},
                                           "target_config": {"type": "sqlite", "host": "localhost"},
                                           "strategy": "demo"
                                       })
            
            if response.status_code == 200:
                data = response.json()
                migration_id = data['migration_id']
                print(f"   ✅ Migration started: {migration_id}")
                
                # Monitor migration for 30 seconds
                print("   Monitoring migration progress...")
                for i in range(15):  # 15 iterations * 2 seconds = 30 seconds
                    time.sleep(2)
                    
                    # Get migration status
                    status_response = self.session.get(f"{self.base_url}/api/v1/demo/migrations/{migration_id}/status")
                    if status_response.status_code == 200:
                        status_data = status_response.json()
                        progress = status_data['progress']
                        records_migrated = status_data['records_migrated']
                        total_records = status_data['total_records']
                        
                        print(f"   Progress: {progress:.1f}% ({records_migrated}/{total_records} records)")
                        
                        if status_data['status'] in ['completed', 'failed']:
                            print(f"   Migration {status_data['status']}")
                            break
                    else:
                        print(f"   ❌ Status check failed: {status_response.status_code}")
                        break
                
                # Stop migration if still running
                print("   Stopping migration...")
                stop_response = self.session.post(f"{self.base_url}/api/v1/demo/migrations/{migration_id}/stop")
                if stop_response.status_code == 200:
                    print("   ✅ Migration stopped")
                else:
                    print(f"   ❌ Stop migration failed: {stop_response.status_code}")
                
                return True
            else:
                print(f"   ❌ Start migration failed: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"   ❌ Migration lifecycle error: {e}")
            return False
    
    def test_sample_data(self):
        """Test sample data retrieval"""
        print("🔍 Testing sample data...")
        try:
            response = self.session.get(f"{self.base_url}/api/v1/demo/sample-data")
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Sample data retrieved:")
                print(f"   Source users: {len(data['source_database']['users'])}")
                print(f"   Target users: {len(data['target_database']['users'])}")
                print(f"   Source orders: {len(data['source_database']['orders'])}")
                print(f"   Target orders: {len(data['target_database']['orders'])}")
                return True
            else:
                print(f"❌ Sample data failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Sample data error: {e}")
            return False
    
    def test_performance_metrics(self):
        """Test performance metrics"""
        print("🔍 Testing performance metrics...")
        try:
            response = self.session.get(f"{self.base_url}/api/v1/demo/performance")
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Performance metrics retrieved:")
                metrics = data['migration_metrics']
                print(f"   Throughput: {metrics['throughput_records_per_second']:.1f} records/sec")
                print(f"   Latency: {metrics['latency_ms']:.1f} ms")
                print(f"   Error Rate: {metrics['error_rate_percent']:.1f}%")
                print(f"   System Health: {data['system_health']}")
                return True
            else:
                print(f"❌ Performance metrics failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Performance metrics error: {e}")
            return False
    
    def run_all_tests(self):
        """Run all tests"""
        print("🚀 Starting ZDIMP Demo System Tests")
        print("=" * 50)
        
        tests = [
            ("Health Check", self.test_health_check),
            ("Demo Initialization", self.test_initialize_demo),
            ("Database Statistics", self.test_database_stats),
            ("Real-time Data", self.test_real_time_data),
            ("System Metrics", self.test_system_metrics),
            ("Sample Data", self.test_sample_data),
            ("Performance Metrics", self.test_performance_metrics),
            ("Migration Lifecycle", self.test_migration_lifecycle),
        ]
        
        passed = 0
        total = len(tests)
        
        for test_name, test_func in tests:
            print(f"\n📋 {test_name}")
            print("-" * 30)
            if test_func():
                passed += 1
            print()
        
        print("=" * 50)
        print(f"📊 Test Results: {passed}/{total} tests passed")
        
        if passed == total:
            print("🎉 All tests passed! Demo system is working correctly.")
            return True
        else:
            print("❌ Some tests failed. Check the output above for details.")
            return False

def main():
    """Main function"""
    print("🎯 ZDIMP Demo System Tester")
    print("Testing cost-effective real-time migration demonstration")
    print()
    
    # Check if demo is running
    tester = DemoSystemTester()
    
    print("🔍 Checking if demo is running...")
    if not tester.test_health_check():
        print("❌ Demo is not running. Please start it first:")
        print("   python run_demo.py")
        sys.exit(1)
    
    print("✅ Demo is running. Starting tests...")
    print()
    
    # Run all tests
    success = tester.run_all_tests()
    
    if success:
        print("\n🎊 Demo system is ready for judges!")
        print("🌐 Access at: http://localhost:8000")
        print("📊 API docs: http://localhost:8000/docs")
        sys.exit(0)
    else:
        print("\n⚠️  Demo system has issues. Please check the logs.")
        sys.exit(1)

if __name__ == "__main__":
    main()
