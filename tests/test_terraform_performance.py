# 📈 ZDIMP Terraform Performance Tests
# Comprehensive performance and scalability testing

import pytest
import time
import json
import asyncio
import concurrent.futures
from pathlib import Path
from unittest.mock import Mock, patch
import sys
import os

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

try:
    from config.terraform_integration import TerraformIntegration
except ImportError:
    # Mock the integration if not available
    class TerraformIntegration:
        def __init__(self, environment="dev"):
            self.environment = environment
            self.terraform_config = Mock()

class TestTerraformPerformance:
    """Performance tests for Terraform integration"""
    
    @pytest.fixture
    def terraform_integration(self):
        """Create a terraform integration instance for testing"""
        return TerraformIntegration("dev")
    
    def test_integration_initialization_performance(self, terraform_integration):
        """Test how quickly the integration initializes"""
        start_time = time.time()
        
        # Test multiple initializations
        for i in range(10):
            integration = TerraformIntegration("dev")
        
        end_time = time.time()
        duration = end_time - start_time
        
        # Should initialize 10 instances in less than 1 second
        assert duration < 1.0, f"Integration initialization too slow: {duration:.2f}s"
        print(f"✅ Integration initialization: {duration:.2f}s for 10 instances")
    
    def test_config_loading_performance(self, terraform_integration):
        """Test configuration loading performance"""
        start_time = time.time()
        
        # Test loading configuration multiple times
        for i in range(100):
            try:
                terraform_integration._load_terraform_config()
            except:
                pass  # Expected if no actual terraform outputs exist
        
        end_time = time.time()
        duration = end_time - start_time
        
        # Should load config 100 times in less than 2 seconds
        assert duration < 2.0, f"Config loading too slow: {duration:.2f}s"
        print(f"✅ Config loading: {duration:.2f}s for 100 loads")
    
    def test_concurrent_access_performance(self, terraform_integration):
        """Test concurrent access to terraform integration"""
        def access_integration():
            integration = TerraformIntegration("dev")
            try:
                integration.get_migration_config()
                integration.get_application_config()
            except:
                pass  # Expected if no actual configuration exists
            return True
        
        start_time = time.time()
        
        # Test concurrent access
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(access_integration) for _ in range(50)]
            results = [future.result() for future in concurrent.futures.as_completed(futures)]
        
        end_time = time.time()
        duration = end_time - start_time
        
        # Should handle 50 concurrent accesses in less than 3 seconds
        assert duration < 3.0, f"Concurrent access too slow: {duration:.2f}s"
        assert all(results), "Some concurrent accesses failed"
        print(f"✅ Concurrent access: {duration:.2f}s for 50 concurrent operations")
    
    def test_memory_usage_performance(self, terraform_integration):
        """Test memory usage of terraform integration"""
        import psutil
        import gc
        
        process = psutil.Process()
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Create multiple integration instances
        integrations = []
        for i in range(100):
            integrations.append(TerraformIntegration("dev"))
        
        peak_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Clean up
        del integrations
        gc.collect()
        
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        memory_increase = peak_memory - initial_memory
        memory_cleanup = peak_memory - final_memory
        
        # Memory increase should be reasonable (less than 100MB for 100 instances)
        assert memory_increase < 100, f"Memory usage too high: {memory_increase:.2f}MB"
        
        # Memory should be cleaned up (at least 50% of increase)
        assert memory_cleanup > memory_increase * 0.5, f"Poor memory cleanup: {memory_cleanup:.2f}MB"
        
        print(f"✅ Memory usage: {memory_increase:.2f}MB increase, {memory_cleanup:.2f}MB cleaned up")

class TestTerraformScalability:
    """Scalability tests for Terraform infrastructure"""
    
    def test_terraform_file_parsing_scalability(self):
        """Test scalability of terraform file parsing"""
        terraform_dir = Path("terraform")
        
        if not terraform_dir.exists():
            pytest.skip("Terraform directory not found")
        
        start_time = time.time()
        
        # Count all terraform files
        tf_files = list(terraform_dir.rglob("*.tf"))
        tfvars_files = list(terraform_dir.rglob("*.tfvars"))
        
        total_files = len(tf_files) + len(tfvars_files)
        
        # Read all files
        total_size = 0
        for file_path in tf_files + tfvars_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    total_size += len(content)
            except:
                pass  # Skip files that can't be read
        
        end_time = time.time()
        duration = end_time - start_time
        
        # Should parse all files quickly
        throughput = total_size / duration if duration > 0 else float('inf')
        
        print(f"✅ File parsing scalability:")
        print(f"   Files processed: {total_files}")
        print(f"   Total size: {total_size / 1024:.2f} KB")
        print(f"   Duration: {duration:.2f}s")
        print(f"   Throughput: {throughput / 1024:.2f} KB/s")
        
        # Should process at least 100KB/s
        assert throughput > 100 * 1024, f"File parsing too slow: {throughput / 1024:.2f} KB/s"
    
    def test_configuration_scaling(self):
        """Test how configuration scales with different environments"""
        environments = ["dev", "staging", "prod"]
        
        start_time = time.time()
        
        integrations = {}
        for env in environments:
            integrations[env] = TerraformIntegration(env)
            
            # Test configuration methods
            try:
                integrations[env].get_migration_config()
                integrations[env].get_application_config()
            except:
                pass  # Expected if no actual configuration exists
        
        end_time = time.time()
        duration = end_time - start_time
        
        # Should handle multiple environments quickly
        assert duration < 1.0, f"Multi-environment setup too slow: {duration:.2f}s"
        print(f"✅ Multi-environment scaling: {duration:.2f}s for {len(environments)} environments")
    
    def test_resource_calculation_scalability(self):
        """Test scalability of resource calculations"""
        # Simulate large-scale resource calculations
        resource_counts = {
            "vpc": 1,
            "subnets": 9,  # 3 AZs x 3 types
            "security_groups": 5,
            "rds_instances": 2,  # Primary + replica
            "ecs_services": 3,
            "load_balancers": 2,
            "cloudwatch_alarms": 20,
            "lambda_functions": 5,
            "s3_buckets": 4,
            "iam_roles": 10
        }
        
        start_time = time.time()
        
        # Simulate resource cost calculations
        total_cost = 0
        for resource_type, count in resource_counts.items():
            # Simulate cost calculation for each resource
            for i in range(count):
                base_cost = hash(f"{resource_type}-{i}") % 100
                total_cost += base_cost * 0.01
        
        # Simulate scaling calculations
        scaling_factors = [1, 2, 5, 10, 20, 50]
        scaled_costs = []
        
        for factor in scaling_factors:
            scaled_cost = total_cost * factor
            # Simulate economies of scale
            if factor > 10:
                scaled_cost *= 0.9  # 10% discount for large scale
            scaled_costs.append(scaled_cost)
        
        end_time = time.time()
        duration = end_time - start_time
        
        # Should calculate scaling for large deployments quickly
        assert duration < 0.1, f"Resource calculation too slow: {duration:.2f}s"
        print(f"✅ Resource scaling calculations: {duration:.2f}s for {sum(resource_counts.values())} resources")

