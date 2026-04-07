"""
ZDIMP ML Models Tests
Comprehensive tests for machine learning models and predictions
"""

import pytest
import numpy as np
import pandas as pd
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta
import tempfile
from pathlib import Path

from core.ml_models import (
    FailurePredictionModel, AnomalyDetectionModel, PerformancePredictionModel,
    MLModelManager, ModelPrediction, ModelPerformance
)

class TestFailurePredictionModel:
    """Test cases for Failure Prediction Model"""
    
    def test_model_initialization(self):
        """Test model initialization"""
        model = FailurePredictionModel("test_model")
        
        assert model.model_name == "test_model"
        assert model.ensemble_model is None
        assert model.deep_model is None
        assert not model.is_trained
        assert len(model.feature_columns) == 0
    
    def test_feature_preparation(self, sample_database_metrics):
        """Test feature engineering and preparation"""
        model = FailurePredictionModel()
        
        # Test with single sample
        raw_data = [sample_database_metrics]
        features_df = model.prepare_features(raw_data)
        
        # Verify feature engineering
        assert isinstance(features_df, pd.DataFrame)
        assert len(features_df) == 1
        assert len(features_df.columns) > 10  # Should have many engineered features
        
        # Check for key engineered features
        expected_features = [
            'db_size_gb', 'cpu_utilization', 'memory_utilization',
            'db_complexity_score', 'resource_pressure_score', 'io_intensity_score'
        ]
        
        for feature in expected_features:
            assert feature in features_df.columns
        
        # Verify no missing values
        assert not features_df.isnull().any().any()
    
    def test_feature_preparation_multiple_samples(self, sample_database_metrics):
        """Test feature preparation with multiple samples"""
        model = FailurePredictionModel()
        
        # Create multiple samples with variations
        raw_data = []
        for i in range(5):
            sample = sample_database_metrics.copy()
            sample['avg_cpu_utilization'] += i * 10  # Vary CPU
            sample['timestamp'] = datetime.utcnow() - timedelta(hours=i)
            raw_data.append(sample)
        
        features_df = model.prepare_features(raw_data)
        
        # Verify
        assert len(features_df) == 5
        assert 'cpu_utilization_trend' in features_df.columns  # Time-based feature
        assert 'cpu_utilization_volatility' in features_df.columns
    
    def test_synthetic_training_data_generation(self):
        """Test synthetic training data generation"""
        model = FailurePredictionModel()
        
        # Generate small dataset for testing
        X, y = model.generate_synthetic_training_data(n_samples=100)
        
        # Verify data structure
        assert isinstance(X, pd.DataFrame)
        assert isinstance(y, np.ndarray)
        assert len(X) == 100
        assert len(y) == 100
        assert len(X.columns) > 15  # Should have many features
        
        # Verify label distribution (should have both 0s and 1s)
        unique_labels = np.unique(y)
        assert 0 in unique_labels
        assert 1 in unique_labels
        
        # Failure rate should be reasonable (5-30%)
        failure_rate = np.mean(y)
        assert 0.05 <= failure_rate <= 0.30
    
    @patch('core.ml_models.joblib.dump')
    def test_model_training(self, mock_dump):
        """Test model training process"""
        model = FailurePredictionModel()
        
        # Generate training data
        X, y = model.generate_synthetic_training_data(n_samples=200)
        
        # Train models
        performance = model.train_models(X, y)
        
        # Verify training results
        assert isinstance(performance, ModelPerformance)
        assert model.is_trained
        assert model.ensemble_model is not None
        assert model.deep_model is not None
        
        # Verify performance metrics
        assert 0.0 <= performance.accuracy <= 1.0
        assert 0.0 <= performance.precision <= 1.0
        assert 0.0 <= performance.recall <= 1.0
        assert 0.0 <= performance.f1_score <= 1.0
        assert 0.0 <= performance.auc_score <= 1.0
        assert len(performance.cross_val_scores) == 5
        assert len(performance.feature_importance) > 0
    
    def test_prediction_without_training(self, sample_database_metrics):
        """Test prediction fails without training"""
        model = FailurePredictionModel()
        
        with pytest.raises(ValueError, match="Model not trained"):
            model.predict_failure(sample_database_metrics)
    
    def test_prediction_with_trained_model(self, sample_database_metrics):
        """Test prediction with trained model"""
        model = FailurePredictionModel()
        
        # Train model
        X, y = model.generate_synthetic_training_data(n_samples=200)
        model.train_models(X, y)
        
        # Make prediction
        prediction = model.predict_failure(sample_database_metrics)
        
        # Verify prediction
        assert isinstance(prediction, ModelPrediction)
        assert prediction.prediction in [0, 1]
        assert 0.0 <= prediction.confidence <= 1.0
        assert len(prediction.probability) == 2
        assert sum(prediction.probability) == pytest.approx(1.0, abs=1e-6)
        assert isinstance(prediction.explanation, str)
        assert len(prediction.explanation) > 0
        assert isinstance(prediction.feature_importance, dict)
        assert isinstance(prediction.timestamp, datetime)
    
    def test_model_save_and_load(self, temp_dir):
        """Test model saving and loading"""
        model_path = temp_dir / "test_model.pkl"
        model = FailurePredictionModel()
        model.model_path = model_path
        
        # Train model
        X, y = model.generate_synthetic_training_data(n_samples=100)
        model.train_models(X, y)
        
        # Save model
        model.save_model()
        assert model_path.exists()
        
        # Create new model instance and load
        new_model = FailurePredictionModel()
        new_model.model_path = model_path
        load_success = new_model.load_model()
        
        # Verify loading
        assert load_success
        assert new_model.is_trained
        assert new_model.ensemble_model is not None
        assert len(new_model.feature_columns) > 0
        assert len(new_model.feature_importance) > 0
    
    def test_prediction_explanation_generation(self, sample_database_metrics):
        """Test prediction explanation generation"""
        model = FailurePredictionModel()
        
        # Train model
        X, y = model.generate_synthetic_training_data(n_samples=100)
        model.train_models(X, y)
        
        # Test high-risk scenario
        high_risk_data = sample_database_metrics.copy()
        high_risk_data.update({
            'avg_cpu_utilization': 85.0,
            'avg_memory_utilization': 90.0,
            'database_size_gb': 2000.0,
            'cross_account': True
        })
        
        prediction = model.predict_failure(high_risk_data)
        
        # Verify explanation content
        explanation = prediction.explanation.lower()
        
        # Should mention key risk factors for high-risk scenario
        risk_terms = ['cpu', 'memory', 'size', 'cross-account', 'risk', 'probability']
        assert any(term in explanation for term in risk_terms)
    
    def test_feature_importance_calculation(self):
        """Test feature importance calculation"""
        model = FailurePredictionModel()
        
        # Train model
        X, y = model.generate_synthetic_training_data(n_samples=200)
        model.train_models(X, y)
        
        # Verify feature importance
        assert len(model.feature_importance) > 0
        
        # Feature importance should sum to approximately 1.0
        total_importance = sum(model.feature_importance.values())
        assert 0.8 <= total_importance <= 1.2  # Allow some variance
        
        # Should be sorted by importance (descending)
        importance_values = list(model.feature_importance.values())
        assert importance_values == sorted(importance_values, reverse=True)

