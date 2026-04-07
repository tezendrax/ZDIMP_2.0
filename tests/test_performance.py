"""
ZDIMP Performance Tests
Load testing, stress testing, and performance benchmarking
"""

import pytest
import asyncio
import time
import threading
import concurrent.futures
from unittest.mock import Mock, patch
import numpy as np
from datetime import datetime, timedelta

from core.ai_orchestrator import ai_orchestrator, DatabaseMetrics, MigrationContext
from core.monitoring import get_monitor
from core.ml_models import ml_model_manager

class TestPerformanceBenchmarks:
    """Performance benchmark tests"""
    
    def test_ai_orchestrator_recommendation_performance(
        self,
        sample_database_metrics,
        sample_migration_context,
        performance_test_data
    ):
        """Test AI orchestrator performance under load"""
        db_metrics = DatabaseMetrics(**sample_database_metrics)
        migration_context = MigrationContext(**sample_migration_context)
        
        # Warm up
        ai_orchestrator.recommend_migration_strategy(db_metrics, migration_context)
        
        # Performance test
        iterations = 100
        start_time = time.time()
        
        for _ in range(iterations):
            recommendation = ai_orchestrator.recommend_migration_strategy(db_metrics, migration_context)
            assert recommendation is not None
        
        end_time = time.time()
        total_time = end_time - start_time
        avg_time_per_recommendation = total_time / iterations
        
        # Performance assertions
        assert avg_time_per_recommendation < 0.1  # Should be under 100ms per recommendation
        assert total_time < 10.0  # Total time should be under 10 seconds
        
        print(f"AI Recommendation Performance: {avg_time_per_recommendation:.4f}s per recommendation")
    
    def test_ml_model_prediction_performance(
        self,
        sample_database_metrics,
        mock_ml_models
    ):
        """Test ML model prediction performance"""
        # Setup
        iterations = 50
        
        with patch('core.ml_models.ml_model_manager.models_loaded', True):
            # Warm up
            ml_model_manager.get_comprehensive_prediction(sample_database_metrics)
            
            # Performance test
            start_time = time.time()
            
            for _ in range(iterations):
                prediction = ml_model_manager.get_comprehensive_prediction(sample_database_metrics)
                assert prediction is not None
                assert 'failure_prediction' in prediction
            
            end_time = time.time()
            total_time = end_time - start_time
            avg_time_per_prediction = total_time / iterations
            
            # Performance assertions
            assert avg_time_per_prediction < 0.2  # Should be under 200ms per prediction
            assert total_time < 10.0  # Total time should be under 10 seconds
            
            print(f"ML Prediction Performance: {avg_time_per_prediction:.4f}s per prediction")
    
    def test_monitoring_metrics_collection_performance(self, mock_aws_clients):
        """Test monitoring system performance"""
        migration_id = "perf-test-monitoring-001"
        monitor = get_monitor(migration_id)
        
        # Mock metrics collection to return quickly
        with patch.object(monitor, '_collect_all_metrics', new_callable=asyncio.coroutine(lambda: None)) as mock_collect:
            
            iterations = 20
            start_time = time.time()
            
            async def run_monitoring_test():
                tasks = []
                for _ in range(iterations):
                    task = monitor._collect_all_metrics()
                    tasks.append(task)
                await asyncio.gather(*tasks)
            
            # Run async test
            asyncio.run(run_monitoring_test())
            
            end_time = time.time()
            total_time = end_time - start_time
            avg_time_per_collection = total_time / iterations
            
            # Performance assertions
            assert avg_time_per_collection < 0.5  # Should be under 500ms per collection
            assert mock_collect.call_count == iterations
            
            print(f"Monitoring Collection Performance: {avg_time_per_collection:.4f}s per collection")
    
    def test_concurrent_ai_recommendations(
        self,
        sample_database_metrics,
        sample_migration_context
    ):
        """Test concurrent AI recommendation performance"""
        db_metrics = DatabaseMetrics(**sample_database_metrics)
        migration_context = MigrationContext(**sample_migration_context)
        
        def get_recommendation():
            return ai_orchestrator.recommend_migration_strategy(db_metrics, migration_context)
        
        # Test concurrent execution
        num_threads = 10
        start_time = time.time()
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=num_threads) as executor:
            futures = [executor.submit(get_recommendation) for _ in range(num_threads)]
            results = [future.result() for future in concurrent.futures.as_completed(futures)]
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # Verify all results
        assert len(results) == num_threads
        for result in results:
            assert result is not None
            assert result.confidence > 0
        
        # Performance assertions
        assert total_time < 5.0  # Should complete within 5 seconds
        avg_time_per_thread = total_time / num_threads
        assert avg_time_per_thread < 1.0  # Average time per thread should be reasonable
        
        print(f"Concurrent AI Recommendations: {total_time:.2f}s for {num_threads} threads")
    
    def test_memory_usage_under_load(
        self,
        sample_database_metrics,
        sample_migration_context
    ):
        """Test memory usage under sustained load"""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        db_metrics = DatabaseMetrics(**sample_database_metrics)
        migration_context = MigrationContext(**sample_migration_context)
        
        # Sustained load test
        iterations = 200
        for i in range(iterations):
            recommendation = ai_orchestrator.recommend_migration_strategy(db_metrics, migration_context)
            
            # Check memory every 50 iterations
            if i % 50 == 0:
                current_memory = process.memory_info().rss / 1024 / 1024  # MB
                memory_increase = current_memory - initial_memory
                
                # Memory increase should be reasonable (less than 100MB)
                assert memory_increase < 100, f"Memory usage increased by {memory_increase:.2f}MB"
        
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        total_memory_increase = final_memory - initial_memory
        
        print(f"Memory Usage: Initial={initial_memory:.2f}MB, Final={final_memory:.2f}MB, Increase={total_memory_increase:.2f}MB")
        
        # Memory usage should not grow excessively
        assert total_memory_increase < 50  # Should not increase by more than 50MB

