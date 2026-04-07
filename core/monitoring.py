"""
ZDIMP Real-time Monitoring and Performance Optimization
Advanced monitoring system with AI-powered performance optimization
"""

import logging
import asyncio
import time
import json
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from collections import deque
import boto3
import threading
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from enum import Enum

from config import config

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AlertLevel(Enum):
    """Alert severity levels"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"

class MetricType(Enum):
    """Types of metrics we monitor"""
    PERFORMANCE = "performance"
    RESOURCE = "resource"
    NETWORK = "network"
    DATABASE = "database"
    MIGRATION = "migration"
    SECURITY = "security"

@dataclass
class MetricPoint:
    """A single metric data point"""
    timestamp: datetime
    metric_name: str
    metric_type: MetricType
    value: float
    unit: str
    dimensions: Dict[str, str]
    source: str  # source of the metric (cloudwatch, custom, etc.)

@dataclass
class Alert:
    """Alert data structure"""
    alert_id: str
    level: AlertLevel
    title: str
    message: str
    metric_name: str
    current_value: float
    threshold: float
    timestamp: datetime
    source: str
    migration_id: Optional[str] = None
    auto_resolved: bool = False
    resolution_actions: List[str] = None

@dataclass
class PerformanceRecommendation:
    """AI-generated performance recommendation"""
    recommendation_id: str
    category: str
    priority: str  # low, medium, high, critical
    title: str
    description: str
    impact_estimate: str
    implementation_effort: str
    actions: List[str]
    metrics_affected: List[str]
    confidence: float
    timestamp: datetime

class RealTimeMonitor:
    """
    Real-time monitoring system for ZDIMP migrations
    Collects, analyzes, and acts on performance metrics
    """
    
    def __init__(self, migration_id: str):
        self.migration_id = migration_id
        self.is_monitoring = False
        self.monitoring_thread = None
        
        # AWS clients
        self.cloudwatch = boto3.client('cloudwatch', region_name=config.aws.source_region)
        self.rds = boto3.client('rds', region_name=config.aws.source_region)
        self.ec2 = boto3.client('ec2', region_name=config.aws.source_region)
        
        # Metric storage (in-memory for demo, would use Redis/DynamoDB in production)
        self.metrics_buffer = deque(maxlen=10000)  # Store last 10k metrics
        self.alerts = deque(maxlen=1000)  # Store last 1k alerts
        self.recommendations = deque(maxlen=100)  # Store last 100 recommendations
        
        # Thresholds for alerting
        self.thresholds = {
            'cpu_utilization': {'warning': 70.0, 'critical': 85.0},
            'memory_utilization': {'warning': 75.0, 'critical': 90.0},
            'disk_utilization': {'warning': 80.0, 'critical': 95.0},
            'network_latency_ms': {'warning': 100.0, 'critical': 500.0},
            'replication_lag_seconds': {'warning': 30.0, 'critical': 120.0},
            'connection_count': {'warning': 800, 'critical': 950},
            'query_response_time_ms': {'warning': 1000.0, 'critical': 5000.0},
            'error_rate_percent': {'warning': 1.0, 'critical': 5.0}
        }
        
        # Callbacks for alerts and recommendations
        self.alert_callbacks: List[Callable[[Alert], None]] = []
        self.recommendation_callbacks: List[Callable[[PerformanceRecommendation], None]] = []
        
        # Performance optimization state
        self.optimization_enabled = True
        self.auto_scaling_enabled = True
        self.last_optimization_time = datetime.utcnow()
        
        # Metric collection configuration
        self.collection_interval = config.monitoring.monitoring_interval
        self.metrics_to_collect = [
            'CPUUtilization',
            'DatabaseConnections',
            'ReadIOPS',
            'WriteIOPS',
            'ReadLatency',
            'WriteLatency',
            'NetworkReceiveThroughput',
            'NetworkTransmitThroughput',
            'FreeStorageSpace',
            'ReplicaLag'
        ]
    
    def add_alert_callback(self, callback: Callable[[Alert], None]):
        """Add callback for alert notifications"""
        self.alert_callbacks.append(callback)
    
    def add_recommendation_callback(self, callback: Callable[[PerformanceRecommendation], None]):
        """Add callback for performance recommendations"""
        self.recommendation_callbacks.append(callback)
    
    def add_progress_callback(self, callback: Callable[[Dict[str, Any]], None]):
        """Add progress callback for real-time updates"""
        if not hasattr(self, 'progress_callbacks'):
            self.progress_callbacks = []
        self.progress_callbacks.append(callback)
    
    def start_monitoring(self):
        """Start real-time monitoring"""
        if self.is_monitoring:
            logger.warning("Monitoring is already running")
            return
        
        logger.info(f"Starting real-time monitoring for migration {self.migration_id}")
        self.is_monitoring = True
        
        # Start monitoring in separate thread
        self.monitoring_thread = threading.Thread(target=self._monitoring_loop)
        self.monitoring_thread.daemon = True
        self.monitoring_thread.start()
        
        logger.info("Real-time monitoring started successfully")
    
    def stop_monitoring(self):
        """Stop real-time monitoring"""
        logger.info("Stopping real-time monitoring")
        self.is_monitoring = False
        
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=10)
        
        logger.info("Real-time monitoring stopped")
    
    def _monitoring_loop(self):
        """Main monitoring loop"""
        logger.info("Monitoring loop started")
        
        while self.is_monitoring:
            try:
                # Collect metrics
                asyncio.run(self._collect_all_metrics())
                
                # Analyze metrics and generate alerts
                self._analyze_metrics()
                
                # Generate performance recommendations
                if self.optimization_enabled:
                    self._generate_recommendations()
                
                # Auto-optimization if enabled
                if self.auto_scaling_enabled:
                    self._auto_optimize()
                
                # Sleep until next collection
                time.sleep(self.collection_interval)
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                time.sleep(self.collection_interval)
    
    async def _collect_all_metrics(self):
        """Collect all metrics from various sources"""
        try:
            # Collect CloudWatch metrics
            await self._collect_cloudwatch_metrics()
            
            # Collect custom application metrics
            await self._collect_custom_metrics()
            
            # Collect network metrics
            await self._collect_network_metrics()
            
            # Collect migration-specific metrics
            await self._collect_migration_metrics()
            
        except Exception as e:
            logger.error(f"Error collecting metrics: {e}")
    
    async def _collect_cloudwatch_metrics(self):
        """Collect metrics from CloudWatch"""
        try:
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(minutes=5)
            
            # Get RDS instance identifier from config
            db_identifier = config.database.source_db_identifier
            
            for metric_name in self.metrics_to_collect:
                try:
                    response = self.cloudwatch.get_metric_statistics(
                        Namespace='AWS/RDS',
                        MetricName=metric_name,
                        Dimensions=[
                            {
                                'Name': 'DBInstanceIdentifier',
                                'Value': db_identifier
                            }
                        ],
                        StartTime=start_time,
                        EndTime=end_time,
                        Period=60,  # 1 minute periods
                        Statistics=['Average', 'Maximum']
                    )
                    
                    if response['Datapoints']:
                        # Get the most recent datapoint
                        latest_point = max(response['Datapoints'], key=lambda x: x['Timestamp'])
                        
                        # Create metric point
                        metric_point = MetricPoint(
                            timestamp=latest_point['Timestamp'],
                            metric_name=metric_name.lower(),
                            metric_type=MetricType.DATABASE,
                            value=latest_point['Average'],
                            unit=latest_point['Unit'],
                            dimensions={'db_identifier': db_identifier},
                            source='cloudwatch'
                        )
                        
                        self.metrics_buffer.append(metric_point)
                        
                except Exception as e:
                    logger.warning(f"Failed to collect {metric_name}: {e}")
                    
        except Exception as e:
            logger.error(f"Error collecting CloudWatch metrics: {e}")
    
    async def _collect_custom_metrics(self):
        """Collect custom application metrics"""
        try:
            # Simulate custom metrics collection
            # In practice, this would integrate with your application metrics
            
            current_time = datetime.utcnow()
            
            # Simulate query response time
            query_response_time = np.random.normal(50, 20)  # 50ms avg, 20ms std dev
            metric_point = MetricPoint(
                timestamp=current_time,
                metric_name='query_response_time_ms',
                metric_type=MetricType.PERFORMANCE,
                value=max(query_response_time, 0),
                unit='Milliseconds',
                dimensions={'migration_id': self.migration_id},
                source='custom'
            )
            self.metrics_buffer.append(metric_point)
            
            # Simulate error rate
            error_rate = max(np.random.normal(0.5, 0.3), 0)  # 0.5% avg error rate
            metric_point = MetricPoint(
                timestamp=current_time,
                metric_name='error_rate_percent',
                metric_type=MetricType.PERFORMANCE,
                value=error_rate,
                unit='Percent',
                dimensions={'migration_id': self.migration_id},
                source='custom'
            )
            self.metrics_buffer.append(metric_point)
            
            # Simulate migration progress metrics
            migration_progress = min(np.random.uniform(0, 100), 100)
            metric_point = MetricPoint(
                timestamp=current_time,
                metric_name='migration_progress_percent',
                metric_type=MetricType.MIGRATION,
                value=migration_progress,
                unit='Percent',
                dimensions={'migration_id': self.migration_id},
                source='custom'
            )
            self.metrics_buffer.append(metric_point)
            
        except Exception as e:
            logger.error(f"Error collecting custom metrics: {e}")
    
    async def _collect_network_metrics(self):
        """Collect network performance metrics"""
        try:
            current_time = datetime.utcnow()
            
            # Simulate network latency between regions
            if config.aws.source_region != config.aws.target_region:
                # Cross-region latency is typically higher
                base_latency = 50  # ms
                region_latency = np.random.normal(base_latency, 10)
            else:
                # Same region latency
                base_latency = 5  # ms
                region_latency = np.random.normal(base_latency, 2)
            
            metric_point = MetricPoint(
                timestamp=current_time,
                metric_name='network_latency_ms',
                metric_type=MetricType.NETWORK,
                value=max(region_latency, 0),
                unit='Milliseconds',
                dimensions={
                    'source_region': config.aws.source_region,
                    'target_region': config.aws.target_region
                },
                source='custom'
            )
            self.metrics_buffer.append(metric_point)
            
            # Simulate bandwidth utilization
            bandwidth_utilization = np.random.uniform(30, 90)  # 30-90% utilization
            metric_point = MetricPoint(
                timestamp=current_time,
                metric_name='bandwidth_utilization_percent',
                metric_type=MetricType.NETWORK,
                value=bandwidth_utilization,
                unit='Percent',
                dimensions={'migration_id': self.migration_id},
                source='custom'
            )
            self.metrics_buffer.append(metric_point)
            
        except Exception as e:
            logger.error(f"Error collecting network metrics: {e}")
    
    async def _collect_migration_metrics(self):
        """Collect migration-specific metrics"""
        try:
            current_time = datetime.utcnow()
            
            # Simulate replication lag
            replication_lag = max(np.random.normal(5, 3), 0)  # 5s avg, 3s std dev
            metric_point = MetricPoint(
                timestamp=current_time,
                metric_name='replication_lag_seconds',
                metric_type=MetricType.MIGRATION,
                value=replication_lag,
                unit='Seconds',
                dimensions={'migration_id': self.migration_id},
                source='custom'
            )
            self.metrics_buffer.append(metric_point)
            
            # Simulate data transfer rate
            transfer_rate = np.random.uniform(50, 200)  # MB/s
            metric_point = MetricPoint(
                timestamp=current_time,
                metric_name='data_transfer_rate_mbps',
                metric_type=MetricType.MIGRATION,
                value=transfer_rate,
                unit='MegabytesPerSecond',
                dimensions={'migration_id': self.migration_id},
                source='custom'
            )
            self.metrics_buffer.append(metric_point)
            
        except Exception as e:
            logger.error(f"Error collecting migration metrics: {e}")
    
    def _analyze_metrics(self):
        """Analyze collected metrics and generate alerts"""
        try:
            # Get recent metrics (last 5 minutes)
            cutoff_time = datetime.utcnow() - timedelta(minutes=5)
            recent_metrics = [m for m in self.metrics_buffer if m.timestamp > cutoff_time]
            
            # Group metrics by name
            metrics_by_name = {}
            for metric in recent_metrics:
                if metric.metric_name not in metrics_by_name:
                    metrics_by_name[metric.metric_name] = []
                metrics_by_name[metric.metric_name].append(metric)
            
            # Check each metric against thresholds
            for metric_name, metric_list in metrics_by_name.items():
                if metric_name in self.thresholds:
                    self._check_metric_thresholds(metric_name, metric_list)
            
            # Advanced pattern analysis
            self._analyze_metric_patterns(recent_metrics)
            
        except Exception as e:
            logger.error(f"Error analyzing metrics: {e}")
    
    def _check_metric_thresholds(self, metric_name: str, metrics: List[MetricPoint]):
        """Check metric values against thresholds"""
        try:
            if not metrics:
                return
            
            # Get latest metric value
            latest_metric = max(metrics, key=lambda x: x.timestamp)
            current_value = latest_metric.value
            
            thresholds = self.thresholds[metric_name]
            
            # Check critical threshold
            if current_value > thresholds['critical']:
                self._create_alert(
                    level=AlertLevel.CRITICAL,
                    title=f"Critical {metric_name} Alert",
                    message=f"{metric_name} is critically high: {current_value:.2f}",
                    metric_name=metric_name,
                    current_value=current_value,
                    threshold=thresholds['critical'],
                    source='threshold_monitor'
                )
            
            # Check warning threshold
            elif current_value > thresholds['warning']:
                self._create_alert(
                    level=AlertLevel.WARNING,
                    title=f"High {metric_name} Warning",
                    message=f"{metric_name} is elevated: {current_value:.2f}",
                    metric_name=metric_name,
                    current_value=current_value,
                    threshold=thresholds['warning'],
                    source='threshold_monitor'
                )
            
        except Exception as e:
            logger.error(f"Error checking thresholds for {metric_name}: {e}")
    
    def _analyze_metric_patterns(self, metrics: List[MetricPoint]):
        """Analyze metric patterns for anomalies"""
        try:
            # Group metrics by name for pattern analysis
            metrics_by_name = {}
            for metric in metrics:
                if metric.metric_name not in metrics_by_name:
                    metrics_by_name[metric.metric_name] = []
                metrics_by_name[metric.metric_name].append(metric.value)
            
            # Look for rapid changes or trends
            for metric_name, values in metrics_by_name.items():
                if len(values) >= 3:
                    # Check for rapid increase
                    if self._detect_rapid_increase(values):
                        self._create_alert(
                            level=AlertLevel.WARNING,
                            title=f"Rapid Increase in {metric_name}",
                            message=f"Detected rapid increase in {metric_name}",
                            metric_name=metric_name,
                            current_value=values[-1],
                            threshold=0,  # Pattern-based alert
                            source='pattern_analyzer'
                        )
                    
                    # Check for unusual variance
                    if self._detect_unusual_variance(values):
                        self._create_alert(
                            level=AlertLevel.INFO,
                            title=f"Unusual Variance in {metric_name}",
                            message=f"Detected unusual variance in {metric_name}",
                            metric_name=metric_name,
                            current_value=values[-1],
                            threshold=0,
                            source='pattern_analyzer'
                        )
            
        except Exception as e:
            logger.error(f"Error analyzing metric patterns: {e}")
    
    def _detect_rapid_increase(self, values: List[float]) -> bool:
        """Detect rapid increase in metric values"""
        if len(values) < 3:
            return False
        
        # Check if each value is significantly higher than the previous
        for i in range(1, len(values)):
            if values[i] <= values[i-1] * 1.2:  # Less than 20% increase
                return False
        
        return True
    
    def _detect_unusual_variance(self, values: List[float]) -> bool:
        """Detect unusual variance in metric values"""
        if len(values) < 5:
            return False
        
        # Calculate coefficient of variation
        mean_val = np.mean(values)
        std_val = np.std(values)
        
        if mean_val == 0:
            return False
        
        cv = std_val / mean_val
        return cv > 0.5  # High coefficient of variation
    
    def _create_alert(self, level: AlertLevel, title: str, message: str, 
                     metric_name: str, current_value: float, threshold: float, source: str):
        """Create and process an alert"""
        try:
            alert = Alert(
                alert_id=f"alert_{int(time.time())}_{metric_name}",
                level=level,
                title=title,
                message=message,
                metric_name=metric_name,
                current_value=current_value,
                threshold=threshold,
                timestamp=datetime.utcnow(),
                source=source,
                migration_id=self.migration_id,
                resolution_actions=self._get_resolution_actions(metric_name, level)
            )
            
            # Store alert
            self.alerts.append(alert)
            
            # Log alert
            logger.log(
                logging.CRITICAL if level == AlertLevel.CRITICAL else
                logging.ERROR if level == AlertLevel.ERROR else
                logging.WARNING if level == AlertLevel.WARNING else
                logging.INFO,
                f"ALERT [{level.value.upper()}]: {title} - {message}"
            )
            
            # Notify callbacks
            for callback in self.alert_callbacks:
                try:
                    callback(alert)
                except Exception as e:
                    logger.error(f"Error in alert callback: {e}")
            
        except Exception as e:
            logger.error(f"Error creating alert: {e}")
    
    def _get_resolution_actions(self, metric_name: str, level: AlertLevel) -> List[str]:
        """Get suggested resolution actions for an alert"""
        actions = []
        
        if metric_name == 'cpu_utilization':
            if level == AlertLevel.CRITICAL:
                actions.extend([
                    "Scale up RDS instance immediately",
                    "Reduce migration parallelism",
                    "Consider temporary migration pause"
                ])
            else:
                actions.extend([
                    "Monitor CPU usage closely",
                    "Consider scaling up RDS instance",
                    "Optimize migration queries"
                ])
        
        elif metric_name == 'memory_utilization':
            actions.extend([
                "Scale up RDS instance memory",
                "Reduce connection pool size",
                "Optimize query memory usage"
            ])
        
        elif metric_name == 'replication_lag_seconds':
            actions.extend([
                "Check network connectivity",
                "Reduce write load on source",
                "Optimize replication configuration"
            ])
        
        elif metric_name == 'network_latency_ms':
            actions.extend([
                "Check network path",
                "Consider using dedicated connection",
                "Enable compression if not already enabled"
            ])
        
        return actions
    
    def _generate_recommendations(self):
        """Generate AI-powered performance recommendations"""
        try:
            # Only generate recommendations every 5 minutes
            if (datetime.utcnow() - self.last_optimization_time).total_seconds() < 300:
                return
            
            self.last_optimization_time = datetime.utcnow()
            
            # Analyze recent performance data
            recommendations = self._analyze_performance_patterns()
            
            # Store and notify about recommendations
            for rec in recommendations:
                self.recommendations.append(rec)
                
                logger.info(f"RECOMMENDATION [{rec.priority.upper()}]: {rec.title}")
                
                # Notify callbacks
                for callback in self.recommendation_callbacks:
                    try:
                        callback(rec)
                    except Exception as e:
                        logger.error(f"Error in recommendation callback: {e}")
        
        except Exception as e:
            logger.error(f"Error generating recommendations: {e}")
    
    def _analyze_performance_patterns(self) -> List[PerformanceRecommendation]:
        """Analyze performance patterns and generate recommendations"""
        recommendations = []
        
        try:
            # Get recent metrics for analysis
            cutoff_time = datetime.utcnow() - timedelta(minutes=30)
            recent_metrics = [m for m in self.metrics_buffer if m.timestamp > cutoff_time]
            
            # Analyze CPU utilization pattern
            cpu_metrics = [m for m in recent_metrics if m.metric_name == 'cpuutilization']
            if cpu_metrics:
                avg_cpu = np.mean([m.value for m in cpu_metrics])
                if avg_cpu > 60:
                    recommendations.append(PerformanceRecommendation(
                        recommendation_id=f"rec_{int(time.time())}_cpu",
                        category="resource_optimization",
                        priority="medium",
                        title="High CPU Utilization Detected",
                        description=f"Average CPU utilization is {avg_cpu:.1f}% over the last 30 minutes",
                        impact_estimate="Medium - May affect migration performance",
                        implementation_effort="Low - Can be done during migration",
                        actions=[
                            "Consider scaling up the RDS instance",
                            "Reduce migration parallelism temporarily",
                            "Optimize expensive queries"
                        ],
                        metrics_affected=["cpuutilization", "query_response_time_ms"],
                        confidence=0.8,
                        timestamp=datetime.utcnow()
                    ))
            
            # Analyze network performance
            network_metrics = [m for m in recent_metrics if m.metric_name == 'network_latency_ms']
            if network_metrics:
                avg_latency = np.mean([m.value for m in network_metrics])
                if avg_latency > 50:
                    recommendations.append(PerformanceRecommendation(
                        recommendation_id=f"rec_{int(time.time())}_network",
                        category="network_optimization",
                        priority="high" if avg_latency > 100 else "medium",
                        title="High Network Latency Detected",
                        description=f"Average network latency is {avg_latency:.1f}ms",
                        impact_estimate="High - Directly affects migration speed",
                        implementation_effort="Medium - Requires network configuration",
                        actions=[
                            "Enable compression for data transfer",
                            "Consider using AWS Direct Connect",
                            "Optimize batch sizes for network conditions"
                        ],
                        metrics_affected=["network_latency_ms", "data_transfer_rate_mbps"],
                        confidence=0.9,
                        timestamp=datetime.utcnow()
                    ))
            
            # Analyze replication lag
            replication_metrics = [m for m in recent_metrics if m.metric_name == 'replication_lag_seconds']
            if replication_metrics:
                avg_lag = np.mean([m.value for m in replication_metrics])
                if avg_lag > 15:
                    recommendations.append(PerformanceRecommendation(
                        recommendation_id=f"rec_{int(time.time())}_replication",
                        category="replication_optimization",
                        priority="high",
                        title="High Replication Lag Detected",
                        description=f"Average replication lag is {avg_lag:.1f} seconds",
                        impact_estimate="High - May cause data inconsistency",
                        implementation_effort="Medium - Requires configuration tuning",
                        actions=[
                            "Reduce write load on source database",
                            "Optimize replication configuration",
                            "Check for long-running transactions"
                        ],
                        metrics_affected=["replication_lag_seconds"],
                        confidence=0.95,
                        timestamp=datetime.utcnow()
                    ))
        
        except Exception as e:
            logger.error(f"Error analyzing performance patterns: {e}")
        
        return recommendations
    
    def _auto_optimize(self):
        """Perform automatic optimizations based on current conditions"""
        try:
            if not self.auto_scaling_enabled:
                return
            
            # Get recent critical alerts
            recent_alerts = [a for a in self.alerts 
                           if a.level == AlertLevel.CRITICAL and 
                           (datetime.utcnow() - a.timestamp).total_seconds() < 300]
            
            for alert in recent_alerts:
                if not alert.auto_resolved:
                    self._attempt_auto_resolution(alert)
        
        except Exception as e:
            logger.error(f"Error in auto-optimization: {e}")
    
    def _attempt_auto_resolution(self, alert: Alert):
        """Attempt to automatically resolve an alert"""
        try:
            logger.info(f"Attempting auto-resolution for alert: {alert.title}")
            
            if alert.metric_name == 'cpu_utilization' and alert.current_value > 85:
                # Auto-scale RDS instance (simplified)
                logger.info("Would auto-scale RDS instance (simulation)")
                alert.auto_resolved = True
                
            elif alert.metric_name == 'replication_lag_seconds' and alert.current_value > 60:
                # Reduce migration parallelism
                logger.info("Would reduce migration parallelism (simulation)")
                alert.auto_resolved = True
            
            elif alert.metric_name == 'connection_count' and alert.current_value > 900:
                # Reduce connection pool size
                logger.info("Would reduce connection pool size (simulation)")
                alert.auto_resolved = True
        
        except Exception as e:
            logger.error(f"Error in auto-resolution: {e}")
    
    def get_current_metrics(self) -> Dict[str, Any]:
        """Get current metric values"""
        try:
            # Get most recent metrics for each metric type
            cutoff_time = datetime.utcnow() - timedelta(minutes=5)
            recent_metrics = [m for m in self.metrics_buffer if m.timestamp > cutoff_time]
            
            current_metrics = {}
            for metric in recent_metrics:
                if metric.metric_name not in current_metrics or \
                   metric.timestamp > current_metrics[metric.metric_name]['timestamp']:
                    current_metrics[metric.metric_name] = {
                        'value': metric.value,
                        'unit': metric.unit,
                        'timestamp': metric.timestamp
                    }
            
            return current_metrics
        
        except Exception as e:
            logger.error(f"Error getting current metrics: {e}")
            return {}
    
    def get_recent_alerts(self, minutes: int = 60) -> List[Alert]:
        """Get recent alerts"""
        cutoff_time = datetime.utcnow() - timedelta(minutes=minutes)
        return [alert for alert in self.alerts if alert.timestamp > cutoff_time]
    
    def get_recent_recommendations(self, minutes: int = 60) -> List[PerformanceRecommendation]:
        """Get recent recommendations"""
        cutoff_time = datetime.utcnow() - timedelta(minutes=minutes)
        return [rec for rec in self.recommendations if rec.timestamp > cutoff_time]
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Get overall performance summary"""
        try:
            current_metrics = self.get_current_metrics()
            recent_alerts = self.get_recent_alerts(60)
            recent_recommendations = self.get_recent_recommendations(60)
            
            # Calculate health score (0-100)
            health_score = self._calculate_health_score(current_metrics, recent_alerts)
            
            return {
                'health_score': health_score,
                'status': self._get_overall_status(health_score, recent_alerts),
                'current_metrics': current_metrics,
                'active_alerts': len([a for a in recent_alerts if not a.auto_resolved]),
                'critical_alerts': len([a for a in recent_alerts if a.level == AlertLevel.CRITICAL]),
                'recommendations_count': len(recent_recommendations),
                'high_priority_recommendations': len([r for r in recent_recommendations if r.priority == 'high']),
                'monitoring_duration_minutes': int((datetime.utcnow() - self.metrics_buffer[0].timestamp).total_seconds() / 60) if self.metrics_buffer else 0
            }
        
        except Exception as e:
            logger.error(f"Error getting performance summary: {e}")
            return {'health_score': 0, 'status': 'unknown'}
    
    def _calculate_health_score(self, metrics: Dict[str, Any], alerts: List[Alert]) -> int:
        """Calculate overall health score (0-100)"""
        try:
            score = 100
            
            # Deduct points for high metric values
            if 'cpuutilization' in metrics:
                cpu = metrics['cpuutilization']['value']
                if cpu > 80:
                    score -= 20
                elif cpu > 60:
                    score -= 10
            
            if 'replication_lag_seconds' in metrics:
                lag = metrics['replication_lag_seconds']['value']
                if lag > 30:
                    score -= 15
                elif lag > 10:
                    score -= 5
            
            # Deduct points for alerts
            for alert in alerts:
                if alert.level == AlertLevel.CRITICAL:
                    score -= 15
                elif alert.level == AlertLevel.ERROR:
                    score -= 10
                elif alert.level == AlertLevel.WARNING:
                    score -= 5
            
            return max(score, 0)
        
        except Exception as e:
            logger.error(f"Error calculating health score: {e}")
            return 50  # Default to moderate health
    
    def _get_overall_status(self, health_score: int, alerts: List[Alert]) -> str:
        """Get overall system status"""
        critical_alerts = [a for a in alerts if a.level == AlertLevel.CRITICAL and not a.auto_resolved]
        
        if critical_alerts:
            return 'critical'
        elif health_score < 50:
            return 'degraded'
        elif health_score < 80:
            return 'warning'
        else:
            return 'healthy'

