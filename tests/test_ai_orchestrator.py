"""
ZDIMP AI Orchestrator Tests
Comprehensive tests for AI-powered migration orchestration
"""

import pytest
import numpy as np
import pandas as pd
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta

from core.ai_orchestrator import (
    ai_orchestrator, DatabaseMetrics, MigrationContext, MigrationStrategy,
    StrategyRecommendation, FailurePrediction, FailureRisk
)

class TestAIOrchestrator:
    """Test cases for AI Orchestrator"""
    
    def test_collect_database_metrics_success(self, mock_aws_clients):
        """Test successful database metrics collection"""
        # Setup
        db_identifier = "test-db-instance"
        
        # Execute
        metrics = ai_orchestrator.collect_database_metrics(db_identifier)
        
        # Verify
        assert isinstance(metrics, DatabaseMetrics)
        assert metrics.database_size_gb > 0
        assert metrics.table_count > 0
        assert metrics.avg_cpu_utilization >= 0
        assert metrics.peak_connections > 0
        
        # Verify AWS calls were made
        mock_aws_clients['rds'].describe_db_instances.assert_called_once_with(
            DBInstanceIdentifier=db_identifier
        )
        mock_aws_clients['cloudwatch'].get_metric_statistics.assert_called()
    
    def test_collect_database_metrics_failure_fallback(self, mock_aws_clients):
        """Test database metrics collection with AWS failure fallback"""
        # Setup - Make AWS calls fail
        mock_aws_clients['rds'].describe_db_instances.side_effect = Exception("AWS Error")
        
        # Execute
        metrics = ai_orchestrator.collect_database_metrics("test-db")
        
        # Verify fallback values are returned
        assert isinstance(metrics, DatabaseMetrics)
        assert metrics.database_size_gb == 100.0  # Default fallback
        assert metrics.table_count == 20
        assert metrics.avg_cpu_utilization == 50.0
    
    def test_recommend_migration_strategy_high_performance_db(self, sample_database_metrics, sample_migration_context):
        """Test strategy recommendation for high-performance database"""
        # Setup - High performance database
        db_metrics = DatabaseMetrics(**{
            **sample_database_metrics,
            'database_size_gb': 2000.0,  # Large database
            'avg_cpu_utilization': 45.0,  # Low CPU
            'peak_connections': 200,  # Moderate connections
            'transaction_rate_per_second': 2000.0  # High transaction rate
        })
        
        migration_context = MigrationContext(**{
            **sample_migration_context,
            'downtime_tolerance_minutes': 5.0,  # Low downtime tolerance
            'business_criticality': 'critical'
        })
        
        # Execute
        recommendation = ai_orchestrator.recommend_migration_strategy(db_metrics, migration_context)
        
        # Verify
        assert isinstance(recommendation, StrategyRecommendation)
        assert recommendation.strategy in [MigrationStrategy.DMS_HYBRID, MigrationStrategy.BINARY_LOG_REPLICATION]
        assert recommendation.confidence > 0.5
        assert recommendation.estimated_downtime_minutes <= migration_context.downtime_tolerance_minutes
        assert recommendation.risk_level in [FailureRisk.LOW, FailureRisk.MEDIUM]
        assert len(recommendation.reasoning) > 0
        assert len(recommendation.alternative_strategies) >= 1
    
    def test_recommend_migration_strategy_small_db(self, sample_database_metrics, sample_migration_context):
        """Test strategy recommendation for small database"""
        # Setup - Small database
        db_metrics = DatabaseMetrics(**{
            **sample_database_metrics,
            'database_size_gb': 10.0,  # Small database
            'avg_cpu_utilization': 30.0,  # Low CPU
            'peak_connections': 50,  # Low connections
            'table_count': 5
        })
        
        migration_context = MigrationContext(**{
            **sample_migration_context,
            'downtime_tolerance_minutes': 30.0,  # Higher tolerance
            'business_criticality': 'low'
        })
        
        # Execute
        recommendation = ai_orchestrator.recommend_migration_strategy(db_metrics, migration_context)
        
        # Verify
        assert isinstance(recommendation, StrategyRecommendation)
        assert recommendation.confidence > 0.5
        assert recommendation.estimated_downtime_minutes <= migration_context.downtime_tolerance_minutes
        # Small databases might use simpler strategies
        assert recommendation.strategy in list(MigrationStrategy)
    
    def test_predict_failure_risk_low_risk_scenario(self, sample_database_metrics, sample_migration_context):
        """Test failure prediction for low-risk scenario"""
        # Setup - Low risk conditions
        db_metrics = DatabaseMetrics(**{
            **sample_database_metrics,
            'avg_cpu_utilization': 40.0,  # Low CPU
            'avg_memory_utilization': 50.0,  # Low memory
            'replication_lag_seconds': 1.0,  # Low lag
            'database_size_gb': 100.0  # Moderate size
        })
        
        migration_context = MigrationContext(**{
            **sample_migration_context,
            'cross_account': False,  # Same account
            'business_criticality': 'medium',
            'network_bandwidth_mbps': 1000.0  # High bandwidth
        })
        
        # Execute
        prediction = ai_orchestrator.predict_failure_risk(
            db_metrics, migration_context, MigrationStrategy.DMS_HYBRID
        )
        
        # Verify
        assert isinstance(prediction, FailurePrediction)
        assert prediction.risk_level in [FailureRisk.LOW, FailureRisk.MEDIUM]
        assert prediction.probability < 0.5
        assert prediction.confidence > 0.5
        assert len(prediction.mitigation_actions) >= 0
    
    def test_predict_failure_risk_high_risk_scenario(self, sample_database_metrics, sample_migration_context):
        """Test failure prediction for high-risk scenario"""
        # Setup - High risk conditions
        db_metrics = DatabaseMetrics(**{
            **sample_database_metrics,
            'avg_cpu_utilization': 85.0,  # High CPU
            'avg_memory_utilization': 90.0,  # High memory
            'replication_lag_seconds': 60.0,  # High lag
            'database_size_gb': 5000.0,  # Very large
            'peak_connections': 950  # Near limit
        })
        
        migration_context = MigrationContext(**{
            **sample_migration_context,
            'cross_account': True,  # Cross account
            'business_criticality': 'critical',
            'network_bandwidth_mbps': 50.0  # Low bandwidth
        })
        
        # Execute
        prediction = ai_orchestrator.predict_failure_risk(
            db_metrics, migration_context, MigrationStrategy.CHUNKED_MIGRATION
        )
        
        # Verify
        assert isinstance(prediction, FailurePrediction)
        assert prediction.risk_level in [FailureRisk.MEDIUM, FailureRisk.HIGH, FailureRisk.CRITICAL]
        assert prediction.confidence > 0.5
        assert len(prediction.failure_categories) > 0
        assert len(prediction.mitigation_actions) > 0
        
        # Should have specific mitigation actions for high-risk scenario
        mitigation_text = ' '.join(prediction.mitigation_actions).lower()
        assert any(keyword in mitigation_text for keyword in ['scale', 'reduce', 'monitor', 'optimize'])
    
    def test_optimize_migration_parameters_high_cpu(self, sample_database_metrics, sample_migration_context):
        """Test parameter optimization for high CPU scenario"""
        # Setup
        db_metrics = DatabaseMetrics(**{
            **sample_database_metrics,
            'avg_cpu_utilization': 85.0,  # High CPU
            'database_size_gb': 500.0
        })
        
        migration_context = MigrationContext(**sample_migration_context)
        
        # Execute
        optimized_params = ai_orchestrator.optimize_migration_parameters(
            MigrationStrategy.DMS_HYBRID, db_metrics, migration_context
        )
        
        # Verify
        assert isinstance(optimized_params, dict)
        assert 'parallel_workers' in optimized_params
        assert 'chunk_size' in optimized_params
        assert 'batch_size' in optimized_params
        
        # High CPU should result in reduced parallelism
        assert optimized_params['parallel_workers'] <= 6  # Should be reduced from default
    
    def test_optimize_migration_parameters_large_database(self, sample_database_metrics, sample_migration_context):
        """Test parameter optimization for large database"""
        # Setup
        db_metrics = DatabaseMetrics(**{
            **sample_database_metrics,
            'database_size_gb': 2000.0,  # Large database
            'avg_cpu_utilization': 50.0  # Normal CPU
        })
        
        migration_context = MigrationContext(**sample_migration_context)
        
        # Execute
        optimized_params = ai_orchestrator.optimize_migration_parameters(
            MigrationStrategy.CHUNKED_MIGRATION, db_metrics, migration_context
        )
        
        # Verify
        assert isinstance(optimized_params, dict)
        
        # Large database should result in increased parallelism and larger chunks
        assert optimized_params['parallel_workers'] >= 8
        assert optimized_params['chunk_size'] >= 25000
    
    def test_optimize_migration_parameters_low_bandwidth(self, sample_database_metrics, sample_migration_context):
        """Test parameter optimization for low bandwidth scenario"""
        # Setup
        db_metrics = DatabaseMetrics(**sample_database_metrics)
        
        migration_context = MigrationContext(**{
            **sample_migration_context,
            'network_bandwidth_mbps': 25.0  # Low bandwidth
        })
        
        # Execute
        optimized_params = ai_orchestrator.optimize_migration_parameters(
            MigrationStrategy.DMS_HYBRID, db_metrics, migration_context
        )
        
        # Verify
        assert isinstance(optimized_params, dict)
        
        # Low bandwidth should result in reduced parallelism
        assert optimized_params['parallel_workers'] <= 4
        
        # Should enable compression
        assert optimized_params['network_settings']['compression_enabled'] is True
    
    @pytest.mark.parametrize("strategy", list(MigrationStrategy))
    def test_all_migration_strategies_supported(self, strategy, sample_database_metrics, sample_migration_context):
        """Test that all migration strategies are properly supported"""
        # Setup
        db_metrics = DatabaseMetrics(**sample_database_metrics)
        migration_context = MigrationContext(**sample_migration_context)
        
        # Execute
        recommendation = ai_orchestrator.recommend_migration_strategy(db_metrics, migration_context)
        optimized_params = ai_orchestrator.optimize_migration_parameters(strategy, db_metrics, migration_context)
        
        # Verify
        assert isinstance(recommendation, StrategyRecommendation)
        assert isinstance(optimized_params, dict)
        assert recommendation.strategy in list(MigrationStrategy)
    
    def test_strategy_recommendation_consistency(self, sample_database_metrics, sample_migration_context):
        """Test that strategy recommendations are consistent for same inputs"""
        # Setup
        db_metrics = DatabaseMetrics(**sample_database_metrics)
        migration_context = MigrationContext(**sample_migration_context)
        
        # Execute multiple times
        recommendations = []
        for _ in range(5):
            rec = ai_orchestrator.recommend_migration_strategy(db_metrics, migration_context)
            recommendations.append(rec)
        
        # Verify consistency
        strategies = [rec.strategy for rec in recommendations]
        confidences = [rec.confidence for rec in recommendations]
        
        # All recommendations should be the same for identical inputs
        assert len(set(strategies)) == 1, "Strategy recommendations should be consistent"
        
        # Confidence scores should be similar (within 10%)
        confidence_range = max(confidences) - min(confidences)
        assert confidence_range < 0.1, "Confidence scores should be consistent"
    
    def test_failure_prediction_with_anomaly_detection(self, sample_database_metrics, sample_migration_context):
        """Test failure prediction includes anomaly detection"""
        # Setup - Create anomalous conditions
        db_metrics = DatabaseMetrics(**{
            **sample_database_metrics,
            'avg_cpu_utilization': 95.0,  # Very high CPU
            'peak_connections': 1000,  # At connection limit
            'replication_lag_seconds': 120.0  # Very high lag
        })
        
        migration_context = MigrationContext(**sample_migration_context)
        
        # Execute
        prediction = ai_orchestrator.predict_failure_risk(
            db_metrics, migration_context, MigrationStrategy.DMS_HYBRID
        )
        
        # Verify
        assert isinstance(prediction, FailurePrediction)
        
        # High-risk conditions should be detected
        assert len(prediction.failure_categories) > 0
        
        # Should include specific failure categories for the anomalous conditions
        failure_categories_text = ' '.join(prediction.failure_categories).lower()
        expected_categories = ['resource_exhaustion', 'connection_limit_exceeded', 'large_dataset_complexity']
        
        # At least one expected category should be present
        assert any(category in failure_categories_text for category in expected_categories)
    
    def test_cross_account_migration_considerations(self, sample_database_metrics, sample_migration_context):
        """Test that cross-account migrations are properly handled"""
        # Setup
        db_metrics = DatabaseMetrics(**sample_database_metrics)
        
        # Test cross-account scenario
        cross_account_context = MigrationContext(**{
            **sample_migration_context,
            'cross_account': True
        })
        
        # Test same-account scenario
        same_account_context = MigrationContext(**{
            **sample_migration_context,
            'cross_account': False
        })
        
        # Execute
        cross_account_rec = ai_orchestrator.recommend_migration_strategy(db_metrics, cross_account_context)
        same_account_rec = ai_orchestrator.recommend_migration_strategy(db_metrics, same_account_context)
        
        cross_account_failure = ai_orchestrator.predict_failure_risk(
            db_metrics, cross_account_context, cross_account_rec.strategy
        )
        same_account_failure = ai_orchestrator.predict_failure_risk(
            db_metrics, same_account_context, same_account_rec.strategy
        )
        
        # Verify
        # Cross-account should have higher risk or different strategy considerations
        assert cross_account_failure.probability >= same_account_failure.probability
        
        # Cross-account failure prediction should include cross-account specific mitigations
        cross_account_mitigations = ' '.join(cross_account_failure.mitigation_actions).lower()
        assert any(term in cross_account_mitigations for term in ['cross-account', 'iam', 'permissions', 'role'])
    
    def test_business_criticality_impact(self, sample_database_metrics, sample_migration_context):
        """Test that business criticality affects recommendations"""
        # Setup
        db_metrics = DatabaseMetrics(**sample_database_metrics)
        
        # Test different criticality levels
        criticality_levels = ['low', 'medium', 'high', 'critical']
        recommendations = {}
        
        for criticality in criticality_levels:
            context = MigrationContext(**{
                **sample_migration_context,
                'business_criticality': criticality
            })
            
            rec = ai_orchestrator.recommend_migration_strategy(db_metrics, context)
            recommendations[criticality] = rec
        
        # Verify
        # Critical systems should prefer lower-risk strategies
        critical_rec = recommendations['critical']
        low_rec = recommendations['low']
        
        # Critical should have equal or lower estimated downtime
        assert critical_rec.estimated_downtime_minutes <= low_rec.estimated_downtime_minutes + 5  # Allow small variance
        
        # Critical should have equal or lower risk level
        risk_order = [FailureRisk.LOW, FailureRisk.MEDIUM, FailureRisk.HIGH, FailureRisk.CRITICAL]
        critical_risk_idx = risk_order.index(critical_rec.risk_level)
        low_risk_idx = risk_order.index(low_rec.risk_level)
        assert critical_risk_idx <= low_risk_idx
    
    def test_parameter_optimization_bounds(self, sample_database_metrics, sample_migration_context):
        """Test that parameter optimization respects bounds"""
        # Setup
        db_metrics = DatabaseMetrics(**sample_database_metrics)
        migration_context = MigrationContext(**sample_migration_context)
        
        # Execute
        params = ai_orchestrator.optimize_migration_parameters(
            MigrationStrategy.DMS_HYBRID, db_metrics, migration_context
        )
        
        # Verify bounds
        assert params['parallel_workers'] >= 1  # Minimum workers
        assert params['parallel_workers'] <= 20  # Reasonable maximum
        assert params['chunk_size'] >= 1000  # Minimum chunk size
        assert params['chunk_size'] <= 100000  # Maximum chunk size
        assert params['batch_size'] >= 100  # Minimum batch size
        assert params['batch_size'] <= 10000  # Maximum batch size
        
        # Verify timeout values are reasonable
        timeouts = params['timeout_settings']
        assert timeouts['connection_timeout'] >= 10
        assert timeouts['connection_timeout'] <= 300
        assert timeouts['query_timeout'] >= 60
        assert timeouts['cutover_timeout'] >= 300
        assert timeouts['rollback_timeout'] >= 600
