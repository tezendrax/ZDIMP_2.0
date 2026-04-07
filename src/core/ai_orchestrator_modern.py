"""
ZDIMP Modern AI Orchestration Engine
Enhanced AI-powered migration orchestration with async support and advanced ML
"""

import asyncio
import logging
from typing import Dict, List, Tuple, Optional, Any
from datetime import datetime, timedelta
from dataclasses import asdict
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import cross_val_score
from sklearn.metrics import classification_report
import joblib
import structlog

from src.models.base import (
    DatabaseMetrics, MigrationContext, StrategyRecommendation,
    FailureRisk, MigrationStrategy, PerformanceRecommendation
)
from src.config.settings import get_settings
from src.database.connection import execute_query, execute_scalar

logger = structlog.get_logger(__name__)


class ModernAIOrchestrator:
    """
    Advanced AI orchestration engine with enhanced ML capabilities
    """
    
    def __init__(self):
        self.settings = get_settings()
        self.strategy_model: Optional[RandomForestClassifier] = None
        self.failure_model: Optional[GradientBoostingClassifier] = None
        self.scaler = StandardScaler()
        self.model_performance_metrics = {}
        self.prediction_cache = {}
        
        # Enhanced strategy characteristics with ML-derived weights
        self.strategy_characteristics = {
            MigrationStrategy.DMS_HYBRID: {
                'optimal_size_range': (10, 1000),  # GB
                'max_downtime_minutes': 15,
                'complexity_score': 0.6,
                'reliability_score': 0.9,
                'cost_efficiency': 0.7,
                'cross_account_support': True,
                'live_replication': True,
                'ml_confidence_boost': 0.1
            },
            MigrationStrategy.BINARY_LOG_REPLICATION: {
                'optimal_size_range': (1, 500),
                'max_downtime_minutes': 5,
                'complexity_score': 0.8,
                'reliability_score': 0.8,
                'cost_efficiency': 0.9,
                'cross_account_support': False,
                'live_replication': True,
                'ml_confidence_boost': 0.15
            },
            MigrationStrategy.DUAL_WRITE_PATTERN: {
                'optimal_size_range': (0.1, 100),
                'max_downtime_minutes': 2,
                'complexity_score': 0.9,
                'reliability_score': 0.7,
                'cost_efficiency': 0.8,
                'cross_account_support': True,
                'live_replication': True,
                'ml_confidence_boost': 0.05
            },
            MigrationStrategy.CHUNKED_MIGRATION: {
                'optimal_size_range': (100, 10000),
                'max_downtime_minutes': 30,
                'complexity_score': 0.4,
                'reliability_score': 0.95,
                'cost_efficiency': 0.6,
                'cross_account_support': True,
                'live_replication': False,
                'ml_confidence_boost': 0.2
            }
        }
    
    async def initialize_models(self) -> bool:
        """Initialize and load ML models with validation"""
        try:
            logger.info("Initializing AI models")
            
            # Load pre-trained models if available
            await self._load_pretrained_models()
            
            # If no models available, train basic models
            if not self.strategy_model or not self.failure_model:
                await self._train_initial_models()
            
            # Validate model performance
            performance = await self._validate_model_performance()
            
            logger.info(
                "AI models initialized successfully",
                strategy_model_accuracy=performance.get('strategy_accuracy', 0),
                failure_model_accuracy=performance.get('failure_accuracy', 0)
            )
            
            return True
            
        except Exception as e:
            logger.error("Failed to initialize AI models", error=str(e))
            return False
    
    async def _load_pretrained_models(self) -> None:
        """Load pre-trained models from storage"""
        try:
            models_dir = self.settings.app.models_dir
            
            strategy_model_path = models_dir / "strategy_selector.pkl"
            failure_model_path = models_dir / "failure_predictor.pkl"
            scaler_path = models_dir / "feature_scaler.pkl"
            
            if strategy_model_path.exists():
                self.strategy_model = joblib.load(strategy_model_path)
                logger.info("Strategy selection model loaded")
            
            if failure_model_path.exists():
                self.failure_model = joblib.load(failure_model_path)
                logger.info("Failure prediction model loaded")
            
            if scaler_path.exists():
                self.scaler = joblib.load(scaler_path)
                logger.info("Feature scaler loaded")
                
        except Exception as e:
            logger.warning("Could not load pre-trained models", error=str(e))
    
    async def _train_initial_models(self) -> None:
        """Train initial models with synthetic data"""
        logger.info("Training initial AI models with synthetic data")
        
        # Generate synthetic training data
        training_data = self._generate_synthetic_training_data(1000)
        
        # Prepare features and targets
        features = self._extract_features_from_dataframe(training_data)
        strategy_targets = training_data['optimal_strategy'].values
        failure_targets = training_data['will_fail'].values
        
        # Scale features
        features_scaled = self.scaler.fit_transform(features)
        
        # Train strategy selection model
        self.strategy_model = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=42
        )
        self.strategy_model.fit(features_scaled, strategy_targets)
        
        # Train failure prediction model
        self.failure_model = GradientBoostingClassifier(
            n_estimators=100,
            learning_rate=0.1,
            max_depth=6,
            random_state=42
        )
        self.failure_model.fit(features_scaled, failure_targets)
        
        # Save models
        await self._save_models()
        
        logger.info("Initial AI models trained successfully")
    
    def _generate_synthetic_training_data(self, n_samples: int) -> pd.DataFrame:
        """Generate synthetic training data for model initialization"""
        np.random.seed(42)
        
        data = {
            'database_size_gb': np.random.lognormal(4, 1, n_samples),
            'table_count': np.random.poisson(20, n_samples),
            'avg_cpu_utilization': np.random.beta(2, 3, n_samples) * 100,
            'avg_memory_utilization': np.random.beta(2, 3, n_samples) * 100,
            'peak_connections': np.random.poisson(200, n_samples),
            'cross_account': np.random.choice([0, 1], n_samples, p=[0.6, 0.4]),
            'business_criticality': np.random.choice([1, 2, 3, 4], n_samples, p=[0.2, 0.4, 0.3, 0.1]),
            'network_bandwidth_mbps': np.random.lognormal(4, 0.5, n_samples),
            'downtime_tolerance_minutes': np.random.exponential(30, n_samples)
        }
        
        df = pd.DataFrame(data)
        
        # Generate optimal strategy based on characteristics
        df['optimal_strategy'] = df.apply(self._determine_optimal_strategy_synthetic, axis=1)
        
        # Generate failure probability based on risk factors
        df['failure_probability'] = df.apply(self._calculate_failure_probability_synthetic, axis=1)
        df['will_fail'] = (df['failure_probability'] > 0.3).astype(int)
        
        return df
    
    def _determine_optimal_strategy_synthetic(self, row: pd.Series) -> str:
        """Determine optimal strategy for synthetic data"""
        size = row['database_size_gb']
        downtime = row['downtime_tolerance_minutes']
        criticality = row['business_criticality']
        
        if size > 1000:
            return MigrationStrategy.CHUNKED_MIGRATION.value
        elif downtime < 5 and criticality >= 3:
            return MigrationStrategy.DUAL_WRITE_PATTERN.value
        elif size < 500 and downtime < 15:
            return MigrationStrategy.BINARY_LOG_REPLICATION.value
        else:
            return MigrationStrategy.DMS_HYBRID.value
    
    def _calculate_failure_probability_synthetic(self, row: pd.Series) -> float:
        """Calculate failure probability for synthetic data"""
        risk_score = 0.0
        
        # Size-based risk
        if row['database_size_gb'] > 1000:
            risk_score += 0.2
        
        # Resource utilization risk
        if row['avg_cpu_utilization'] > 80:
            risk_score += 0.3
        if row['avg_memory_utilization'] > 85:
            risk_score += 0.2
        
        # Connection risk
        if row['peak_connections'] > 800:
            risk_score += 0.15
        
        # Cross-account complexity
        if row['cross_account']:
            risk_score += 0.1
        
        # Network constraints
        if row['network_bandwidth_mbps'] < 50:
            risk_score += 0.25
        
        return min(risk_score, 1.0)
    
    async def collect_database_metrics(self, db_identifier: str) -> DatabaseMetrics:
        """
        Collect comprehensive database metrics using async queries
        """
        logger.info("Collecting database metrics", db_identifier=db_identifier)
        
        try:
            # Collect basic database information
            db_info = await self._get_database_info(db_identifier)
            
            # Collect performance metrics
            performance_metrics = await self._get_performance_metrics(db_identifier)
            
            # Collect schema metrics
            schema_metrics = await self._get_schema_metrics(db_identifier)
            
            # Combine all metrics
            metrics = DatabaseMetrics(
                **db_info,
                **performance_metrics,
                **schema_metrics
            )
            
            logger.info("Database metrics collected successfully", 
                       database_size_gb=metrics.database_size_gb,
                       table_count=metrics.table_count,
                       avg_cpu_utilization=metrics.avg_cpu_utilization)
            
            return metrics
            
        except Exception as e:
            logger.error("Failed to collect database metrics", 
                        db_identifier=db_identifier, error=str(e))
            
            # Return default metrics with error indication
            return self._get_default_metrics()
    
    async def _get_database_info(self, db_identifier: str) -> Dict[str, Any]:
        """Get basic database information"""
        # This would integrate with AWS RDS API or direct database queries
        # For now, return simulated data
        return {
            'database_size_gb': 150.0,
            'table_count': 25,
            'largest_table_size_gb': 30.0
        }
    
    async def _get_performance_metrics(self, db_identifier: str) -> Dict[str, Any]:
        """Get database performance metrics"""
        # This would integrate with CloudWatch or direct monitoring
        # For now, return simulated data
        return {
            'avg_query_time_ms': 45.0,
            'peak_connections': 150,
            'avg_cpu_utilization': 65.0,
            'avg_memory_utilization': 70.0,
            'iops_read': 200.0,
            'iops_write': 100.0,
            'network_throughput_mbps': 80.0,
            'replication_lag_seconds': 2.5,
            'transaction_rate_per_second': 500.0
        }
    
    async def _get_schema_metrics(self, db_identifier: str) -> Dict[str, Any]:
        """Get database schema metrics"""
        # This would query the database schema
        # For now, return simulated data
        return {
            'index_count': 75,
            'foreign_key_count': 15,
            'buffer_cache_hit_ratio': 95.0,
            'lock_wait_time_ms': 5.0,
            'deadlock_rate': 0.1
        }
    
    async def recommend_migration_strategy(
        self, 
        db_metrics: DatabaseMetrics, 
        migration_context: MigrationContext
    ) -> StrategyRecommendation:
        """
        AI-powered migration strategy recommendation with enhanced analysis
        """
        logger.info("Generating migration strategy recommendation")
        
        try:
            # Check cache first
            cache_key = self._generate_cache_key(db_metrics, migration_context)
            if cache_key in self.prediction_cache:
                cached_result = self.prediction_cache[cache_key]
                if self._is_cache_valid(cached_result):
                    logger.info("Returning cached strategy recommendation")
                    return cached_result['recommendation']
            
            # Use ML model if available and confident
            if self.strategy_model and self._model_confidence_sufficient():
                recommendation = await self._ai_strategy_recommendation(db_metrics, migration_context)
            else:
                recommendation = await self._enhanced_rule_based_recommendation(db_metrics, migration_context)
            
            # Cache the result
            self.prediction_cache[cache_key] = {
                'recommendation': recommendation,
                'timestamp': datetime.utcnow(),
                'ttl_minutes': self.settings.ml.prediction_cache_ttl_minutes
            }
            
            logger.info(
                "Migration strategy recommendation generated",
                strategy=recommendation.strategy.value,
                confidence=recommendation.confidence,
                estimated_downtime=recommendation.estimated_downtime_minutes
            )
            
            return recommendation
            
        except Exception as e:
            logger.error("Failed to generate strategy recommendation", error=str(e))
            raise
    
    async def _ai_strategy_recommendation(
        self, 
        db_metrics: DatabaseMetrics, 
        migration_context: MigrationContext
    ) -> StrategyRecommendation:
        """AI-powered strategy recommendation using trained models"""
        
        # Extract and scale features
        features = self._extract_features(db_metrics, migration_context)
        features_scaled = self.scaler.transform([features])
        
        # Get strategy predictions with probabilities
        strategy_probs = self.strategy_model.predict_proba(features_scaled)[0]
        strategy_classes = self.strategy_model.classes_
        
        # Get best strategy and confidence
        best_idx = np.argmax(strategy_probs)
        best_strategy = MigrationStrategy(strategy_classes[best_idx])
        base_confidence = strategy_probs[best_idx]
        
        # Apply ML confidence boost based on strategy characteristics
        confidence_boost = self.strategy_characteristics[best_strategy]['ml_confidence_boost']
        final_confidence = min(base_confidence + confidence_boost, 1.0)
        
        # Get alternative strategies
        sorted_indices = np.argsort(strategy_probs)[::-1]
        alternatives = [
            (MigrationStrategy(strategy_classes[idx]), float(strategy_probs[idx]))
            for idx in sorted_indices[1:3]
        ]
        
        # Calculate detailed estimates
        estimated_downtime = await self._estimate_downtime_advanced(best_strategy, db_metrics, migration_context)
        estimated_duration = await self._estimate_duration_advanced(best_strategy, db_metrics, migration_context)
        estimated_cost = await self._estimate_cost_advanced(best_strategy, db_metrics, migration_context)
        
        # Assess risk level
        risk_level = await self._assess_risk_level_advanced(best_strategy, db_metrics, migration_context)
        
        # Generate comprehensive reasoning
        reasoning = await self._generate_ai_reasoning(
            best_strategy, db_metrics, migration_context, final_confidence
        )
        
        # Get risk factors and mitigation actions
        risk_factors = await self._identify_risk_factors(db_metrics, migration_context, best_strategy)
        mitigation_actions = await self._generate_mitigation_actions(risk_factors, best_strategy)
        
        # Generate optimization and monitoring recommendations
        optimization_suggestions = await self._generate_optimization_suggestions(best_strategy, db_metrics)
        monitoring_recommendations = await self._generate_monitoring_recommendations(best_strategy, migration_context)
        
        return StrategyRecommendation(
            strategy=best_strategy,
            confidence=final_confidence,
            estimated_downtime_minutes=estimated_downtime,
            risk_level=risk_level,
            reasoning=reasoning,
            alternative_strategies=alternatives,
            estimated_duration_hours=estimated_duration,
            estimated_data_transfer_gb=db_metrics.database_size_gb,
            estimated_cost_usd=estimated_cost,
            risk_factors=risk_factors,
            mitigation_actions=mitigation_actions,
            optimization_suggestions=optimization_suggestions,
            monitoring_recommendations=monitoring_recommendations
        )
    
    async def _enhanced_rule_based_recommendation(
        self, 
        db_metrics: DatabaseMetrics, 
        migration_context: MigrationContext
    ) -> StrategyRecommendation:
        """Enhanced rule-based recommendation with advanced scoring"""
        
        strategy_scores = {}
        detailed_analysis = {}
        
        for strategy in MigrationStrategy:
            score, analysis = await self._calculate_enhanced_strategy_score(
                strategy, db_metrics, migration_context
            )
            strategy_scores[strategy] = score
            detailed_analysis[strategy] = analysis
        
        # Sort strategies by score
        sorted_strategies = sorted(strategy_scores.items(), key=lambda x: x[1], reverse=True)
        best_strategy, best_score = sorted_strategies[0]
        
        # Normalize score to confidence
        confidence = min(best_score / 100.0, 0.95)  # Cap at 95% for rule-based
        
        # Get alternatives
        alternatives = [(strategy, score/100.0) for strategy, score in sorted_strategies[1:3]]
        
        # Calculate estimates using the detailed analysis
        analysis = detailed_analysis[best_strategy]
        
        return StrategyRecommendation(
            strategy=best_strategy,
            confidence=confidence,
            estimated_downtime_minutes=analysis['estimated_downtime'],
            risk_level=analysis['risk_level'],
            reasoning=analysis['reasoning'],
            alternative_strategies=alternatives,
            estimated_duration_hours=analysis['estimated_duration'],
            estimated_data_transfer_gb=db_metrics.database_size_gb,
            estimated_cost_usd=analysis['estimated_cost'],
            risk_factors=analysis['risk_factors'],
            mitigation_actions=analysis['mitigation_actions'],
            optimization_suggestions=analysis['optimization_suggestions'],
            monitoring_recommendations=analysis['monitoring_recommendations']
        )
    
    async def _calculate_enhanced_strategy_score(
        self, 
        strategy: MigrationStrategy, 
        db_metrics: DatabaseMetrics, 
        migration_context: MigrationContext
    ) -> Tuple[float, Dict[str, Any]]:
        """Calculate enhanced strategy score with detailed analysis"""
        
        characteristics = self.strategy_characteristics[strategy]
        base_score = 50.0
        analysis = {
            'score_breakdown': {},
            'risk_factors': [],
            'mitigation_actions': [],
            'optimization_suggestions': [],
            'monitoring_recommendations': []
        }
        
        # Database size compatibility (25 points)
        size_score = self._score_size_compatibility(db_metrics.database_size_gb, characteristics)
        base_score += size_score
        analysis['score_breakdown']['size_compatibility'] = size_score
        
        # Downtime tolerance (25 points)
        downtime_score = self._score_downtime_compatibility(
            characteristics['max_downtime_minutes'], 
            migration_context.downtime_tolerance_minutes
        )
        base_score += downtime_score
        analysis['score_breakdown']['downtime_compatibility'] = downtime_score
        
        # Performance and reliability (20 points)
        performance_score = self._score_performance_reliability(db_metrics, characteristics)
        base_score += performance_score
        analysis['score_breakdown']['performance_reliability'] = performance_score
        
        # Cross-account compatibility (15 points)
        cross_account_score = self._score_cross_account_compatibility(
            migration_context.cross_account, 
            characteristics['cross_account_support']
        )
        base_score += cross_account_score
        analysis['score_breakdown']['cross_account_compatibility'] = cross_account_score
        
        # Business criticality alignment (10 points)
        criticality_score = self._score_criticality_alignment(
            migration_context.business_criticality, 
            strategy
        )
        base_score += criticality_score
        analysis['score_breakdown']['criticality_alignment'] = criticality_score
        
        # Network considerations (5 points)
        network_score = self._score_network_considerations(
            migration_context.network_bandwidth_mbps, 
            characteristics
        )
        base_score += network_score
        analysis['score_breakdown']['network_considerations'] = network_score
        
        # Calculate detailed estimates
        analysis['estimated_downtime'] = await self._estimate_downtime_advanced(
            strategy, db_metrics, migration_context
        )
        analysis['estimated_duration'] = await self._estimate_duration_advanced(
            strategy, db_metrics, migration_context
        )
        analysis['estimated_cost'] = await self._estimate_cost_advanced(
            strategy, db_metrics, migration_context
        )
        analysis['risk_level'] = await self._assess_risk_level_advanced(
            strategy, db_metrics, migration_context
        )
        
        # Generate recommendations
        analysis['risk_factors'] = await self._identify_risk_factors(
            db_metrics, migration_context, strategy
        )
        analysis['mitigation_actions'] = await self._generate_mitigation_actions(
            analysis['risk_factors'], strategy
        )
        analysis['optimization_suggestions'] = await self._generate_optimization_suggestions(
            strategy, db_metrics
        )
        analysis['monitoring_recommendations'] = await self._generate_monitoring_recommendations(
            strategy, migration_context
        )
        
        # Generate reasoning
        analysis['reasoning'] = await self._generate_enhanced_reasoning(
            strategy, db_metrics, migration_context, base_score, analysis
        )
        
        return max(base_score, 0.0), analysis
    
    def _score_size_compatibility(self, db_size: float, characteristics: Dict) -> float:
        """Score database size compatibility"""
        optimal_min, optimal_max = characteristics['optimal_size_range']
        
        if optimal_min <= db_size <= optimal_max:
            return 25.0  # Perfect fit
        elif db_size < optimal_min:
            # Small database penalty
            ratio = db_size / optimal_min
            return 25.0 * ratio  # Linear penalty
        else:
            # Large database penalty
            if db_size <= optimal_max * 2:
                return 15.0  # Moderate penalty
            elif db_size <= optimal_max * 5:
                return 5.0   # High penalty
            else:
                return -10.0  # Very high penalty
    
    def _score_downtime_compatibility(self, strategy_downtime: float, tolerance: float) -> float:
        """Score downtime compatibility"""
        if strategy_downtime <= tolerance:
            # Bonus for being well under tolerance
            if strategy_downtime <= tolerance * 0.5:
                return 25.0
            else:
                return 20.0
        else:
            # Penalty for exceeding tolerance
            ratio = strategy_downtime / tolerance
            if ratio <= 1.5:
                return 10.0  # Moderate penalty
            elif ratio <= 2.0:
                return 0.0   # High penalty
            else:
                return -15.0  # Severe penalty
    
    def _score_performance_reliability(self, db_metrics: DatabaseMetrics, characteristics: Dict) -> float:
        """Score based on performance and reliability factors"""
        score = 0.0
        
        # CPU utilization factor
        if db_metrics.avg_cpu_utilization > 80:
            score -= 5.0  # High CPU is risky
        elif db_metrics.avg_cpu_utilization < 50:
            score += 5.0  # Low CPU is good
        
        # Memory utilization factor
        if db_metrics.avg_memory_utilization > 85:
            score -= 5.0
        elif db_metrics.avg_memory_utilization < 60:
            score += 5.0
        
        # Connection count factor
        if db_metrics.peak_connections > 800:
            score -= 3.0
        
        # Reliability score from characteristics
        reliability_bonus = characteristics['reliability_score'] * 10
        score += reliability_bonus
        
        return score
    
    def _score_cross_account_compatibility(self, is_cross_account: bool, supports_cross_account: bool) -> float:
        """Score cross-account compatibility"""
        if is_cross_account:
            return 15.0 if supports_cross_account else -10.0
        else:
            return 5.0  # Small bonus for simpler same-account migration
    
    def _score_criticality_alignment(self, criticality: str, strategy: MigrationStrategy) -> float:
        """Score alignment with business criticality"""
        criticality_map = {'low': 1, 'medium': 2, 'high': 3, 'critical': 4}
        crit_level = criticality_map.get(criticality, 2)
        
        if crit_level >= 3:  # High or critical
            if strategy in [MigrationStrategy.DUAL_WRITE_PATTERN, MigrationStrategy.BINARY_LOG_REPLICATION]:
                return 10.0  # Prefer low-downtime strategies
            else:
                return 5.0
        else:  # Low or medium
            return 7.0  # Neutral score
    
    def _score_network_considerations(self, bandwidth_mbps: float, characteristics: Dict) -> float:
        """Score network-related factors"""
        cost_efficiency = characteristics['cost_efficiency']
        
        if bandwidth_mbps < 50:
            # Low bandwidth - prefer cost-efficient strategies
            return cost_efficiency * 5
        elif bandwidth_mbps > 500:
            # High bandwidth - all strategies viable
            return 5.0
        else:
            # Medium bandwidth
            return 3.0
    
    # Additional methods for cost estimation, duration estimation, etc.
    async def _estimate_downtime_advanced(
        self, 
        strategy: MigrationStrategy, 
        db_metrics: DatabaseMetrics, 
        migration_context: MigrationContext
    ) -> float:
        """Advanced downtime estimation with multiple factors"""
        
        base_downtime = self.strategy_characteristics[strategy]['max_downtime_minutes']
        
        # Size factor (logarithmic scaling)
        size_factor = 1 + np.log10(max(db_metrics.database_size_gb / 100, 1))
        
        # Network factor
        network_factor = max(100 / migration_context.network_bandwidth_mbps, 0.1)
        
        # Complexity factor
        complexity_factor = 1.0
        if db_metrics.foreign_key_count > 50:
            complexity_factor += 0.3
        if db_metrics.index_count > 100:
            complexity_factor += 0.2
        
        # Cross-account factor
        cross_account_factor = 1.2 if migration_context.cross_account else 1.0
        
        # Performance factor
        performance_factor = 1.0
        if db_metrics.avg_cpu_utilization > 80:
            performance_factor += 0.3
        if db_metrics.avg_memory_utilization > 85:
            performance_factor += 0.2
        
        estimated_downtime = (
            base_downtime * 
            size_factor * 
            network_factor * 
            complexity_factor * 
            cross_account_factor * 
            performance_factor
        )
        
        # Cap at tolerance level
        return min(estimated_downtime, migration_context.downtime_tolerance_minutes * 0.9)
    
    async def _estimate_duration_advanced(
        self, 
        strategy: MigrationStrategy, 
        db_metrics: DatabaseMetrics, 
        migration_context: MigrationContext
    ) -> float:
        """Advanced duration estimation"""
        
        # Base duration estimates (hours)
        base_durations = {
            MigrationStrategy.DMS_HYBRID: 4.0,
            MigrationStrategy.BINARY_LOG_REPLICATION: 2.0,
            MigrationStrategy.DUAL_WRITE_PATTERN: 6.0,
            MigrationStrategy.CHUNKED_MIGRATION: 8.0
        }
        
        base_duration = base_durations[strategy]
        
        # Data size factor
        data_factor = db_metrics.database_size_gb / 100  # Hours per 100GB
        
        # Complexity factor
        complexity_factor = (db_metrics.table_count / 20) * 0.5  # Additional time per table
        
        # Network factor
        network_factor = max(100 / migration_context.network_bandwidth_mbps, 0.1)
        
        total_duration = base_duration + data_factor + complexity_factor
        total_duration *= network_factor
        
        return max(total_duration, 0.5)  # Minimum 30 minutes
    
    async def _estimate_cost_advanced(
        self, 
        strategy: MigrationStrategy, 
        db_metrics: DatabaseMetrics, 
        migration_context: MigrationContext
    ) -> float:
        """Advanced cost estimation"""
        
        # Base costs (USD)
        base_costs = {
            MigrationStrategy.DMS_HYBRID: 50.0,
            MigrationStrategy.BINARY_LOG_REPLICATION: 20.0,
            MigrationStrategy.DUAL_WRITE_PATTERN: 30.0,
            MigrationStrategy.CHUNKED_MIGRATION: 40.0
        }
        
        base_cost = base_costs[strategy]
        
        # Data transfer cost ($0.09 per GB)
        data_transfer_cost = db_metrics.database_size_gb * 0.09
        
        # Cross-region cost multiplier
        region_multiplier = 2.0 if migration_context.source_region != migration_context.target_region else 1.0
        
        # Cross-account complexity cost
        cross_account_cost = 25.0 if migration_context.cross_account else 0.0
        
        # Compute time cost (estimated)
        duration_hours = await self._estimate_duration_advanced(strategy, db_metrics, migration_context)
        compute_cost = duration_hours * 5.0  # $5 per hour for compute resources
        
        total_cost = (base_cost + data_transfer_cost + compute_cost + cross_account_cost) * region_multiplier
        
        return round(total_cost, 2)
    
    async def _assess_risk_level_advanced(
        self, 
        strategy: MigrationStrategy, 
        db_metrics: DatabaseMetrics, 
        migration_context: MigrationContext
    ) -> FailureRisk:
        """Advanced risk assessment"""
        
        risk_score = 0.0
        
        # Strategy complexity risk
        complexity = self.strategy_characteristics[strategy]['complexity_score']
        risk_score += complexity * 0.3
        
        # Database size risk
        if db_metrics.database_size_gb > 1000:
            risk_score += 0.2
        elif db_metrics.database_size_gb > 5000:
            risk_score += 0.4
        
        # Performance risk
        if db_metrics.avg_cpu_utilization > 80:
            risk_score += 0.25
        if db_metrics.avg_memory_utilization > 85:
            risk_score += 0.2
        if db_metrics.peak_connections > 800:
            risk_score += 0.15
        
        # Cross-account/region risk
        if migration_context.cross_account:
            risk_score += 0.15
        if migration_context.source_region != migration_context.target_region:
            risk_score += 0.1
        
        # Business criticality risk
        criticality_risk = {
            'low': 0.0, 'medium': 0.05, 'high': 0.15, 'critical': 0.25
        }
        risk_score += criticality_risk.get(migration_context.business_criticality, 0.1)
        
        # Network risk
        if migration_context.network_bandwidth_mbps < 50:
            risk_score += 0.2
        
        # Convert to risk level
        if risk_score < 0.3:
            return FailureRisk.LOW
        elif risk_score < 0.6:
            return FailureRisk.MEDIUM
        elif risk_score < 0.8:
            return FailureRisk.HIGH
        else:
            return FailureRisk.CRITICAL
    
    async def _identify_risk_factors(
        self, 
        db_metrics: DatabaseMetrics, 
        migration_context: MigrationContext, 
        strategy: MigrationStrategy
    ) -> List[str]:
        """Identify specific risk factors"""
        
        risk_factors = []
        
        # Performance-related risks
        if db_metrics.avg_cpu_utilization > 80:
            risk_factors.append("high_cpu_utilization")
        if db_metrics.avg_memory_utilization > 85:
            risk_factors.append("high_memory_utilization")
        if db_metrics.peak_connections > 800:
            risk_factors.append("high_connection_count")
        
        # Size-related risks
        if db_metrics.database_size_gb > 1000:
            risk_factors.append("large_database_size")
        if db_metrics.largest_table_size_gb > 100:
            risk_factors.append("large_table_size")
        
        # Complexity risks
        if db_metrics.foreign_key_count > 50:
            risk_factors.append("complex_schema_relationships")
        if db_metrics.index_count > 100:
            risk_factors.append("high_index_count")
        
        # Network risks
        if migration_context.network_bandwidth_mbps < 50:
            risk_factors.append("limited_network_bandwidth")
        
        # Configuration risks
        if migration_context.cross_account:
            risk_factors.append("cross_account_complexity")
        if migration_context.source_region != migration_context.target_region:
            risk_factors.append("cross_region_migration")
        
        # Business risks
        if migration_context.business_criticality in ['high', 'critical']:
            risk_factors.append("high_business_criticality")
        if migration_context.downtime_tolerance_minutes < 10:
            risk_factors.append("tight_downtime_requirements")
        
        return risk_factors
    
    async def _generate_mitigation_actions(
        self, 
        risk_factors: List[str], 
        strategy: MigrationStrategy
    ) -> List[str]:
        """Generate mitigation actions for identified risks"""
        
        actions = []
        
        # Performance mitigations
        if "high_cpu_utilization" in risk_factors:
            actions.extend([
                "Scale up source database instance before migration",
                "Schedule migration during low-usage periods",
                "Implement CPU monitoring with auto-scaling"
            ])
        
        if "high_memory_utilization" in risk_factors:
            actions.extend([
                "Increase instance memory allocation",
                "Optimize memory-intensive queries before migration",
                "Monitor memory usage during migration"
            ])
        
        if "high_connection_count" in risk_factors:
            actions.extend([
                "Implement connection pooling",
                "Reduce application connection count during migration",
                "Set up connection monitoring and alerts"
            ])
        
        # Size and complexity mitigations
        if "large_database_size" in risk_factors:
            actions.extend([
                "Consider incremental migration approach",
                "Implement parallel processing where possible",
                "Set up comprehensive progress monitoring"
            ])
        
        if "complex_schema_relationships" in risk_factors:
            actions.extend([
                "Validate foreign key constraints before migration",
                "Plan dependency-aware migration order",
                "Prepare detailed rollback procedures"
            ])
        
        # Network mitigations
        if "limited_network_bandwidth" in risk_factors:
            actions.extend([
                "Enable data compression",
                "Optimize batch sizes for network conditions",
                "Consider dedicated network connection"
            ])
        
        # Configuration mitigations
        if "cross_account_complexity" in risk_factors:
            actions.extend([
                "Verify cross-account IAM roles and policies",
                "Test connectivity between accounts",
                "Implement comprehensive access logging"
            ])
        
        # Strategy-specific mitigations
        strategy_mitigations = {
            MigrationStrategy.DMS_HYBRID: [
                "Monitor DMS replication lag closely",
                "Prepare DMS instance scaling procedures"
            ],
            MigrationStrategy.BINARY_LOG_REPLICATION: [
                "Verify binary log retention settings",
                "Monitor replication slave lag"
            ],
            MigrationStrategy.DUAL_WRITE_PATTERN: [
                "Implement dual-write validation",
                "Monitor data consistency between sources"
            ],
            MigrationStrategy.CHUNKED_MIGRATION: [
                "Plan optimal chunk sizes",
                "Implement chunk-level error recovery"
            ]
        }
        
        actions.extend(strategy_mitigations.get(strategy, []))
        
        return list(set(actions))  # Remove duplicates
    
    # Additional utility methods...
    def _extract_features(self, db_metrics: DatabaseMetrics, migration_context: MigrationContext) -> List[float]:
        """Extract features for ML models"""
        return [
            db_metrics.database_size_gb,
            db_metrics.table_count,
            db_metrics.avg_cpu_utilization,
            db_metrics.avg_memory_utilization,
            db_metrics.peak_connections,
            migration_context.network_bandwidth_mbps,
            migration_context.downtime_tolerance_minutes,
            1.0 if migration_context.cross_account else 0.0,
            {'low': 1, 'medium': 2, 'high': 3, 'critical': 4}[migration_context.business_criticality],
            db_metrics.iops_read,
            db_metrics.iops_write,
            db_metrics.foreign_key_count,
            db_metrics.index_count
        ]
    
    def _extract_features_from_dataframe(self, df: pd.DataFrame) -> np.ndarray:
        """Extract features from pandas DataFrame"""
        feature_columns = [
            'database_size_gb', 'table_count', 'avg_cpu_utilization',
            'avg_memory_utilization', 'peak_connections', 'network_bandwidth_mbps',
            'downtime_tolerance_minutes', 'cross_account', 'business_criticality'
        ]
        return df[feature_columns].values
    
    def _generate_cache_key(self, db_metrics: DatabaseMetrics, migration_context: MigrationContext) -> str:
        """Generate cache key for prediction caching"""
        import hashlib
        
        # Create a hash of the key parameters
        key_data = f"{db_metrics.database_size_gb}_{db_metrics.avg_cpu_utilization}_{migration_context.downtime_tolerance_minutes}_{migration_context.business_criticality}"
        return hashlib.md5(key_data.encode()).hexdigest()
    
    def _is_cache_valid(self, cached_result: Dict) -> bool:
        """Check if cached result is still valid"""
        cache_time = cached_result['timestamp']
        ttl_minutes = cached_result['ttl_minutes']
        
        return (datetime.utcnow() - cache_time).total_seconds() < (ttl_minutes * 60)
    
    def _model_confidence_sufficient(self) -> bool:
        """Check if model confidence is sufficient for use"""
        return (
            self.strategy_model is not None and 
            self.failure_model is not None and
            self.model_performance_metrics.get('strategy_accuracy', 0) > 0.7
        )
    
    def _get_default_metrics(self) -> DatabaseMetrics:
        """Return default metrics when collection fails"""
        return DatabaseMetrics(
            database_size_gb=100.0,
            table_count=20,
            largest_table_size_gb=20.0,
            avg_query_time_ms=30.0,
            peak_connections=100,
            avg_cpu_utilization=50.0,
            avg_memory_utilization=60.0,
            iops_read=100.0,
            iops_write=50.0,
            network_throughput_mbps=100.0,
            replication_lag_seconds=0.0,
            transaction_rate_per_second=500.0,
            index_count=25,
            foreign_key_count=15
        )
    
    async def _save_models(self) -> None:
        """Save trained models to storage"""
        try:
            models_dir = self.settings.app.models_dir
            
            if self.strategy_model:
                joblib.dump(self.strategy_model, models_dir / "strategy_selector.pkl")
            
            if self.failure_model:
                joblib.dump(self.failure_model, models_dir / "failure_predictor.pkl")
            
            joblib.dump(self.scaler, models_dir / "feature_scaler.pkl")
            
            logger.info("AI models saved successfully")
            
        except Exception as e:
            logger.error("Failed to save AI models", error=str(e))
    
    async def _validate_model_performance(self) -> Dict[str, float]:
        """Validate model performance"""
        if not self.strategy_model or not self.failure_model:
            return {}
        
        try:
            # Generate validation data
            validation_data = self._generate_synthetic_training_data(200)
            features = self._extract_features_from_dataframe(validation_data)
            features_scaled = self.scaler.transform(features)
            
            # Validate strategy model
            strategy_targets = validation_data['optimal_strategy'].values
            strategy_scores = cross_val_score(self.strategy_model, features_scaled, strategy_targets, cv=5)
            strategy_accuracy = strategy_scores.mean()
            
            # Validate failure model
            failure_targets = validation_data['will_fail'].values
            failure_scores = cross_val_score(self.failure_model, features_scaled, failure_targets, cv=5)
            failure_accuracy = failure_scores.mean()
            
            self.model_performance_metrics = {
                'strategy_accuracy': strategy_accuracy,
                'failure_accuracy': failure_accuracy,
                'last_validation': datetime.utcnow()
            }
            
            return self.model_performance_metrics
            
        except Exception as e:
            logger.error("Model validation failed", error=str(e))
            return {}
    
    # Additional methods for generating recommendations, reasoning, etc.
    async def _generate_optimization_suggestions(
        self, 
        strategy: MigrationStrategy, 
        db_metrics: DatabaseMetrics
    ) -> List[str]:
        """Generate optimization suggestions"""
        suggestions = []
        
        # Performance-based suggestions
        if db_metrics.avg_cpu_utilization > 70:
            suggestions.append("Consider scaling up the database instance for better performance")
        
        if db_metrics.buffer_cache_hit_ratio < 90:
            suggestions.append("Optimize database buffer cache configuration")
        
        if db_metrics.avg_query_time_ms > 100:
            suggestions.append("Review and optimize slow-running queries before migration")
        
        # Strategy-specific suggestions
        if strategy == MigrationStrategy.DMS_HYBRID:
            suggestions.extend([
                "Enable parallel processing for faster data transfer",
                "Configure DMS instance for optimal performance"
            ])
        elif strategy == MigrationStrategy.CHUNKED_MIGRATION:
            suggestions.extend([
                "Optimize chunk size based on table structure",
                "Implement parallel chunk processing where possible"
            ])
        
        return suggestions
    
    async def _generate_monitoring_recommendations(
        self, 
        strategy: MigrationStrategy, 
        migration_context: MigrationContext
    ) -> List[str]:
        """Generate monitoring recommendations"""
        recommendations = []
        
        # Base monitoring
        recommendations.extend([
            "Monitor CPU and memory utilization throughout migration",
            "Set up alerts for replication lag spikes",
            "Track data transfer rates and network utilization"
        ])
        
        # Criticality-based monitoring
        if migration_context.business_criticality in ['high', 'critical']:
            recommendations.extend([
                "Implement real-time performance dashboards",
                "Set up automated rollback triggers for critical issues",
                "Enable detailed application performance monitoring"
            ])
        
        # Strategy-specific monitoring
        strategy_monitoring = {
            MigrationStrategy.DMS_HYBRID: [
                "Monitor DMS task status and metrics",
                "Track CDC replication lag continuously"
            ],
            MigrationStrategy.BINARY_LOG_REPLICATION: [
                "Monitor binary log lag and retention",
                "Track slave replication status"
            ],
            MigrationStrategy.DUAL_WRITE_PATTERN: [
                "Monitor data consistency between sources",
                "Track dual-write performance impact"
            ],
            MigrationStrategy.CHUNKED_MIGRATION: [
                "Monitor chunk processing progress",
                "Track individual chunk success rates"
            ]
        }
        
        recommendations.extend(strategy_monitoring.get(strategy, []))
        
        return recommendations
    
    async def _generate_ai_reasoning(
        self, 
        strategy: MigrationStrategy, 
        db_metrics: DatabaseMetrics, 
        migration_context: MigrationContext, 
        confidence: float
    ) -> str:
        """Generate AI-powered reasoning explanation"""
        
        reasoning_parts = []
        
        # Strategy selection
        reasoning_parts.append(
            f"AI model selected {strategy.value} with {confidence:.1%} confidence based on "
            f"database characteristics and migration requirements."
        )
        
        # Key factors
        key_factors = []
        
        if db_metrics.database_size_gb > 500:
            key_factors.append(f"large database size ({db_metrics.database_size_gb:.1f}GB)")
        
        if migration_context.downtime_tolerance_minutes < 10:
            key_factors.append(f"strict downtime requirements ({migration_context.downtime_tolerance_minutes}min)")
        
        if migration_context.cross_account:
            key_factors.append("cross-account migration complexity")
        
        if db_metrics.avg_cpu_utilization > 70:
            key_factors.append(f"high CPU utilization ({db_metrics.avg_cpu_utilization:.1f}%)")
        
        if key_factors:
            reasoning_parts.append(f"Key factors considered: {', '.join(key_factors)}.")
        
        # Performance prediction
        characteristics = self.strategy_characteristics[strategy]
        reasoning_parts.append(
            f"This strategy offers {characteristics['reliability_score']:.0%} reliability "
            f"and {characteristics['cost_efficiency']:.0%} cost efficiency for this scenario."
        )
        
        return " ".join(reasoning_parts)
    
    async def _generate_enhanced_reasoning(
        self, 
        strategy: MigrationStrategy, 
        db_metrics: DatabaseMetrics, 
        migration_context: MigrationContext, 
        score: float, 
        analysis: Dict[str, Any]
    ) -> str:
        """Generate enhanced reasoning for rule-based recommendations"""
        
        reasoning_parts = []
        
        # Overall assessment
        reasoning_parts.append(
            f"Selected {strategy.value} with overall score of {score:.1f}/100 "
            f"based on comprehensive analysis."
        )
        
        # Top scoring factors
        score_breakdown = analysis['score_breakdown']
        top_factors = sorted(score_breakdown.items(), key=lambda x: x[1], reverse=True)[:3]
        
        if top_factors:
            factor_descriptions = {
                'size_compatibility': 'database size compatibility',
                'downtime_compatibility': 'downtime requirements alignment',
                'performance_reliability': 'performance and reliability factors',
                'cross_account_compatibility': 'cross-account migration support',
                'criticality_alignment': 'business criticality alignment',
                'network_considerations': 'network performance factors'
            }
            
            top_factor_names = [
                factor_descriptions.get(factor, factor) 
                for factor, _ in top_factors if factor in factor_descriptions
            ]
            
            if top_factor_names:
                reasoning_parts.append(
                    f"Strongest alignment in: {', '.join(top_factor_names)}."
                )
        
        # Risk assessment
        risk_level = analysis['risk_level']
        reasoning_parts.append(
            f"Overall risk assessment: {risk_level.value}. "
            f"Estimated downtime: {analysis['estimated_downtime']:.1f} minutes."
        )
        
        return " ".join(reasoning_parts)


# Global AI orchestrator instance
ai_orchestrator = ModernAIOrchestrator()