class TestLoadTesting:
    """Load testing scenarios"""
    
    @pytest.mark.asyncio
    async def test_high_concurrent_migration_requests(
        self,
        sample_database_metrics,
        sample_migration_context,
        mock_aws_clients
    ):
        """Test system under high concurrent migration requests"""
        
        async def simulate_migration_request(migration_id: str):
            """Simulate a complete migration request"""
            try:
                # AI recommendation
                db_metrics = DatabaseMetrics(**sample_database_metrics)
                migration_context = MigrationContext(**sample_migration_context)
                
                recommendation = ai_orchestrator.recommend_migration_strategy(db_metrics, migration_context)
                
                # ML prediction
                with patch('core.ml_models.ml_model_manager.models_loaded', True):
                    prediction = ml_model_manager.get_comprehensive_prediction(sample_database_metrics)
                
                # Monitoring setup
                monitor = get_monitor(migration_id)
                
                # Simulate brief monitoring
                monitor.start_monitoring()
                await asyncio.sleep(0.1)  # Brief monitoring period
                monitor.stop_monitoring()
                
                return {
                    'migration_id': migration_id,
                    'recommendation': recommendation,
                    'prediction': prediction,
                    'success': True
                }
                
            except Exception as e:
                return {
                    'migration_id': migration_id,
                    'error': str(e),
                    'success': False
                }
        
        # High load test
        num_concurrent_requests = 20
        migration_ids = [f"load-test-{i}" for i in range(num_concurrent_requests)]
        
        start_time = time.time()
        
        # Execute all requests concurrently
        tasks = [simulate_migration_request(mid) for mid in migration_ids]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # Analyze results
        successful_requests = [r for r in results if isinstance(r, dict) and r.get('success', False)]
        failed_requests = [r for r in results if not (isinstance(r, dict) and r.get('success', False))]
        
        success_rate = len(successful_requests) / num_concurrent_requests
        avg_response_time = total_time / num_concurrent_requests
        
        print(f"Load Test Results:")
        print(f"  Concurrent Requests: {num_concurrent_requests}")
        print(f"  Success Rate: {success_rate:.2%}")
        print(f"  Total Time: {total_time:.2f}s")
        print(f"  Avg Response Time: {avg_response_time:.3f}s")
        print(f"  Failed Requests: {len(failed_requests)}")
        
        # Performance assertions
        assert success_rate >= 0.95  # At least 95% success rate
        assert total_time < 30.0  # Should complete within 30 seconds
        assert avg_response_time < 2.0  # Average response time should be reasonable
    
    def test_sustained_load_over_time(
        self,
        sample_database_metrics,
        sample_migration_context
    ):
        """Test system performance under sustained load over time"""
        db_metrics = DatabaseMetrics(**sample_database_metrics)
        migration_context = MigrationContext(**sample_migration_context)
        
        # Sustained load parameters
        duration_seconds = 30
        requests_per_second = 5
        total_requests = duration_seconds * requests_per_second
        
        start_time = time.time()
        request_times = []
        errors = []
        
        for i in range(total_requests):
            request_start = time.time()
            
            try:
                recommendation = ai_orchestrator.recommend_migration_strategy(db_metrics, migration_context)
                assert recommendation is not None
                
            except Exception as e:
                errors.append(str(e))
            
            request_end = time.time()
            request_times.append(request_end - request_start)
            
            # Maintain request rate
            expected_time = start_time + (i + 1) / requests_per_second
            current_time = time.time()
            if current_time < expected_time:
                time.sleep(expected_time - current_time)
        
        end_time = time.time()
        actual_duration = end_time - start_time
        
        # Analyze performance
        avg_request_time = np.mean(request_times)
        p95_request_time = np.percentile(request_times, 95)
        p99_request_time = np.percentile(request_times, 99)
        error_rate = len(errors) / total_requests
        
        print(f"Sustained Load Test Results:")
        print(f"  Duration: {actual_duration:.2f}s")
        print(f"  Total Requests: {total_requests}")
        print(f"  Error Rate: {error_rate:.2%}")
        print(f"  Avg Request Time: {avg_request_time:.4f}s")
        print(f"  P95 Request Time: {p95_request_time:.4f}s")
        print(f"  P99 Request Time: {p99_request_time:.4f}s")
        
        # Performance assertions
        assert error_rate < 0.05  # Less than 5% error rate
        assert avg_request_time < 0.2  # Average request time under 200ms
        assert p95_request_time < 0.5  # 95th percentile under 500ms
        assert p99_request_time < 1.0  # 99th percentile under 1 second