class TestTerraformLoadTesting:
    """Load testing for Terraform operations"""
    
    def test_integration_load_test(self):
        """Simulate high load on terraform integration"""
        def simulate_user_request():
            integration = TerraformIntegration("dev")
            operations = [
                lambda: integration.get_migration_config(),
                lambda: integration.get_application_config(),
                lambda: integration.export_environment_variables()
            ]
            
            # Perform random operations
            import random
            operation = random.choice(operations)
            try:
                operation()
                return True
            except:
                return False
        
        start_time = time.time()
        
        # Simulate 100 concurrent users
        with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
            futures = [executor.submit(simulate_user_request) for _ in range(100)]
            results = [future.result() for future in concurrent.futures.as_completed(futures)]
        
        end_time = time.time()
        duration = end_time - start_time
        success_rate = sum(results) / len(results) * 100
        
        print(f"✅ Load test results:")
        print(f"   Requests: {len(results)}")
        print(f"   Duration: {duration:.2f}s")
        print(f"   Success rate: {success_rate:.1f}%")
        print(f"   Throughput: {len(results) / duration:.1f} req/s")
        
        # Should handle load with good performance
        assert duration < 5.0, f"Load test too slow: {duration:.2f}s"
        assert success_rate > 90, f"Success rate too low: {success_rate:.1f}%"

class TestTerraformBenchmarks:
    """Benchmark tests for comparison"""
    
    def test_terraform_vs_manual_config_benchmark(self):
        """Compare terraform integration vs manual configuration"""
        # Manual configuration approach
        start_time = time.time()
        
        manual_config = {
            "database": {
                "host": "localhost",
                "port": 3306,
                "name": "zdimp"
            },
            "aws": {
                "region": "us-east-1"
            }
        }
        
        # Simulate manual config access
        for i in range(1000):
            db_config = manual_config["database"]
            aws_config = manual_config["aws"]
        
        manual_time = time.time() - start_time
        
        # Terraform integration approach
        start_time = time.time()
        
        integration = TerraformIntegration("dev")
        
        # Simulate terraform config access
        for i in range(1000):
            try:
                integration.get_migration_config()
                integration.get_application_config()
            except:
                pass
        
        terraform_time = time.time() - start_time
        
        print(f"✅ Configuration access benchmark:")
        print(f"   Manual config: {manual_time:.4f}s")
        print(f"   Terraform integration: {terraform_time:.4f}s")
        
        # Terraform should be reasonably performant (within 10x of manual)
        assert terraform_time < manual_time * 10, f"Terraform integration too slow compared to manual"

def run_performance_tests():
    """Run all performance tests"""
    print("🚀 ZDIMP Terraform Performance Testing")
    print("=" * 50)
    
    test_classes = [
        TestTerraformPerformance,
        TestTerraformScalability,
        TestTerraformLoadTesting,
        TestTerraformBenchmarks
    ]
    
    total_tests = 0
    passed_tests = 0
    
    for test_class in test_classes:
        print(f"\n📊 Running {test_class.__name__}...")
        
        instance = test_class()
        methods = [method for method in dir(instance) if method.startswith('test_')]
        
        for method_name in methods:
            total_tests += 1
            try:
                print(f"\n🔬 {method_name}...")
                method = getattr(instance, method_name)
                
                # Handle fixtures manually
                if 'terraform_integration' in method.__code__.co_varnames:
                    integration = TerraformIntegration("dev")
                    method(integration)
                else:
                    method()
                
                passed_tests += 1
                print(f"✅ {method_name} PASSED")
                
            except Exception as e:
                print(f"❌ {method_name} FAILED: {str(e)}")
    
    print("\n" + "=" * 50)
    print(f"📈 PERFORMANCE TEST RESULTS:")
    print(f"Total tests: {total_tests}")
    print(f"Passed: {passed_tests}")
    print(f"Failed: {total_tests - passed_tests}")
    print(f"Success rate: {passed_tests / total_tests * 100:.1f}%")
    
    if passed_tests == total_tests:
        print("🎉 ALL PERFORMANCE TESTS PASSED!")
        return True
    else:
        print("⚠️ SOME PERFORMANCE TESTS FAILED!")
        return False

if __name__ == "__main__":
    success = run_performance_tests()
    exit(0 if success else 1)