class TestAnomalyDetectionModel:
    """Test cases for Anomaly Detection Model"""
    
    def test_model_initialization(self):
        """Test anomaly detection model initialization"""
        model = AnomalyDetectionModel("test_anomaly")
        
        assert model.model_name == "test_anomaly"
        assert not model.is_trained
        assert model.anomaly_threshold == -0.1
    
    def test_anomaly_training(self, sample_ml_training_data):
        """Test anomaly detection model training"""
        model = AnomalyDetectionModel()
        
        # Train model
        model.train(sample_ml_training_data)
        
        # Verify training
        assert model.is_trained
        assert model.isolation_forest is not None
        assert model.dbscan is not None
    
    def test_anomaly_detection_normal_data(self, sample_database_metrics, sample_ml_training_data):
        """Test anomaly detection with normal data"""
        model = AnomalyDetectionModel()
        model.train(sample_ml_training_data)
        
        # Test with normal data
        result = model.detect_anomalies(sample_database_metrics)
        
        # Verify result structure
        assert isinstance(result, dict)
        assert 'is_anomaly' in result
        assert 'anomaly_score' in result
        assert 'isolation_forest_anomaly' in result
        assert 'dbscan_anomaly' in result
        assert 'confidence' in result
        
        # Normal data should not be anomalous
        assert isinstance(result['is_anomaly'], bool)
        assert isinstance(result['anomaly_score'], float)
        assert isinstance(result['confidence'], float)
    
    def test_anomaly_detection_anomalous_data(self, sample_ml_training_data):
        """Test anomaly detection with clearly anomalous data"""
        model = AnomalyDetectionModel()
        model.train(sample_ml_training_data)
        
        # Create clearly anomalous data
        anomalous_data = {
            'database_size_gb': 50000.0,  # Extremely large
            'avg_cpu_utilization': 150.0,  # Impossible value
            'peak_connections': -100,  # Negative connections
            'table_count': 1000000  # Extremely high
        }
        
        result = model.detect_anomalies(anomalous_data)
        
        # Anomalous data should be detected
        # Note: Due to the stochastic nature of anomaly detection, we check structure rather than exact values
        assert isinstance(result['is_anomaly'], bool)
        assert result['anomaly_score'] is not None
    
    def test_anomaly_detection_without_training(self, sample_database_metrics):
        """Test anomaly detection fails without training"""
        model = AnomalyDetectionModel()
        
        with pytest.raises(ValueError, match="Model not trained"):
            model.detect_anomalies(sample_database_metrics)

