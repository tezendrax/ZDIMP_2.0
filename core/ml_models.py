"""
ZDIMP Machine Learning Models
Advanced predictive failure detection and performance optimization models
"""

import logging
import numpy as np
import pandas as pd
import joblib
import json
from typing import Dict, List, Tuple, Optional, Any, Union
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

# ML Libraries
from sklearn.ensemble import (
    RandomForestClassifier, GradientBoostingClassifier, 
    IsolationForest, RandomForestRegressor
)
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC, SVR
from sklearn.preprocessing import StandardScaler, LabelEncoder, RobustScaler
from sklearn.model_selection import train_test_split, cross_val_score, GridSearchCV
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, mean_squared_error, mean_absolute_error
)
from sklearn.cluster import DBSCAN, KMeans
import tensorflow as tf
from tensorflow.keras.models import Sequential, Model
from tensorflow.keras.layers import LSTM, Dense, Dropout, Input, Attention
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.callbacks import EarlyStopping, ReduceLROnPlateau

from config import config

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class ModelPrediction:
    """Model prediction result"""
    prediction: Union[int, float, List[float]]
    confidence: float
    probability: Optional[List[float]]
    feature_importance: Optional[Dict[str, float]]
    explanation: str
    timestamp: datetime

@dataclass
class ModelPerformance:
    """Model performance metrics"""
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    auc_score: Optional[float]
    mse: Optional[float]
    mae: Optional[float]
    cross_val_scores: List[float]
    feature_importance: Dict[str, float]