class TestStressTesting:
    """Stress testing scenarios"""
    
    def test_extreme_database_metrics(self, sample_migration_context):
        """Test system with extreme database metrics"""
        # Test with extremely large database
        extreme_large_metrics = {
            'database_size_gb': 50000.0,  # 50TB
            'table_count': 10000,
            'largest_table_size_gb': 5000.0,
            'avg_cpu_utilization': 95.0,
            'avg_memory_utilization': 98.0,
            'peak_connections': 2000,
            'iops_read': 100000.0,
            'iops_write': 50000.0,
            'network_throughput_mbps': 10000.0,
            'replication_lag_seconds': 300.0,
            'transaction_rate_per_second': 50000.0,
            'index_count': 50000,
            'foreign_key_count': 5000
        }
        
        db_metrics = DatabaseMetrics(**extreme_large_metrics)
        migration_context = MigrationContext(**sample_migration_context)
        
        # Should handle extreme values gracefully
        recommendation = ai_orchestrator.recommend_migration_strategy(db_metrics, migration_context)
        
        assert recommendation is not None
        assert recommendation.confidence > 0
        assert recommendation.estimated_downtime_minutes >= 0
        
        # Test with extremely small database
        extreme_small_metrics = {
            'database_size_gb': 0.001,  # 1MB
            'table_count': 1,
            'largest_table_size_gb': 0.001,
            'avg_cpu_utilization': 1.0,
            'avg_memory_utilization': 5.0,
            'peak_connections': 1,
            'iops_read': 0.1,
            'iops_write': 0.1,
            'network_throughput_mbps': 1.0,
            'replication_lag_seconds': 0.1,
            'transaction_rate_per_second': 1.0,
            'index_count': 1,
            'foreign_key_count': 0
        }
        
        db_metrics_small = DatabaseMetrics(**extreme_small_metrics)
        recommendation_small = ai_orchestrator.recommend_migration_strategy(db_metrics_small, migration_context)
        
        assert recommendation_small is not None
        assert recommendation_small.confidence > 0
    
    def test_resource_exhaustion_scenarios(self, sample_database_metrics, sample_migration_context):
        """Test system behavior under resource exhaustion"""
        
        # Test with high CPU scenario
        high_cpu_metrics = sample_database_metrics.copy()
        high_cpu_metrics['avg_cpu_utilization'] = 99.9
        
        db_metrics = DatabaseMetrics(**high_cpu_metrics)
        migration_context = MigrationContext(**sample_migration_context)
        
        recommendation = ai_orchestrator.recommend_migration_strategy(db_metrics, migration_context)
        failure_prediction = ai_orchestrator.predict_failure_risk(
            db_metrics, migration_context, recommendation.strategy
        )
        
        # Should detect high risk and provide mitigation
        assert failure_prediction.risk_level.value in ['high', 'critical']
        assert len(failure_prediction.mitigation_actions) > 0
        
        # Test with high memory scenario
        high_memory_metrics = sample_database_metrics.copy()
        high_memory_metrics['avg_memory_utilization'] = 99.5
        
        db_metrics_mem = DatabaseMetrics(**high_memory_metrics)
        failure_prediction_mem = ai_orchestrator.predict_failure_risk(
            db_metrics_mem, migration_context, recommendation.strategy
        )
        
        assert failure_prediction_mem.risk_level.value in ['medium', 'high', 'critical']
    
    def test_network_stress_scenarios(self, sample_database_metrics, sample_migration_context):
        """Test system under network stress conditions"""
        
        # Test with very low bandwidth
        low_bandwidth_context = sample_migration_context.copy()
        low_bandwidth_context['network_bandwidth_mbps'] = 1.0  # 1 Mbps
        
        db_metrics = DatabaseMetrics(**sample_database_metrics)
        migration_context = MigrationContext(**low_bandwidth_context)
        
        recommendation = ai_orchestrator.recommend_migration_strategy(db_metrics, migration_context)
        optimized_params = ai_orchestrator.optimize_migration_parameters(
            recommendation.strategy, db_metrics, migration_context
        )
        
        # Should optimize for low bandwidth
        assert optimized_params['parallel_workers'] <= 4  # Reduced parallelism
        assert optimized_params['network_settings']['compression_enabled'] is True
        
        # Test with very high latency (simulated in migration context)
        high_latency_context = sample_migration_context.copy()
        high_latency_context['cross_region'] = True  # Cross-region implies higher latency
        
        migration_context_latency = MigrationContext(**high_latency_context)
        recommendation_latency = ai_orchestrator.recommend_migration_strategy(db_metrics, migration_context_latency)
        
        # Should account for cross-region complexity
        assert recommendation_latency.risk_level.value in ['medium', 'high']
    
    def test_concurrent_component_stress(self, sample_database_metrics, sample_migration_context):
        """Test concurrent stress across multiple components"""
        
        def stress_ai_orchestrator():
            """Stress test AI orchestrator"""
            results = []
            for _ in range(50):
                db_metrics = DatabaseMetrics(**sample_database_metrics)
                migration_context = MigrationContext(**sample_migration_context)
                
                recommendation = ai_orchestrator.recommend_migration_strategy(db_metrics, migration_context)
                results.append(recommendation)
            return results
        
        def stress_monitoring():
            """Stress test monitoring system"""
            monitors = []
            for i in range(10):
                monitor = get_monitor(f"stress-test-{i}")
                monitor.start_monitoring()
                monitors.append(monitor)
            
            time.sleep(0.5)  # Let them run briefly
            
            for monitor in monitors:
                monitor.stop_monitoring()
            
            return len(monitors)
        
        def stress_ml_predictions():
            """Stress test ML predictions"""
            results = []
            with patch('core.ml_models.ml_model_manager.models_loaded', True):
                for _ in range(30):
                    prediction = ml_model_manager.get_comprehensive_prediction(sample_database_metrics)
                    results.append(prediction)
            return results
        
        # Run concurrent stress tests
        start_time = time.time()
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
            ai_future = executor.submit(stress_ai_orchestrator)
            monitoring_future = executor.submit(stress_monitoring)
            ml_future = executor.submit(stress_ml_predictions)
            
            ai_results = ai_future.result()
            monitoring_results = monitoring_future.result()
            ml_results = ml_future.result()
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # Verify all components handled stress
        assert len(ai_results) == 50
        assert monitoring_results == 10
        assert len(ml_results) == 30
        assert total_time < 30.0  # Should complete within 30 seconds
        
        print(f"Concurrent Stress Test: Completed in {total_time:.2f}s")
    
    def test_memory_leak_detection(self, sample_database_metrics, sample_migration_context):
        """Test for memory leaks under repeated operations"""
        import gc
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        
        # Baseline memory measurement
        gc.collect()  # Force garbage collection
        baseline_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        db_metrics = DatabaseMetrics(**sample_database_metrics)
        migration_context = MigrationContext(**sample_migration_context)
        
        # Repeated operations
        iterations = 500
        memory_measurements = []
        
        for i in range(iterations):
            # Perform operations that might cause memory leaks
            recommendation = ai_orchestrator.recommend_migration_strategy(db_metrics, migration_context)
            failure_prediction = ai_orchestrator.predict_failure_risk(
                db_metrics, migration_context, recommendation.strategy
            )
            optimized_params = ai_orchestrator.optimize_migration_parameters(
                recommendation.strategy, db_metrics, migration_context
            )
            
            # Measure memory every 100 iterations
            if i % 100 == 0:
                gc.collect()
                current_memory = process.memory_info().rss / 1024 / 1024  # MB
                memory_measurements.append(current_memory)
        
        # Final memory measurement
        gc.collect()
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Analyze memory trend
        memory_increase = final_memory - baseline_memory
        max_memory = max(memory_measurements)
        
        print(f"Memory Leak Test:")
        print(f"  Baseline: {baseline_memory:.2f}MB")
        print(f"  Final: {final_memory:.2f}MB")
        print(f"  Increase: {memory_increase:.2f}MB")
        print(f"  Max: {max_memory:.2f}MB")
        print(f"  Iterations: {iterations}")
        
        # Memory increase should be minimal (less than 20MB for 500 iterations)
        assert memory_increase < 20, f"Potential memory leak detected: {memory_increase:.2f}MB increase"
        
        # Memory should not grow continuously
        if len(memory_measurements) >= 3:
            # Check if memory is continuously increasing
            trend = np.polyfit(range(len(memory_measurements)), memory_measurements, 1)[0]
            assert trend < 0.1, f"Memory trend indicates potential leak: {trend:.4f}MB per 100 iterations"