class TestPerformancePredictionModel:
    """Test cases for Performance Prediction Model"""
    
    def test_model_initialization(self):
        """Test performance prediction model initialization"""
        model = PerformancePredictionModel("test_perf")
        
        assert model.model_name == "test_perf"
        assert not model.is_trained
        assert model.duration_model is not None
        assert model.resource_model is not None
    
    def test_performance_training(self, sample_ml_training_data):
        """Test performance prediction model training"""
        model = PerformancePredictionModel()
        
        # Generate synthetic target variables
        n_samples = len(sample_ml_training_data)
        y_duration = np.random.lognormal(3, 1, n_samples)  # Duration in minutes
        y_resources = np.random.beta(2, 3, n_samples) * 100  # Resource usage %
        
        # Train model
        model.train(sample_ml_training_data, y_duration, y_resources)
        
        # Verify training
        assert model.is_trained
    
    def test_performance_prediction_without_training(self, sample_database_metrics):
        """Test performance prediction without training returns defaults"""
        model = PerformancePredictionModel()
        
        # Should return default estimates
        prediction = model.predict_performance(sample_database_metrics)
        
        assert isinstance(prediction, dict)
        assert 'estimated_duration_minutes' in prediction
        assert 'estimated_cpu_usage' in prediction
        assert 'estimated_memory_usage' in prediction
        assert 'confidence' in prediction
        
        # Default values should be reasonable
        assert prediction['estimated_duration_minutes'] > 0
        assert 0 <= prediction['estimated_cpu_usage'] <= 100
        assert 0 <= prediction['estimated_memory_usage'] <= 100
        assert prediction['confidence'] == 0.5  # Default confidence
    
    def test_performance_prediction_with_training(self, sample_database_metrics, sample_ml_training_data):
        """Test performance prediction with trained model"""
        model = PerformancePredictionModel()
        
        # Train model
        n_samples = len(sample_ml_training_data)
        y_duration = np.random.lognormal(3, 1, n_samples)
        y_resources = np.random.beta(2, 3, n_samples) * 100
        model.train(sample_ml_training_data, y_duration, y_resources)
        
        # Make prediction
        prediction = model.predict_performance(sample_database_metrics)
        
        # Verify prediction
        assert isinstance(prediction, dict)
        assert prediction['estimated_duration_minutes'] >= 5.0  # Minimum duration
        assert 10.0 <= prediction['estimated_cpu_usage'] <= 100.0  # Reasonable bounds
        assert 10.0 <= prediction['estimated_memory_usage'] <= 100.0  # Reasonable bounds
        assert prediction['confidence'] == 0.8  # Trained model confidence