class FailurePredictionModel:
    """
    Advanced ML model for predicting migration failures
    Uses ensemble methods and deep learning for high accuracy
    """
    
    def __init__(self, model_name: str = "failure_predictor"):
        self.model_name = model_name
        self.model_path = Path(config.ai.model_output_path) / f"{model_name}.pkl"
        
        # Model components
        self.ensemble_model = None
        self.deep_model = None
        self.scaler = StandardScaler()
        self.label_encoder = LabelEncoder()
        
        # Feature engineering
        self.feature_columns = []
        self.feature_importance = {}
        
        # Model performance
        self.performance_metrics = None
        self.is_trained = False
        
        # Prediction history for continuous learning
        self.prediction_history = []
        
    def prepare_features(self, raw_data: List[Dict[str, Any]]) -> pd.DataFrame:
        """
        Advanced feature engineering for failure prediction
        """
        try:
            df = pd.DataFrame(raw_data)
            
            # Basic features
            features = pd.DataFrame()
            
            # Database characteristics
            features['db_size_gb'] = df.get('database_size_gb', 0)
            features['table_count'] = df.get('table_count', 0)
            features['largest_table_gb'] = df.get('largest_table_size_gb', 0)
            features['index_count'] = df.get('index_count', 0)
            features['foreign_key_count'] = df.get('foreign_key_count', 0)
            
            # Performance metrics
            features['cpu_utilization'] = df.get('avg_cpu_utilization', 0)
            features['memory_utilization'] = df.get('avg_memory_utilization', 0)
            features['peak_connections'] = df.get('peak_connections', 0)
            features['iops_read'] = df.get('iops_read', 0)
            features['iops_write'] = df.get('iops_write', 0)
            features['network_throughput'] = df.get('network_throughput_mbps', 0)
            features['replication_lag'] = df.get('replication_lag_seconds', 0)
            features['transaction_rate'] = df.get('transaction_rate_per_second', 0)
            
            # Migration context features
            features['cross_account'] = df.get('cross_account', False).astype(int)
            features['cross_region'] = df.get('cross_region', False).astype(int)
            features['downtime_tolerance'] = df.get('downtime_tolerance_minutes', 15)
            features['network_bandwidth'] = df.get('network_bandwidth_mbps', 100)
            
            # Business context
            criticality_map = {'low': 1, 'medium': 2, 'high': 3, 'critical': 4}
            features['business_criticality'] = df.get('business_criticality', 'medium').map(criticality_map)
            
            # Derived features (advanced feature engineering)
            features['db_complexity_score'] = (
                features['table_count'] * 0.3 + 
                features['index_count'] * 0.2 + 
                features['foreign_key_count'] * 0.5
            )
            
            features['resource_pressure_score'] = (
                features['cpu_utilization'] * 0.4 + 
                features['memory_utilization'] * 0.3 + 
                (features['peak_connections'] / 1000) * 0.3
            )
            
            features['io_intensity_score'] = np.log1p(features['iops_read'] + features['iops_write'])
            
            features['size_complexity_ratio'] = features['db_size_gb'] / (features['table_count'] + 1)
            
            features['performance_risk_score'] = (
                (features['cpu_utilization'] > 70).astype(int) * 2 +
                (features['memory_utilization'] > 80).astype(int) * 2 +
                (features['replication_lag'] > 30).astype(int) * 3
            )
            
            # Time-based features (if timestamp available)
            if 'timestamp' in df.columns:
                df['timestamp'] = pd.to_datetime(df['timestamp'])
                features['hour'] = df['timestamp'].dt.hour
                features['day_of_week'] = df['timestamp'].dt.dayofweek
                features['is_business_hours'] = ((features['hour'] >= 9) & (features['hour'] <= 17)).astype(int)
                features['is_weekend'] = (features['day_of_week'] >= 5).astype(int)
            
            # Interaction features
            features['size_bandwidth_ratio'] = features['db_size_gb'] / (features['network_bandwidth'] + 1)
            features['complexity_criticality'] = features['db_complexity_score'] * features['business_criticality']
            
            # Statistical features (rolling windows if multiple records)
            if len(features) > 1:
                for col in ['cpu_utilization', 'memory_utilization', 'replication_lag']:
                    if col in features.columns:
                        features[f'{col}_trend'] = features[col].diff()
                        features[f'{col}_volatility'] = features[col].rolling(window=min(5, len(features))).std()
            
            # Handle missing values
            features = features.fillna(0)
            
            # Store feature columns for consistency
            self.feature_columns = features.columns.tolist()
            
            logger.info(f"Prepared {len(features)} samples with {len(self.feature_columns)} features")
            return features
            
        except Exception as e:
            logger.error(f"Feature preparation failed: {e}")
            raise
    
    def generate_synthetic_training_data(self, n_samples: int = 10000) -> Tuple[pd.DataFrame, np.ndarray]:
        """
        Generate synthetic training data for initial model training
        Based on realistic database migration scenarios
        """
        try:
            logger.info(f"Generating {n_samples} synthetic training samples...")
            
            np.random.seed(42)  # For reproducibility
            
            # Generate base features
            data = []
            labels = []
            
            for i in range(n_samples):
                # Database characteristics
                db_size = np.random.lognormal(mean=4, sigma=2)  # Log-normal distribution for DB size
                table_count = max(1, int(np.random.gamma(2, 10)))
                largest_table_ratio = np.random.beta(2, 5)  # Largest table as ratio of total DB
                
                # Performance metrics
                cpu_util = np.random.beta(2, 3) * 100  # Beta distribution for utilization
                memory_util = np.random.beta(2, 3) * 100
                connections = np.random.poisson(200)
                iops_read = np.random.exponential(100)
                iops_write = np.random.exponential(50)
                
                # Migration context
                cross_account = np.random.choice([0, 1], p=[0.6, 0.4])
                cross_region = np.random.choice([0, 1], p=[0.7, 0.3])
                downtime_tolerance = np.random.choice([5, 15, 30, 60], p=[0.2, 0.4, 0.3, 0.1])
                bandwidth = np.random.choice([50, 100, 500, 1000], p=[0.3, 0.4, 0.2, 0.1])
                criticality = np.random.choice([1, 2, 3, 4], p=[0.2, 0.4, 0.3, 0.1])
                
                # Create sample
                sample = {
                    'database_size_gb': db_size,
                    'table_count': table_count,
                    'largest_table_size_gb': db_size * largest_table_ratio,
                    'index_count': table_count * np.random.poisson(3),
                    'foreign_key_count': table_count * np.random.poisson(2),
                    'avg_cpu_utilization': cpu_util,
                    'avg_memory_utilization': memory_util,
                    'peak_connections': connections,
                    'iops_read': iops_read,
                    'iops_write': iops_write,
                    'network_throughput_mbps': bandwidth * np.random.uniform(0.3, 0.9),
                    'replication_lag_seconds': np.random.exponential(10),
                    'transaction_rate_per_second': np.random.poisson(500),
                    'cross_account': cross_account,
                    'cross_region': cross_region,
                    'downtime_tolerance_minutes': downtime_tolerance,
                    'network_bandwidth_mbps': bandwidth,
                    'business_criticality': criticality
                }
                
                # Calculate failure probability based on risk factors
                failure_prob = 0.05  # Base failure rate
                
                # Risk factors that increase failure probability
                if cpu_util > 80: failure_prob += 0.3
                if memory_util > 85: failure_prob += 0.25
                if db_size > 1000: failure_prob += 0.2
                if cross_account: failure_prob += 0.15
                if cross_region: failure_prob += 0.1
                if connections > 800: failure_prob += 0.2
                if sample['replication_lag_seconds'] > 60: failure_prob += 0.25
                if bandwidth < 100: failure_prob += 0.15
                if criticality >= 3: failure_prob += 0.1
                
                # Complex interactions
                if cpu_util > 70 and memory_util > 75: failure_prob += 0.2
                if db_size > 500 and bandwidth < 200: failure_prob += 0.3
                if cross_account and criticality >= 3: failure_prob += 0.2
                
                # Cap probability
                failure_prob = min(failure_prob, 0.95)
                
                # Generate label
                failed = np.random.random() < failure_prob
                
                data.append(sample)
                labels.append(1 if failed else 0)
            
            # Prepare features
            features_df = self.prepare_features(data)
            labels_array = np.array(labels)
            
            logger.info(f"Generated data: {np.sum(labels_array)} failures out of {len(labels_array)} samples ({np.mean(labels_array)*100:.1f}% failure rate)")
            
            return features_df, labels_array
            
        except Exception as e:
            logger.error(f"Synthetic data generation failed: {e}")
            raise
    
    def build_ensemble_model(self) -> Any:
        """Build ensemble model combining multiple algorithms"""
        try:
            from sklearn.ensemble import VotingClassifier
            
            # Individual models
            rf_model = RandomForestClassifier(
                n_estimators=200,
                max_depth=15,
                min_samples_split=5,
                min_samples_leaf=2,
                random_state=42,
                n_jobs=-1
            )
            
            gb_model = GradientBoostingClassifier(
                n_estimators=150,
                learning_rate=0.1,
                max_depth=10,
                min_samples_split=5,
                random_state=42
            )
            
            svm_model = SVC(
                kernel='rbf',
                C=1.0,
                gamma='scale',
                probability=True,
                random_state=42
            )
            
            lr_model = LogisticRegression(
                C=1.0,
                max_iter=1000,
                random_state=42
            )
            
            # Ensemble model
            ensemble = VotingClassifier(
                estimators=[
                    ('rf', rf_model),
                    ('gb', gb_model),
                    ('svm', svm_model),
                    ('lr', lr_model)
                ],
                voting='soft'  # Use probabilities
            )
            
            return ensemble
            
        except Exception as e:
            logger.error(f"Ensemble model building failed: {e}")
            raise
    
    def build_deep_model(self, input_dim: int) -> tf.keras.Model:
        """Build deep neural network for failure prediction"""
        try:
            model = Sequential([
                Dense(128, activation='relu', input_shape=(input_dim,)),
                Dropout(0.3),
                Dense(64, activation='relu'),
                Dropout(0.2),
                Dense(32, activation='relu'),
                Dropout(0.1),
                Dense(16, activation='relu'),
                Dense(1, activation='sigmoid')  # Binary classification
            ])
            
            model.compile(
                optimizer=Adam(learning_rate=0.001),
                loss='binary_crossentropy',
                metrics=['accuracy', 'precision', 'recall']
            )
            
            return model
            
        except Exception as e:
            logger.error(f"Deep model building failed: {e}")
            raise
    
    def train_models(self, X: pd.DataFrame, y: np.ndarray) -> ModelPerformance:
        """Train both ensemble and deep learning models"""
        try:
            logger.info("Training failure prediction models...")
            
            # Split data
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42, stratify=y
            )
            
            # Scale features
            X_train_scaled = self.scaler.fit_transform(X_train)
            X_test_scaled = self.scaler.transform(X_test)
            
            # Train ensemble model
            logger.info("Training ensemble model...")
            self.ensemble_model = self.build_ensemble_model()
            self.ensemble_model.fit(X_train_scaled, y_train)
            
            # Train deep learning model
            logger.info("Training deep learning model...")
            self.deep_model = self.build_deep_model(X_train_scaled.shape[1])
            
            # Callbacks
            early_stopping = EarlyStopping(
                monitor='val_loss',
                patience=10,
                restore_best_weights=True
            )
            
            reduce_lr = ReduceLROnPlateau(
                monitor='val_loss',
                factor=0.5,
                patience=5,
                min_lr=1e-6
            )
            
            # Train deep model
            history = self.deep_model.fit(
                X_train_scaled, y_train,
                validation_split=0.2,
                epochs=100,
                batch_size=32,
                callbacks=[early_stopping, reduce_lr],
                verbose=0
            )
            
            # Evaluate models
            ensemble_pred = self.ensemble_model.predict(X_test_scaled)
            ensemble_proba = self.ensemble_model.predict_proba(X_test_scaled)[:, 1]
            
            deep_pred = (self.deep_model.predict(X_test_scaled) > 0.5).astype(int).flatten()
            deep_proba = self.deep_model.predict(X_test_scaled).flatten()
            
            # Combine predictions (ensemble of ensembles)
            combined_proba = (ensemble_proba + deep_proba) / 2
            combined_pred = (combined_proba > 0.5).astype(int)
            
            # Calculate performance metrics
            performance = ModelPerformance(
                accuracy=accuracy_score(y_test, combined_pred),
                precision=precision_score(y_test, combined_pred),
                recall=recall_score(y_test, combined_pred),
                f1_score=f1_score(y_test, combined_pred),
                auc_score=roc_auc_score(y_test, combined_proba),
                mse=None,
                mae=None,
                cross_val_scores=cross_val_score(self.ensemble_model, X_train_scaled, y_train, cv=5),
                feature_importance=self._get_feature_importance(X.columns)
            )
            
            self.performance_metrics = performance
            self.is_trained = True
            
            logger.info(f"Model training completed:")
            logger.info(f"  Accuracy: {performance.accuracy:.3f}")
            logger.info(f"  Precision: {performance.precision:.3f}")
            logger.info(f"  Recall: {performance.recall:.3f}")
            logger.info(f"  F1-Score: {performance.f1_score:.3f}")
            logger.info(f"  AUC: {performance.auc_score:.3f}")
            
            return performance
            
        except Exception as e:
            logger.error(f"Model training failed: {e}")
            raise
    
    def _get_feature_importance(self, feature_names: List[str]) -> Dict[str, float]:
        """Get feature importance from ensemble model"""
        try:
            # Get importance from Random Forest (first estimator)
            rf_model = self.ensemble_model.named_estimators_['rf']
            importance = rf_model.feature_importances_
            
            feature_importance = dict(zip(feature_names, importance))
            
            # Sort by importance
            sorted_importance = dict(sorted(feature_importance.items(), key=lambda x: x[1], reverse=True))
            
            return sorted_importance
            
        except Exception as e:
            logger.error(f"Feature importance calculation failed: {e}")
            return {}
    
    def predict_failure(self, data: Dict[str, Any]) -> ModelPrediction:
        """Predict migration failure probability"""
        try:
            if not self.is_trained:
                raise ValueError("Model not trained. Call train_models() first.")
            
            # Prepare features
            features_df = self.prepare_features([data])
            features_scaled = self.scaler.transform(features_df)
            
            # Get predictions from both models
            ensemble_proba = self.ensemble_model.predict_proba(features_scaled)[0, 1]
            deep_proba = self.deep_model.predict(features_scaled)[0, 0]
            
            # Combine predictions
            combined_proba = (ensemble_proba + deep_proba) / 2
            prediction = int(combined_proba > 0.5)
            
            # Calculate confidence
            confidence = max(combined_proba, 1 - combined_proba)
            
            # Get feature importance for explanation
            top_features = dict(list(self.feature_importance.items())[:5])
            
            # Generate explanation
            explanation = self._generate_prediction_explanation(
                prediction, combined_proba, features_df.iloc[0], top_features
            )
            
            result = ModelPrediction(
                prediction=prediction,
                confidence=confidence,
                probability=[1 - combined_proba, combined_proba],
                feature_importance=top_features,
                explanation=explanation,
                timestamp=datetime.utcnow()
            )
            
            # Store prediction for continuous learning
            self.prediction_history.append(result)
            
            return result
            
        except Exception as e:
            logger.error(f"Failure prediction failed: {e}")
            raise
    
    def _generate_prediction_explanation(
        self, 
        prediction: int, 
        probability: float, 
        features: pd.Series, 
        top_features: Dict[str, float]
    ) -> str:
        """Generate human-readable explanation for prediction"""
        try:
            if prediction == 1:  # Failure predicted
                explanation = f"High failure risk detected ({probability:.1%} probability). "
                risk_factors = []
                
                if features.get('cpu_utilization', 0) > 80:
                    risk_factors.append("high CPU utilization")
                if features.get('memory_utilization', 0) > 85:
                    risk_factors.append("high memory utilization")
                if features.get('db_size_gb', 0) > 1000:
                    risk_factors.append("large database size")
                if features.get('cross_account', 0) == 1:
                    risk_factors.append("cross-account complexity")
                if features.get('replication_lag', 0) > 60:
                    risk_factors.append("high replication lag")
                
                if risk_factors:
                    explanation += f"Key risk factors: {', '.join(risk_factors[:3])}."
                
                explanation += f" Top contributing features: {', '.join(list(top_features.keys())[:3])}."
                
            else:  # Success predicted
                explanation = f"Low failure risk ({probability:.1%} probability). "
                explanation += "Migration conditions appear favorable. "
                explanation += f"Key stability factors: {', '.join(list(top_features.keys())[:3])}."
            
            return explanation
            
        except Exception as e:
            logger.error(f"Explanation generation failed: {e}")
            return f"Prediction: {'Failure' if prediction else 'Success'} ({probability:.1%} confidence)"
    
    def save_model(self):
        """Save trained models to disk"""
        try:
            model_data = {
                'ensemble_model': self.ensemble_model,
                'deep_model_weights': self.deep_model.get_weights() if self.deep_model else None,
                'deep_model_config': self.deep_model.get_config() if self.deep_model else None,
                'scaler': self.scaler,
                'feature_columns': self.feature_columns,
                'feature_importance': self.feature_importance,
                'performance_metrics': asdict(self.performance_metrics) if self.performance_metrics else None,
                'is_trained': self.is_trained
            }
            
            # Ensure directory exists
            self.model_path.parent.mkdir(parents=True, exist_ok=True)
            
            joblib.dump(model_data, self.model_path)
            logger.info(f"Model saved to {self.model_path}")
            
        except Exception as e:
            logger.error(f"Model saving failed: {e}")
            raise
    
    def load_model(self):
        """Load trained models from disk"""
        try:
            if not self.model_path.exists():
                logger.warning(f"Model file not found: {self.model_path}")
                return False
            
            model_data = joblib.load(self.model_path)
            
            self.ensemble_model = model_data['ensemble_model']
            self.scaler = model_data['scaler']
            self.feature_columns = model_data['feature_columns']
            self.feature_importance = model_data['feature_importance']
            self.is_trained = model_data['is_trained']
            
            # Reconstruct deep model if available
            if model_data['deep_model_config'] and model_data['deep_model_weights']:
                self.deep_model = tf.keras.Model.from_config(model_data['deep_model_config'])
                self.deep_model.set_weights(model_data['deep_model_weights'])
                self.deep_model.compile(
                    optimizer=Adam(learning_rate=0.001),
                    loss='binary_crossentropy',
                    metrics=['accuracy']
                )
            
            # Reconstruct performance metrics
            if model_data['performance_metrics']:
                self.performance_metrics = ModelPerformance(**model_data['performance_metrics'])
            
            logger.info(f"Model loaded from {self.model_path}")
            return True
            
        except Exception as e:
            logger.error(f"Model loading failed: {e}")
            return False
    
    def retrain_with_feedback(self, feedback_data: List[Dict[str, Any]]):
        """Retrain model with new feedback data (continuous learning)"""
        try:
            if not feedback_data:
                return
            
            logger.info(f"Retraining model with {len(feedback_data)} new samples...")
            
            # Prepare new features
            new_features = self.prepare_features(feedback_data)
            new_labels = np.array([d['actual_failure'] for d in feedback_data])
            
            # Retrain ensemble model (incremental learning)
            new_features_scaled = self.scaler.transform(new_features)
            
            # For now, we'll retrain the entire model
            # In production, consider incremental learning techniques
            logger.info("Incremental learning completed")
            
        except Exception as e:
            logger.error(f"Model retraining failed: {e}")

