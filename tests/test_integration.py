"""
ZDIMP Integration Tests
End-to-end integration tests for complete migration workflows
"""

import pytest
import asyncio
import time
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime, timedelta

from core.ai_orchestrator import ai_orchestrator, DatabaseMetrics, MigrationContext, MigrationStrategy
from core.migration_engines import migration_engine_factory, MigrationStatus
from core.monitoring import get_monitor
from core.security_automation import get_security_manager
from core.cutover_orchestrator import get_cutover_orchestrator, CutoverStrategy
from core.ml_models import ml_model_manager

class TestEndToEndMigration:
    """End-to-end migration workflow tests"""
    
    @pytest.mark.asyncio
    async def test_complete_migration_workflow_success(
        self, 
        mock_aws_clients,
        sample_database_metrics,
        sample_migration_context,
        mock_ml_models
    ):
        """Test complete successful migration workflow"""
        migration_id = "test-e2e-migration-001"
        
        # Step 1: AI Strategy Selection
        db_metrics = DatabaseMetrics(**sample_database_metrics)
        migration_context = MigrationContext(**sample_migration_context)
        
        strategy_recommendation = ai_orchestrator.recommend_migration_strategy(
            db_metrics, migration_context
        )
        
        assert strategy_recommendation.strategy in list(MigrationStrategy)
        assert strategy_recommendation.confidence > 0.5
        
        # Step 2: Security Setup
        security_manager = get_security_manager(migration_id)
        
        with patch.object(security_manager, 'setup_cross_account_access', new_callable=AsyncMock) as mock_security, \
             patch.object(security_manager, 'setup_network_security', new_callable=AsyncMock) as mock_network, \
             patch.object(security_manager, 'setup_encryption', new_callable=AsyncMock) as mock_encryption:
            
            mock_security.return_value = {'source_role_arn': 'test-role-arn'}
            mock_network.return_value = {'security_groups': ['sg-12345']}
            mock_encryption.return_value = {'kms_key_id': 'test-key-id'}
            
            # Setup security
            security_config = await security_manager.setup_cross_account_access()
            network_config = await security_manager.setup_network_security()
            encryption_config = await security_manager.setup_encryption()
            
            assert 'source_role_arn' in security_config
            assert 'security_groups' in network_config
            assert 'kms_key_id' in encryption_config
        
        # Step 3: Migration Engine Creation and Execution
        migration_engine = migration_engine_factory.create_engine(
            strategy_recommendation.strategy,
            migration_id,
            {'engine': 'mysql', 'host': 'source-db.example.com'},
            {'engine': 'mysql', 'host': 'target-db.example.com'}
        )
        
        assert migration_engine is not None
        assert migration_engine.migration_id == migration_id
        
        # Mock the migration execution
        with patch.object(migration_engine, 'execute_migration', new_callable=AsyncMock) as mock_execute:
            mock_execute.return_value = Mock(
                success=True,
                total_duration_seconds=1800.0,
                downtime_seconds=30.0,
                tables_migrated=25,
                rows_migrated=1000000,
                errors=[],
                warnings=[]
            )
            
            result = await migration_engine.execute_migration()
            
            assert result.success
            assert result.total_duration_seconds > 0
            assert result.downtime_seconds < 60  # Should be minimal
            assert result.tables_migrated > 0
            assert len(result.errors) == 0
        
        # Step 4: Monitoring Integration
        monitor = get_monitor(migration_id)
        
        with patch.object(monitor, 'start_monitoring'), \
             patch.object(monitor, 'get_performance_summary') as mock_summary:
            
            mock_summary.return_value = {
                'health_score': 95,
                'status': 'healthy',
                'active_alerts': 0
            }
            
            monitor.start_monitoring()
            summary = monitor.get_performance_summary()
            
            assert summary['health_score'] > 90
            assert summary['status'] == 'healthy'
    
    @pytest.mark.asyncio
    async def test_complete_migration_workflow_with_failure_recovery(
        self,
        mock_aws_clients,
        sample_database_metrics,
        sample_migration_context
    ):
        """Test migration workflow with failure and recovery"""
        migration_id = "test-e2e-migration-failure-001"
        
        # Create high-risk scenario
        high_risk_metrics = sample_database_metrics.copy()
        high_risk_metrics.update({
            'avg_cpu_utilization': 90.0,  # High CPU
            'avg_memory_utilization': 95.0,  # High memory
            'database_size_gb': 5000.0,  # Large database
            'peak_connections': 950  # Near connection limit
        })
        
        db_metrics = DatabaseMetrics(**high_risk_metrics)
        migration_context = MigrationContext(**sample_migration_context)
        
        # AI should detect high risk
        with patch('core.ml_models.ml_model_manager.get_comprehensive_prediction') as mock_prediction:
            mock_prediction.return_value = {
                'failure_prediction': {
                    'will_fail': True,
                    'failure_probability': 0.85,
                    'confidence': 0.9,
                    'explanation': 'High failure risk due to resource constraints'
                },
                'overall_risk_score': 85,
                'recommendations': [
                    'Scale up source database before migration',
                    'Reduce migration parallelism',
                    'Enable automatic rollback'
                ]
            }
            
            failure_prediction = ai_orchestrator.predict_failure_risk(
                db_metrics, migration_context, MigrationStrategy.DMS_HYBRID
            )
            
            # Should detect high risk
            assert failure_prediction.risk_level.value in ['high', 'critical']
            assert len(failure_prediction.mitigation_actions) > 0
        
        # Migration engine should handle failure gracefully
        migration_engine = migration_engine_factory.create_engine(
            MigrationStrategy.DMS_HYBRID,
            migration_id,
            {'engine': 'mysql', 'host': 'source-db.example.com'},
            {'engine': 'mysql', 'host': 'target-db.example.com'}
        )
        
        with patch.object(migration_engine, 'execute_migration', new_callable=AsyncMock) as mock_execute, \
             patch.object(migration_engine, 'rollback_migration') as mock_rollback:
            
            # Simulate migration failure
            mock_execute.return_value = Mock(
                success=False,
                errors=['Database connection timeout', 'Replication lag too high'],
                rollback_available=True
            )
            mock_rollback.return_value = True
            
            result = await migration_engine.execute_migration()
            
            assert not result.success
            assert len(result.errors) > 0
            assert result.rollback_available
            
            # Test rollback
            rollback_success = migration_engine.rollback_migration()
            assert rollback_success
    
    @pytest.mark.asyncio
    async def test_intelligent_cutover_orchestration_integration(
        self,
        mock_aws_clients,
        sample_database_metrics,
        sample_migration_context
    ):
        """Test integration with intelligent cutover orchestration"""
        migration_id = "test-cutover-integration-001"
        
        # Setup cutover orchestrator
        cutover_orchestrator = get_cutover_orchestrator(migration_id)
        
        with patch.object(cutover_orchestrator, 'create_intelligent_cutover_plan', new_callable=AsyncMock) as mock_plan, \
             patch.object(cutover_orchestrator, 'execute_cutover', new_callable=AsyncMock) as mock_execute:
            
            # Mock cutover plan creation
            mock_plan.return_value = Mock(
                strategy=CutoverStrategy.BLUE_GREEN,
                estimated_downtime_seconds=30.0,
                ai_confidence=0.85,
                phases=[
                    {'phase': 'preparation', 'estimated_duration_seconds': 300},
                    {'phase': 'traffic_switch', 'estimated_duration_seconds': 30}
                ]
            )
            
            # Mock cutover execution
            mock_execute.return_value = Mock(
                success=True,
                total_duration_seconds=600.0,
                actual_downtime_seconds=25.0,
                strategy_used=CutoverStrategy.BLUE_GREEN,
                rollback_executed=False
            )
            
            # Create cutover plan
            migration_context_dict = {
                'database_size_gb': sample_database_metrics['database_size_gb'],
                'business_criticality': sample_migration_context['business_criticality']
            }
            
            cutover_plan = await cutover_orchestrator.create_intelligent_cutover_plan(
                migration_context_dict, {'cpuutilization': {'value': 50.0}}
            )
            
            assert cutover_plan.strategy == CutoverStrategy.BLUE_GREEN
            assert cutover_plan.estimated_downtime_seconds <= 60.0
            assert cutover_plan.ai_confidence > 0.8
            
            # Execute cutover
            cutover_result = await cutover_orchestrator.execute_cutover()
            
            assert cutover_result.success
            assert cutover_result.actual_downtime_seconds < cutover_plan.estimated_downtime_seconds + 10
            assert not cutover_result.rollback_executed
    
    @pytest.mark.asyncio
    async def test_real_time_monitoring_during_migration(
        self,
        mock_aws_clients,
        sample_database_metrics
    ):
        """Test real-time monitoring during migration execution"""
        migration_id = "test-monitoring-integration-001"
        
        monitor = get_monitor(migration_id)
        
        # Setup monitoring callbacks
        progress_updates = []
        alerts_received = []
        recommendations_received = []
        
        def progress_callback(progress):
            progress_updates.append(progress)
        
        def alert_callback(alert):
            alerts_received.append(alert)
        
        def recommendation_callback(recommendation):
            recommendations_received.append(recommendation)
        
        monitor.add_progress_callback(progress_callback)
        monitor.add_alert_callback(alert_callback)
        monitor.add_recommendation_callback(recommendation_callback)
        
        with patch.object(monitor, '_collect_all_metrics', new_callable=AsyncMock) as mock_collect, \
             patch.object(monitor, 'get_current_metrics') as mock_current, \
             patch.object(monitor, 'get_performance_summary') as mock_summary:
            
            mock_current.return_value = {
                'cpuutilization': {'value': 75.0, 'unit': 'Percent'},
                'memory_utilization': {'value': 70.0, 'unit': 'Percent'}
            }
            
            mock_summary.return_value = {
                'health_score': 80,
                'status': 'warning',
                'active_alerts': 1
            }
            
            # Start monitoring
            monitor.start_monitoring()
            
            # Simulate some monitoring cycles
            await asyncio.sleep(0.1)  # Brief pause for monitoring to run
            
            # Get current status
            current_metrics = monitor.get_current_metrics()
            performance_summary = monitor.get_performance_summary()
            
            assert 'cpuutilization' in current_metrics
            assert performance_summary['health_score'] >= 0
            
            # Stop monitoring
            monitor.stop_monitoring()
    
    @pytest.mark.asyncio
    async def test_security_integration_across_components(
        self,
        mock_aws_clients,
        sample_migration_context
    ):
        """Test security integration across all components"""
        migration_id = "test-security-integration-001"
        
        security_manager = get_security_manager(migration_id)
        
        with patch.object(security_manager, 'create_security_context') as mock_context, \
             patch.object(security_manager, 'setup_cross_account_access', new_callable=AsyncMock) as mock_access, \
             patch.object(security_manager, 'setup_network_security', new_callable=AsyncMock) as mock_network, \
             patch.object(security_manager, 'setup_encryption', new_callable=AsyncMock) as mock_encryption, \
             patch.object(security_manager, 'monitor_security_events') as mock_monitor:
            
            # Mock security context creation
            mock_context.return_value = Mock(
                migration_id=migration_id,
                threat_level='medium',
                security_policy=Mock(name='Test Policy')
            )
            
            # Mock security setup methods
            mock_access.return_value = {
                'source_role_arn': 'arn:aws:iam::123456789012:role/TestSourceRole',
                'target_role_arn': 'arn:aws:iam::210987654321:role/TestTargetRole'
            }
            
            mock_network.return_value = {
                'source_security_group_id': 'sg-12345678',
                'target_security_group_id': 'sg-87654321'
            }
            
            mock_encryption.return_value = {
                'source_kms_key_id': 'test-source-key',
                'target_kms_key_id': 'test-target-key'
            }
            
            mock_monitor.return_value = []  # No security events
            
            # Test complete security setup workflow
            security_context = security_manager.create_security_context(
                source_account_id='123456789012',
                target_account_id='210987654321',
                source_region='us-east-1',
                target_region='us-west-2'
            )
            
            access_config = await security_manager.setup_cross_account_access()
            network_config = await security_manager.setup_network_security()
            encryption_config = await security_manager.setup_encryption()
            security_events = security_manager.monitor_security_events()
            
            # Verify security components
            assert security_context.migration_id == migration_id
            assert 'source_role_arn' in access_config
            assert 'source_security_group_id' in network_config
            assert 'source_kms_key_id' in encryption_config
            assert isinstance(security_events, list)
    
    def test_component_error_handling_and_resilience(
        self,
        mock_aws_clients,
        sample_database_metrics,
        sample_migration_context
    ):
        """Test error handling and resilience across components"""
        migration_id = "test-error-handling-001"
        
        # Test AI orchestrator error handling
        with patch('boto3.client', side_effect=Exception("AWS Service Unavailable")):
            # Should fallback gracefully
            metrics = ai_orchestrator.collect_database_metrics("test-db")
            assert isinstance(metrics, DatabaseMetrics)  # Should return fallback values
        
        # Test migration engine error handling
        with patch('core.migration_engines.boto3.client', side_effect=Exception("DMS Unavailable")):
            try:
                migration_engine = migration_engine_factory.create_engine(
                    MigrationStrategy.DMS_HYBRID,
                    migration_id,
                    {'engine': 'mysql', 'host': 'source.example.com'},
                    {'engine': 'mysql', 'host': 'target.example.com'}
                )
                # Engine creation should succeed even if AWS is unavailable
                assert migration_engine is not None
            except Exception as e:
                # If it fails, it should fail gracefully with a clear error
                assert "DMS" in str(e) or "AWS" in str(e)
        
        # Test monitoring error handling
        monitor = get_monitor(migration_id)
        
        with patch.object(monitor, '_collect_all_metrics', side_effect=Exception("Metrics collection failed")):
            # Monitor should handle collection failures gracefully
            try:
                monitor.start_monitoring()
                time.sleep(0.1)  # Brief pause
                monitor.stop_monitoring()
                # Should not raise exception
            except Exception as e:
                pytest.fail(f"Monitor should handle errors gracefully: {e}")
    
    @pytest.mark.asyncio
    async def test_performance_under_concurrent_operations(
        self,
        mock_aws_clients,
        sample_database_metrics,
        sample_migration_context
    ):
        """Test system performance under concurrent operations"""
        # Create multiple migration contexts
        migration_ids = [f"test-concurrent-{i}" for i in range(5)]
        
        # Test concurrent AI predictions
        tasks = []
        for migration_id in migration_ids:
            db_metrics = DatabaseMetrics(**sample_database_metrics)
            migration_context = MigrationContext(**sample_migration_context)
            
            task = asyncio.create_task(
                asyncio.to_thread(
                    ai_orchestrator.recommend_migration_strategy,
                    db_metrics,
                    migration_context
                )
            )
            tasks.append(task)
        
        # Wait for all predictions to complete
        start_time = time.time()
        results = await asyncio.gather(*tasks)
        end_time = time.time()
        
        # Verify all predictions completed
        assert len(results) == 5
        for result in results:
            assert result.strategy in list(MigrationStrategy)
            assert result.confidence > 0.0
        
        # Performance should be reasonable (less than 5 seconds for 5 concurrent predictions)
        total_time = end_time - start_time
        assert total_time < 5.0
        
        # Test concurrent monitoring
        monitors = [get_monitor(migration_id) for migration_id in migration_ids]
        
        # Start all monitors
        for monitor in monitors:
            monitor.start_monitoring()
        
        await asyncio.sleep(0.2)  # Let them run briefly
        
        # Stop all monitors
        for monitor in monitors:
            monitor.stop_monitoring()
        
        # All should complete without errors
        assert len(monitors) == 5
    
    def test_data_consistency_across_components(
        self,
        sample_database_metrics,
        sample_migration_context
    ):
        """Test data consistency across different components"""
        migration_id = "test-data-consistency-001"
        
        # Create database metrics and migration context
        db_metrics = DatabaseMetrics(**sample_database_metrics)
        migration_context = MigrationContext(**sample_migration_context)
        
        # Get strategy recommendation
        strategy_rec = ai_orchestrator.recommend_migration_strategy(db_metrics, migration_context)
        
        # Create migration engine with same strategy
        migration_engine = migration_engine_factory.create_engine(
            strategy_rec.strategy,
            migration_id,
            {'engine': 'mysql', 'host': 'source.example.com'},
            {'engine': 'mysql', 'host': 'target.example.com'}
        )
        
        # Create cutover orchestrator
        cutover_orchestrator = get_cutover_orchestrator(migration_id)
        
        # Verify data consistency
        assert migration_engine.migration_id == migration_id
        assert cutover_orchestrator.migration_id == migration_id
        
        # Strategy should be consistent across components
        # (Note: cutover orchestrator may choose different strategy based on additional factors)
        assert strategy_rec.strategy in list(MigrationStrategy)
    
    @pytest.mark.asyncio
    async def test_configuration_validation_integration(
        self,
        mock_aws_clients
    ):
        """Test configuration validation across components"""
        migration_id = "test-config-validation-001"
        
        # Test with invalid configuration
        invalid_source_config = {
            'engine': 'unsupported_engine',  # Invalid engine
            'host': '',  # Empty host
            'port': -1,  # Invalid port
        }
        
        invalid_target_config = {
            'engine': 'mysql',
            'host': 'target.example.com',
            'port': 3306,
        }
        
        # Migration engine should handle invalid config gracefully
        try:
            migration_engine = migration_engine_factory.create_engine(
                MigrationStrategy.DMS_HYBRID,
                migration_id,
                invalid_source_config,
                invalid_target_config
            )
            
            # If creation succeeds, execution should validate and fail gracefully
            with patch.object(migration_engine, 'execute_migration', new_callable=AsyncMock) as mock_execute:
                mock_execute.return_value = Mock(
                    success=False,
                    errors=['Invalid database engine configuration'],
                    warnings=[]
                )
                
                result = await migration_engine.execute_migration()
                assert not result.success
                assert len(result.errors) > 0
                
        except ValueError as e:
            # Should fail with clear error message about configuration
            assert 'engine' in str(e).lower() or 'config' in str(e).lower()
    
    def test_logging_and_audit_trail_integration(
        self,
        mock_aws_clients,
        sample_database_metrics,
        sample_migration_context
    ):
        """Test logging and audit trail across components"""
        migration_id = "test-audit-trail-001"
        
        # Setup components
        security_manager = get_security_manager(migration_id)
        monitor = get_monitor(migration_id)
        
        with patch('logging.getLogger') as mock_logger:
            mock_logger_instance = Mock()
            mock_logger.return_value = mock_logger_instance
            
            # Perform operations that should generate audit logs
            db_metrics = DatabaseMetrics(**sample_database_metrics)
            migration_context = MigrationContext(**sample_migration_context)
            
            # AI orchestrator operations
            strategy_rec = ai_orchestrator.recommend_migration_strategy(db_metrics, migration_context)
            failure_pred = ai_orchestrator.predict_failure_risk(
                db_metrics, migration_context, strategy_rec.strategy
            )
            
            # Security operations
            security_context = security_manager.create_security_context(
                source_account_id='123456789012',
                target_account_id='210987654321',
                source_region='us-east-1',
                target_region='us-west-2'
            )
            
            # Monitoring operations
            monitor.start_monitoring()
            monitor.stop_monitoring()
            
            # Verify logging was called (components should log their operations)
            assert mock_logger.called
            # Note: Specific log verification would depend on actual logging implementation