class PerformanceOptimizer:
    """
    AI-powered performance optimizer for migration operations
    """
    
    def __init__(self, monitor: RealTimeMonitor):
        self.monitor = monitor
        self.optimization_history = []
        
    def optimize_migration_parameters(self, current_performance: Dict[str, Any]) -> Dict[str, Any]:
        """
        Optimize migration parameters based on current performance
        """
        try:
            optimizations = {}
            
            # Analyze CPU utilization
            if 'cpuutilization' in current_performance:
                cpu = current_performance['cpuutilization']['value']
                if cpu > 80:
                    optimizations['parallel_workers'] = max(
                        config.migration.parallel_workers - 2, 1
                    )
                    optimizations['chunk_size'] = max(
                        config.migration.chunk_size // 2, 1000
                    )
                elif cpu < 40:
                    optimizations['parallel_workers'] = min(
                        config.migration.parallel_workers + 1, 12
                    )
                    optimizations['chunk_size'] = min(
                        config.migration.chunk_size * 2, 100000
                    )
            
            # Analyze network performance
            if 'network_latency_ms' in current_performance:
                latency = current_performance['network_latency_ms']['value']
                if latency > 100:
                    optimizations['batch_size'] = max(
                        optimizations.get('batch_size', 1000) * 2, 5000
                    )
                    optimizations['compression_enabled'] = True
            
            # Analyze replication lag
            if 'replication_lag_seconds' in current_performance:
                lag = current_performance['replication_lag_seconds']['value']
                if lag > 30:
                    optimizations['parallel_workers'] = max(
                        optimizations.get('parallel_workers', config.migration.parallel_workers) - 1, 1
                    )
            
            if optimizations:
                logger.info(f"Performance optimizations suggested: {optimizations}")
                self.optimization_history.append({
                    'timestamp': datetime.utcnow(),
                    'optimizations': optimizations,
                    'performance_before': current_performance
                })
            
            return optimizations
        
        except Exception as e:
            logger.error(f"Error optimizing migration parameters: {e}")
            return {}

# Global monitor instances (would be managed by the main application)
_active_monitors: Dict[str, RealTimeMonitor] = {}

def get_monitor(migration_id: str) -> RealTimeMonitor:
    """Get or create a monitor for a migration"""
    if migration_id not in _active_monitors:
        _active_monitors[migration_id] = RealTimeMonitor(migration_id)
    return _active_monitors[migration_id]

def cleanup_monitor(migration_id: str):
    """Clean up a monitor"""
    if migration_id in _active_monitors:
        _active_monitors[migration_id].stop_monitoring()
        del _active_monitors[migration_id]