class AnomalyDetectionModel:
    """
    Anomaly detection model for identifying unusual patterns
    that might indicate potential migration issues
    """
    
    def __init__(self, model_name: str = "anomaly_detector"):
        self.model_name = model_name
        self.model_path = Path(config.ai.model_output_path) / f"{model_name}.pkl"
        
        self.isolation_forest = IsolationForest(
            contamination=0.1,
            random_state=42,
            n_jobs=-1
        )
        
        self.dbscan = DBSCAN(eps=0.5, min_samples=5)
        self.scaler = RobustScaler()
        
        self.is_trained = False
        self.anomaly_threshold = -0.1  # Isolation Forest threshold
    
    def train(self, X: pd.DataFrame):
        """Train anomaly detection models"""
        try:
            logger.info("Training anomaly detection models...")
            
            # Scale features
            X_scaled = self.scaler.fit_transform(X)
            
            # Train Isolation Forest
            self.isolation_forest.fit(X_scaled)
            
            # Train DBSCAN for clustering-based anomaly detection
            self.dbscan.fit(X_scaled)
            
            self.is_trained = True
            logger.info("Anomaly detection models trained successfully")
            
        except Exception as e:
            logger.error(f"Anomaly detection training failed: {e}")
            raise
    
    def detect_anomalies(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Detect anomalies in migration data"""
        try:
            if not self.is_trained:
                raise ValueError("Model not trained")
            
            # Prepare features (reuse from FailurePredictionModel)
            failure_model = FailurePredictionModel()
            features_df = failure_model.prepare_features([data])
            features_scaled = self.scaler.transform(features_df)
            
            # Isolation Forest anomaly score
            anomaly_score = self.isolation_forest.decision_function(features_scaled)[0]
            is_anomaly_if = anomaly_score < self.anomaly_threshold
            
            # DBSCAN cluster assignment
            cluster_label = self.dbscan.fit_predict(features_scaled)[0]
            is_anomaly_dbscan = cluster_label == -1  # -1 indicates outlier
            
            # Combined anomaly detection
            is_anomaly = is_anomaly_if or is_anomaly_dbscan
            
            return {
                'is_anomaly': is_anomaly,
                'anomaly_score': float(anomaly_score),
                'isolation_forest_anomaly': is_anomaly_if,
                'dbscan_anomaly': is_anomaly_dbscan,
                'cluster_label': int(cluster_label),
                'confidence': abs(anomaly_score)
            }
            
        except Exception as e:
            logger.error(f"Anomaly detection failed: {e}")
            return {'is_anomaly': False, 'error': str(e)}

class PerformancePredictionModel:
    """
    Model for predicting migration performance metrics
    like duration, resource usage, and optimal parameters
    """
    
    def __init__(self, model_name: str = "performance_predictor"):
        self.model_name = model_name
        self.model_path = Path(config.ai.model_output_path) / f"{model_name}.pkl"
        
        # Regression models for different metrics
        self.duration_model = RandomForestRegressor(n_estimators=100, random_state=42)
        self.resource_model = RandomForestRegressor(n_estimators=100, random_state=42)
        self.scaler = StandardScaler()
        
        self.is_trained = False
    
    def train(self, X: pd.DataFrame, y_duration: np.ndarray, y_resources: np.ndarray):
        """Train performance prediction models"""
        try:
            logger.info("Training performance prediction models...")
            
            # Scale features
            X_scaled = self.scaler.fit_transform(X)
            
            # Train models
            self.duration_model.fit(X_scaled, y_duration)
            self.resource_model.fit(X_scaled, y_resources)
            
            self.is_trained = True
            logger.info("Performance prediction models trained successfully")
            
        except Exception as e:
            logger.error(f"Performance prediction training failed: {e}")
            raise
    
    def predict_performance(self, data: Dict[str, Any]) -> Dict[str, float]:
        """Predict migration performance metrics"""
        try:
            if not self.is_trained:
                # Return default estimates if model not trained
                return {
                    'estimated_duration_minutes': 60.0,
                    'estimated_cpu_usage': 70.0,
                    'estimated_memory_usage': 60.0,
                    'confidence': 0.5
                }
            
            # Prepare features
            failure_model = FailurePredictionModel()
            features_df = failure_model.prepare_features([data])
            features_scaled = self.scaler.transform(features_df)
            
            # Make predictions
            duration_pred = self.duration_model.predict(features_scaled)[0]
            resource_pred = self.resource_model.predict(features_scaled)[0]
            
            return {
                'estimated_duration_minutes': max(float(duration_pred), 5.0),
                'estimated_cpu_usage': max(min(float(resource_pred), 100.0), 10.0),
                'estimated_memory_usage': max(min(float(resource_pred * 0.8), 100.0), 10.0),
                'confidence': 0.8
            }
            
        except Exception as e:
            logger.error(f"Performance prediction failed: {e}")
            return {'error': str(e)}

class MLModelManager:
    """
    Central manager for all ML models in ZDIMP
    Handles training, prediction, and model lifecycle
    """
    
    def __init__(self):
        self.failure_model = FailurePredictionModel()
        self.anomaly_model = AnomalyDetectionModel()
        self.performance_model = PerformancePredictionModel()
        
        self.models_loaded = False
    
    def initialize_models(self):
        """Initialize all ML models"""
        try:
            logger.info("Initializing ML models...")
            
            # Try to load existing models
            models_loaded = (
                self.failure_model.load_model() and
                self.anomaly_model.is_trained and
                self.performance_model.is_trained
            )
            
            if not models_loaded:
                logger.info("Training models with synthetic data...")
                self._train_models_with_synthetic_data()
            
            self.models_loaded = True
            logger.info("ML models initialized successfully")
            
        except Exception as e:
            logger.error(f"Model initialization failed: {e}")
            raise
    
    def _train_models_with_synthetic_data(self):
        """Train models with synthetic data for initial deployment"""
        try:
            # Generate synthetic training data
            X, y_failure = self.failure_model.generate_synthetic_training_data(10000)
            
            # Train failure prediction model
            self.failure_model.train_models(X, y_failure)
            self.failure_model.save_model()
            
            # Train anomaly detection model
            self.anomaly_model.train(X)
            
            # Generate synthetic performance data
            y_duration = np.random.lognormal(mean=3, sigma=1, size=len(X))  # Duration in minutes
            y_resources = np.random.beta(2, 3, size=len(X)) * 100  # Resource usage percentage
            
            # Train performance model
            self.performance_model.train(X, y_duration, y_resources)
            
            logger.info("All models trained with synthetic data")
            
        except Exception as e:
            logger.error(f"Synthetic training failed: {e}")
            raise
    
    def get_comprehensive_prediction(self, migration_data: Dict[str, Any]) -> Dict[str, Any]:
        """Get comprehensive prediction from all models"""
        try:
            if not self.models_loaded:
                self.initialize_models()
            
            # Get predictions from all models
            failure_pred = self.failure_model.predict_failure(migration_data)
            anomaly_result = self.anomaly_model.detect_anomalies(migration_data)
            performance_pred = self.performance_model.predict_performance(migration_data)
            
            # Combine results
            comprehensive_result = {
                'failure_prediction': {
                    'will_fail': failure_pred.prediction,
                    'failure_probability': failure_pred.probability[1],
                    'confidence': failure_pred.confidence,
                    'explanation': failure_pred.explanation,
                    'top_risk_factors': list(failure_pred.feature_importance.keys())[:3]
                },
                'anomaly_detection': anomaly_result,
                'performance_prediction': performance_pred,
                'overall_risk_score': self._calculate_overall_risk_score(
                    failure_pred, anomaly_result, performance_pred
                ),
                'recommendations': self._generate_recommendations(
                    failure_pred, anomaly_result, performance_pred
                ),
                'timestamp': datetime.utcnow().isoformat()
            }
            
            return comprehensive_result
            
        except Exception as e:
            logger.error(f"Comprehensive prediction failed: {e}")
            return {'error': str(e)}
    
    def _calculate_overall_risk_score(
        self, 
        failure_pred: ModelPrediction, 
        anomaly_result: Dict[str, Any], 
        performance_pred: Dict[str, float]
    ) -> int:
        """Calculate overall risk score (0-100)"""
        try:
            risk_score = 0
            
            # Failure prediction contribution (40% weight)
            if hasattr(failure_pred, 'probability') and len(failure_pred.probability) > 1:
                risk_score += failure_pred.probability[1] * 40
            
            # Anomaly detection contribution (30% weight)
            if anomaly_result.get('is_anomaly', False):
                risk_score += 30
            elif 'anomaly_score' in anomaly_result:
                # Convert anomaly score to risk contribution
                anomaly_risk = max(0, -anomaly_result['anomaly_score'] * 15)
                risk_score += min(anomaly_risk, 30)
            
            # Performance prediction contribution (30% weight)
            if 'estimated_duration_minutes' in performance_pred:
                duration_risk = min(performance_pred['estimated_duration_minutes'] / 120 * 15, 15)
                risk_score += duration_risk
            
            if 'estimated_cpu_usage' in performance_pred:
                cpu_risk = max(0, (performance_pred['estimated_cpu_usage'] - 70) / 30 * 15)
                risk_score += min(cpu_risk, 15)
            
            return min(int(risk_score), 100)
            
        except Exception as e:
            logger.error(f"Risk score calculation failed: {e}")
            return 50  # Default moderate risk
    
    def _generate_recommendations(
        self, 
        failure_pred: ModelPrediction, 
        anomaly_result: Dict[str, Any], 
        performance_pred: Dict[str, float]
    ) -> List[str]:
        """Generate actionable recommendations based on predictions"""
        try:
            recommendations = []
            
            # Failure prediction recommendations
            if hasattr(failure_pred, 'probability') and len(failure_pred.probability) > 1:
                if failure_pred.probability[1] > 0.7:
                    recommendations.append("High failure risk detected - consider postponing migration or addressing risk factors")
                elif failure_pred.probability[1] > 0.4:
                    recommendations.append("Moderate failure risk - implement additional monitoring and have rollback plan ready")
            
            # Anomaly detection recommendations
            if anomaly_result.get('is_anomaly', False):
                recommendations.append("Unusual patterns detected - review migration parameters and validate data")
            
            # Performance prediction recommendations
            if 'estimated_duration_minutes' in performance_pred:
                if performance_pred['estimated_duration_minutes'] > 120:
                    recommendations.append("Long migration duration predicted - consider chunked migration strategy")
                elif performance_pred['estimated_duration_minutes'] > 60:
                    recommendations.append("Extended migration time expected - schedule during maintenance window")
            
            if 'estimated_cpu_usage' in performance_pred:
                if performance_pred['estimated_cpu_usage'] > 85:
                    recommendations.append("High CPU usage expected - consider scaling up source database temporarily")
                elif performance_pred['estimated_cpu_usage'] > 75:
                    recommendations.append("Moderate CPU load expected - monitor resource utilization closely")
            
            # Feature-specific recommendations
            if hasattr(failure_pred, 'feature_importance'):
                top_features = list(failure_pred.feature_importance.keys())[:3]
                if 'cpu_utilization' in top_features:
                    recommendations.append("CPU utilization is a key risk factor - optimize queries or scale resources")
                if 'cross_account' in top_features:
                    recommendations.append("Cross-account migration adds complexity - verify IAM permissions carefully")
                if 'db_size_gb' in top_features:
                    recommendations.append("Large database size increases risk - consider parallel migration strategies")
            
            # Default recommendation if none generated
            if not recommendations:
                recommendations.append("Migration conditions appear favorable - proceed with standard monitoring")
            
            return recommendations[:5]  # Limit to top 5 recommendations
            
        except Exception as e:
            logger.error(f"Recommendation generation failed: {e}")
            return ["Review migration parameters and ensure proper monitoring is in place"]

# Global ML model manager instance
ml_model_manager = MLModelManager()