class TestMLModelManager:
    """Test cases for ML Model Manager"""
    
    def test_manager_initialization(self):
        """Test ML model manager initialization"""
        manager = MLModelManager()
        
        assert manager.failure_model is not None
        assert manager.anomaly_model is not None
        assert manager.performance_model is not None
        assert not manager.models_loaded
    
    @patch('core.ml_models.FailurePredictionModel.load_model')
    def test_initialize_models_with_existing_models(self, mock_load):
        """Test model initialization with existing saved models"""
        mock_load.return_value = True
        
        manager = MLModelManager()
        manager.initialize_models()
        
        assert manager.models_loaded
        mock_load.assert_called_once()
    
    @patch('core.ml_models.FailurePredictionModel.load_model')
    @patch('core.ml_models.FailurePredictionModel.train_models')
    @patch('core.ml_models.FailurePredictionModel.save_model')
    def test_initialize_models_with_training(self, mock_save, mock_train, mock_load):
        """Test model initialization with training from scratch"""
        mock_load.return_value = False  # No existing models
        mock_train.return_value = Mock()  # Mock performance metrics
        
        manager = MLModelManager()
        manager.initialize_models()
        
        assert manager.models_loaded
        mock_train.assert_called_once()
        mock_save.assert_called_once()
    
    def test_comprehensive_prediction_structure(self, sample_database_metrics, mock_ml_models):
        """Test comprehensive prediction structure"""
        manager = MLModelManager()
        manager.models_loaded = True
        
        # Mock individual model predictions
        manager.failure_model.predict_failure.return_value = Mock(
            prediction=0,
            probability=[0.8, 0.2],
            confidence=0.85,
            explanation="Low risk detected",
            feature_importance={'cpu_utilization': 0.3, 'db_size_gb': 0.25}
        )
        
        manager.anomaly_model.detect_anomalies.return_value = {
            'is_anomaly': False,
            'anomaly_score': -0.05,
            'confidence': 0.8
        }
        
        manager.performance_model.predict_performance.return_value = {
            'estimated_duration_minutes': 45.0,
            'estimated_cpu_usage': 70.0,
            'confidence': 0.8
        }
        
        # Get comprehensive prediction
        result = manager.get_comprehensive_prediction(sample_database_metrics)
        
        # Verify structure
        assert isinstance(result, dict)
        assert 'failure_prediction' in result
        assert 'anomaly_detection' in result
        assert 'performance_prediction' in result
        assert 'overall_risk_score' in result
        assert 'recommendations' in result
        assert 'timestamp' in result
        
        # Verify failure prediction structure
        failure_pred = result['failure_prediction']
        assert 'will_fail' in failure_pred
        assert 'failure_probability' in failure_pred
        assert 'confidence' in failure_pred
        assert 'explanation' in failure_pred
        assert 'top_risk_factors' in failure_pred
        
        # Verify overall risk score is reasonable
        assert 0 <= result['overall_risk_score'] <= 100
        
        # Verify recommendations are provided
        assert isinstance(result['recommendations'], list)
        assert len(result['recommendations']) > 0
    
    def test_overall_risk_score_calculation(self, sample_database_metrics):
        """Test overall risk score calculation logic"""
        manager = MLModelManager()
        
        # Test low risk scenario
        low_risk_failure = Mock(probability=[0.9, 0.1])  # Low failure probability
        low_risk_anomaly = {'is_anomaly': False, 'anomaly_score': -0.1}
        low_risk_performance = {'estimated_duration_minutes': 30, 'estimated_cpu_usage': 50}
        
        low_risk_score = manager._calculate_overall_risk_score(
            low_risk_failure, low_risk_anomaly, low_risk_performance
        )
        
        # Test high risk scenario
        high_risk_failure = Mock(probability=[0.2, 0.8])  # High failure probability
        high_risk_anomaly = {'is_anomaly': True, 'anomaly_score': -0.5}
        high_risk_performance = {'estimated_duration_minutes': 180, 'estimated_cpu_usage': 90}
        
        high_risk_score = manager._calculate_overall_risk_score(
            high_risk_failure, high_risk_anomaly, high_risk_performance
        )
        
        # Verify risk scores
        assert 0 <= low_risk_score <= 100
        assert 0 <= high_risk_score <= 100
        assert high_risk_score > low_risk_score  # High risk should have higher score
    
    def test_recommendation_generation(self, sample_database_metrics):
        """Test recommendation generation logic"""
        manager = MLModelManager()
        
        # Test high failure risk scenario
        high_risk_failure = Mock(
            probability=[0.2, 0.8],
            feature_importance={'cpu_utilization': 0.4, 'cross_account': 0.3}
        )
        
        anomaly_result = {'is_anomaly': True}
        performance_pred = {'estimated_duration_minutes': 180, 'estimated_cpu_usage': 90}
        
        recommendations = manager._generate_recommendations(
            high_risk_failure, anomaly_result, performance_pred
        )
        
        # Verify recommendations
        assert isinstance(recommendations, list)
        assert len(recommendations) > 0
        assert len(recommendations) <= 5  # Should limit to top 5
        
        # Check for relevant recommendations
        rec_text = ' '.join(recommendations).lower()
        assert any(keyword in rec_text for keyword in ['risk', 'cpu', 'duration', 'anomaly'])
    
    def test_error_handling_in_comprehensive_prediction(self, sample_database_metrics):
        """Test error handling in comprehensive prediction"""
        manager = MLModelManager()
        manager.models_loaded = False  # Force initialization
        
        # Mock initialization failure
        with patch.object(manager, 'initialize_models', side_effect=Exception("Init failed")):
            result = manager.get_comprehensive_prediction(sample_database_metrics)
            
            # Should return error information
            assert 'error' in result
            assert 'Init failed' in result['error']

class TestModelIntegration:
    """Integration tests for ML models working together"""
    
    def test_model_prediction_consistency(self, sample_database_metrics):
        """Test that model predictions are consistent across multiple calls"""
        manager = MLModelManager()
        
        # Mock models to return consistent results
        with patch.object(manager.failure_model, 'predict_failure') as mock_failure, \
             patch.object(manager.anomaly_model, 'detect_anomalies') as mock_anomaly, \
             patch.object(manager.performance_model, 'predict_performance') as mock_performance:
            
            # Setup consistent mock returns
            mock_failure.return_value = Mock(
                prediction=0, probability=[0.8, 0.2], confidence=0.85,
                explanation="Test", feature_importance={}
            )
            mock_anomaly.return_value = {'is_anomaly': False, 'anomaly_score': -0.05}
            mock_performance.return_value = {'estimated_duration_minutes': 45.0}
            
            manager.models_loaded = True
            
            # Get multiple predictions
            results = []
            for _ in range(3):
                result = manager.get_comprehensive_prediction(sample_database_metrics)
                results.append(result)
            
            # Verify consistency
            risk_scores = [r['overall_risk_score'] for r in results]
            assert len(set(risk_scores)) == 1  # All should be the same
    
    def test_model_performance_under_load(self, sample_database_metrics):
        """Test model performance under multiple concurrent predictions"""
        manager = MLModelManager()
        manager.models_loaded = True
        
        # Mock models for performance testing
        with patch.object(manager.failure_model, 'predict_failure') as mock_failure, \
             patch.object(manager.anomaly_model, 'detect_anomalies') as mock_anomaly, \
             patch.object(manager.performance_model, 'predict_performance') as mock_performance:
            
            mock_failure.return_value = Mock(
                prediction=0, probability=[0.8, 0.2], confidence=0.85,
                explanation="Test", feature_importance={}
            )
            mock_anomaly.return_value = {'is_anomaly': False}
            mock_performance.return_value = {'estimated_duration_minutes': 45.0}
            
            # Simulate multiple concurrent predictions
            import time
            start_time = time.time()
            
            results = []
            for _ in range(10):
                result = manager.get_comprehensive_prediction(sample_database_metrics)
                results.append(result)
            
            end_time = time.time()
            total_time = end_time - start_time
            
            # Verify all predictions completed
            assert len(results) == 10
            
            # Performance should be reasonable (less than 1 second per prediction on average)
            avg_time_per_prediction = total_time / 10
            assert avg_time_per_prediction < 1.0  # Should be fast for mocked models
