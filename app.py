"""
ZDIMP Main Application
Zero Downtime Intelligent Migration Platform - Web Application
"""

import logging
import asyncio
import json
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_cors import CORS
from flask_socketio import SocketIO, emit, join_room, leave_room
import threading

from config import config
from config.terraform_integration import initialize_terraform_integration
from core.ai_orchestrator import (
    ai_orchestrator, DatabaseMetrics, MigrationContext, MigrationStrategy
)
from core.migration_engines import (
    migration_engine_factory, MigrationStatus, MigrationProgress, MigrationResult
)
from core.monitoring import get_monitor, cleanup_monitor, PerformanceOptimizer
from core.security_automation import get_security_manager, cleanup_security_manager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Terraform integration first
try:
    terraform_integration = initialize_terraform_integration()
    logger.info("✅ Terraform integration initialized successfully")
except Exception as e:
    logger.warning(f"⚠️ Terraform integration initialization failed: {e}")
    logger.info("🔄 Continuing with fallback configuration...")

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = 'zdimp-secret-key-change-in-production'
app.config['DEBUG'] = config.debug

# Enable CORS for cross-origin requests
CORS(app, origins=["http://localhost:3000", "http://127.0.0.1:3000"])

# Initialize SocketIO for real-time updates
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Global state management
active_migrations: Dict[str, Dict[str, Any]] = {}
migration_threads: Dict[str, threading.Thread] = {}

class MigrationManager:
    """Manages migration lifecycle and coordinates all components"""
    
    def __init__(self, migration_id: str):
        self.migration_id = migration_id
        self.status = MigrationStatus.INITIALIZING
        self.start_time = None
        self.end_time = None
        self.current_engine = None
        self.monitor = None
        self.security_manager = None
        self.optimizer = None
        
        # Migration configuration
        self.source_config = {}
        self.target_config = {}
        self.migration_context = None
        self.selected_strategy = None
        self.ai_recommendations = {}
        
        # Progress tracking
        self.progress_history = []
        self.alerts_history = []
        self.recommendations_history = []
    
    async def initialize_migration(self, migration_config: Dict[str, Any]) -> Dict[str, Any]:
        """Initialize a new migration"""
        try:
            logger.info(f"Initializing migration {self.migration_id}")
            
            # Extract configuration
            self.source_config = migration_config['source']
            self.target_config = migration_config['target']
            
            # Create migration context
            self.migration_context = MigrationContext(
                source_region=self.source_config['region'],
                target_region=self.target_config['region'],
                cross_account=(self.source_config['account_id'] != self.target_config['account_id']),
                downtime_tolerance_minutes=migration_config.get('downtime_tolerance_minutes', 15),
                business_criticality=migration_config.get('business_criticality', 'medium'),
                compliance_requirements=migration_config.get('compliance_requirements', []),
                network_bandwidth_mbps=migration_config.get('network_bandwidth_mbps', 100),
                maintenance_window_hours=migration_config.get('maintenance_window_hours', 4),
                rollback_requirement=migration_config.get('rollback_requirement', True),
                data_sensitivity=migration_config.get('data_sensitivity', 'confidential')
            )
            
            # Initialize security manager
            self.security_manager = get_security_manager(self.migration_id)
            security_context = self.security_manager.create_security_context(
                source_account_id=self.source_config['account_id'],
                target_account_id=self.target_config['account_id'],
                source_region=self.source_config['region'],
                target_region=self.target_config['region'],
                data_classification=self.migration_context.data_sensitivity
            )
            
            # Initialize monitoring
            self.monitor = get_monitor(self.migration_id)
            self.monitor.add_progress_callback(self._on_progress_update)
            self.monitor.add_alert_callback(self._on_alert)
            self.monitor.add_recommendation_callback(self._on_recommendation)
            
            # Initialize performance optimizer
            self.optimizer = PerformanceOptimizer(self.monitor)
            
            # Collect database metrics
            db_metrics = ai_orchestrator.collect_database_metrics(
                self.source_config['db_identifier']
            )
            
            # Get AI strategy recommendation
            strategy_recommendation = ai_orchestrator.recommend_migration_strategy(
                db_metrics, self.migration_context
            )
            
            self.selected_strategy = strategy_recommendation.strategy
            self.ai_recommendations = {
                'strategy': strategy_recommendation,
                'optimized_parameters': ai_orchestrator.optimize_migration_parameters(
                    strategy_recommendation.strategy, db_metrics, self.migration_context
                ),
                'failure_prediction': ai_orchestrator.predict_failure_risk(
                    db_metrics, self.migration_context, strategy_recommendation.strategy
                )
            }
            
            # Update status
            self.status = MigrationStatus.PREPARING
            
            return {
                'migration_id': self.migration_id,
                'status': self.status.value,
                'selected_strategy': self.selected_strategy.value,
                'ai_recommendations': {
                    'strategy_confidence': strategy_recommendation.confidence,
                    'estimated_downtime_minutes': strategy_recommendation.estimated_downtime_minutes,
                    'risk_level': strategy_recommendation.risk_level.value,
                    'reasoning': strategy_recommendation.reasoning
                },
                'security_context': {
                    'threat_level': security_context.threat_level.value,
                    'security_policy': security_context.security_policy.name
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to initialize migration: {e}")
            self.status = MigrationStatus.FAILED
            raise
    
    async def start_migration(self) -> Dict[str, Any]:
        """Start the migration process"""
        try:
            logger.info(f"Starting migration {self.migration_id}")
            
            if self.status != MigrationStatus.PREPARING:
                raise ValueError(f"Migration not ready to start. Current status: {self.status}")
            
            self.start_time = datetime.utcnow()
            self.status = MigrationStatus.IN_PROGRESS
            
            # Start monitoring
            self.monitor.start_monitoring()
            
            # Setup security
            security_config = await self._setup_security()
            
            # Create migration engine
            self.current_engine = migration_engine_factory.create_engine(
                strategy=self.selected_strategy,
                migration_id=self.migration_id,
                source_config=self.source_config,
                target_config=self.target_config
            )
            
            # Add progress callback
            self.current_engine.add_progress_callback(self._on_migration_progress)
            
            # Execute migration in background
            migration_result = await self.current_engine.execute_migration()
            
            # Handle result
            if migration_result.success:
                self.status = MigrationStatus.COMPLETED
                self.end_time = datetime.utcnow()
                logger.info(f"Migration {self.migration_id} completed successfully")
            else:
                self.status = MigrationStatus.FAILED
                logger.error(f"Migration {self.migration_id} failed")
            
            return {
                'migration_id': self.migration_id,
                'status': self.status.value,
                'result': {
                    'success': migration_result.success,
                    'total_duration_seconds': migration_result.total_duration_seconds,
                    'downtime_seconds': migration_result.downtime_seconds,
                    'tables_migrated': migration_result.tables_migrated,
                    'rows_migrated': migration_result.rows_migrated,
                    'errors': migration_result.errors,
                    'warnings': migration_result.warnings
                }
            }
            
        except Exception as e:
            logger.error(f"Migration failed: {e}")
            self.status = MigrationStatus.FAILED
            self.end_time = datetime.utcnow()
            raise
    
    async def _setup_security(self) -> Dict[str, Any]:
        """Setup security for the migration"""
        try:
            # Setup cross-account access
            cross_account_config = self.security_manager.setup_cross_account_access()
            
            # Setup network security
            network_config = self.security_manager.setup_network_security()
            
            # Setup encryption
            encryption_config = self.security_manager.setup_encryption()
            
            return {
                'cross_account': cross_account_config,
                'network': network_config,
                'encryption': encryption_config
            }
            
        except Exception as e:
            logger.error(f"Security setup failed: {e}")
            raise
    
    def _on_progress_update(self, progress: MigrationProgress):
        """Handle migration progress updates"""
        try:
            self.progress_history.append(progress)
            
            # Emit real-time update via SocketIO
            socketio.emit('migration_progress', {
                'migration_id': self.migration_id,
                'status': progress.status.value,
                'percentage': progress.percentage,
                'current_table': progress.current_table,
                'tables_completed': progress.tables_completed,
                'total_tables': progress.total_tables,
                'rows_migrated': progress.rows_migrated,
                'current_phase': progress.current_phase,
                'estimated_completion': progress.estimated_completion.isoformat() if progress.estimated_completion else None
            }, room=f'migration_{self.migration_id}')
            
        except Exception as e:
            logger.error(f"Error handling progress update: {e}")
    
    def _on_migration_progress(self, progress: MigrationProgress):
        """Handle migration engine progress updates"""
        self._on_progress_update(progress)
    
    def _on_alert(self, alert):
        """Handle monitoring alerts"""
        try:
            self.alerts_history.append(alert)
            
            # Emit alert via SocketIO
            socketio.emit('migration_alert', {
                'migration_id': self.migration_id,
                'alert_id': alert.alert_id,
                'level': alert.level.value,
                'title': alert.title,
                'message': alert.message,
                'timestamp': alert.timestamp.isoformat(),
                'resolution_actions': alert.resolution_actions
            }, room=f'migration_{self.migration_id}')
            
            # Auto-optimize if critical alert
            if alert.level.value == 'critical' and self.optimizer:
                try:
                    current_metrics = self.monitor.get_current_metrics()
                    optimizations = self.optimizer.optimize_migration_parameters(current_metrics)
                    if optimizations:
                        logger.info(f"Applied auto-optimizations: {optimizations}")
                except Exception as e:
                    logger.error(f"Auto-optimization failed: {e}")
            
        except Exception as e:
            logger.error(f"Error handling alert: {e}")
    
    def _on_recommendation(self, recommendation):
        """Handle performance recommendations"""
        try:
            self.recommendations_history.append(recommendation)
            
            # Emit recommendation via SocketIO
            socketio.emit('migration_recommendation', {
                'migration_id': self.migration_id,
                'recommendation_id': recommendation.recommendation_id,
                'priority': recommendation.priority,
                'title': recommendation.title,
                'description': recommendation.description,
                'actions': recommendation.actions,
                'confidence': recommendation.confidence,
                'timestamp': recommendation.timestamp.isoformat()
            }, room=f'migration_{self.migration_id}')
            
        except Exception as e:
            logger.error(f"Error handling recommendation: {e}")
    
    async def cancel_migration(self) -> Dict[str, Any]:
        """Cancel the migration"""
        try:
            logger.info(f"Cancelling migration {self.migration_id}")
            
            if self.current_engine:
                self.current_engine.cancel_migration()
            
            self.status = MigrationStatus.ROLLING_BACK
            
            # Cleanup resources
            await self._cleanup()
            
            self.status = MigrationStatus.ROLLED_BACK
            self.end_time = datetime.utcnow()
            
            return {
                'migration_id': self.migration_id,
                'status': self.status.value,
                'message': 'Migration cancelled and rolled back successfully'
            }
            
        except Exception as e:
            logger.error(f"Error cancelling migration: {e}")
            raise
    
    async def _cleanup(self):
        """Cleanup migration resources"""
        try:
            # Stop monitoring
            if self.monitor:
                self.monitor.stop_monitoring()
                cleanup_monitor(self.migration_id)
            
            # Cleanup security resources
            if self.security_manager:
                self.security_manager.cleanup_security_resources()
                cleanup_security_manager(self.migration_id)
            
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
    
    def get_status(self) -> Dict[str, Any]:
        """Get current migration status"""
        try:
            status_data = {
                'migration_id': self.migration_id,
                'status': self.status.value,
                'start_time': self.start_time.isoformat() if self.start_time else None,
                'end_time': self.end_time.isoformat() if self.end_time else None,
                'selected_strategy': self.selected_strategy.value if self.selected_strategy else None,
                'progress_history': [
                    {
                        'status': p.status.value,
                        'percentage': p.percentage,
                        'current_phase': p.current_phase,
                        'timestamp': p.start_time.isoformat()
                    }
                    for p in self.progress_history[-10:]  # Last 10 progress updates
                ],
                'recent_alerts': len(self.alerts_history),
                'recent_recommendations': len(self.recommendations_history)
            }
            
            # Add current metrics if monitoring is active
            if self.monitor:
                performance_summary = self.monitor.get_performance_summary()
                status_data['performance'] = performance_summary
            
            return status_data
            
        except Exception as e:
            logger.error(f"Error getting migration status: {e}")
            return {'migration_id': self.migration_id, 'status': 'unknown', 'error': str(e)}

# Web Routes
@app.route('/')
def index():
    """Main dashboard page"""
    return render_template('dashboard.html')

@app.route('/real-time-migration')
def real_time_migration():
    """Real-time migration dashboard"""
    return render_template('real_time_migration_dashboard.html')

@app.route('/api/migrations', methods=['GET'])
def get_migrations():
    """Get all migrations"""
    try:
        migrations = []
        for migration_id, migration_data in active_migrations.items():
            manager = migration_data.get('manager')
            if manager:
                status = manager.get_status()
                migrations.append(status)
        
        return jsonify({
            'success': True,
            'migrations': migrations
        })
        
    except Exception as e:
        logger.error(f"Error getting migrations: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/migrations', methods=['POST'])
def create_migration():
    """Create a new migration"""
    try:
        migration_config = request.json
        
        # Generate migration ID
        migration_id = str(uuid.uuid4())
        
        # Create migration manager
        manager = MigrationManager(migration_id)
        
        # Initialize migration
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            result = loop.run_until_complete(manager.initialize_migration(migration_config))
        finally:
            loop.close()
        
        # Store migration
        active_migrations[migration_id] = {
            'manager': manager,
            'config': migration_config,
            'created_at': datetime.utcnow()
        }
        
        return jsonify({
            'success': True,
            'migration': result
        })
        
    except Exception as e:
        logger.error(f"Error creating migration: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/migrations/<migration_id>/start', methods=['POST'])
def start_migration(migration_id: str):
    """Start a migration"""
    try:
        if migration_id not in active_migrations:
            return jsonify({
                'success': False,
                'error': 'Migration not found'
            }), 404
        
        manager = active_migrations[migration_id]['manager']
        
        # Start migration in background thread
        def run_migration():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                loop.run_until_complete(manager.start_migration())
            except Exception as e:
                logger.error(f"Migration execution error: {e}")
            finally:
                loop.close()
        
        migration_thread = threading.Thread(target=run_migration)
        migration_thread.daemon = True
        migration_thread.start()
        
        migration_threads[migration_id] = migration_thread
        
        return jsonify({
            'success': True,
            'message': 'Migration started',
            'migration_id': migration_id
        })
        
    except Exception as e:
        logger.error(f"Error starting migration: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/migrations/<migration_id>/cancel', methods=['POST'])
def cancel_migration(migration_id: str):
    """Cancel a migration"""
    try:
        if migration_id not in active_migrations:
            return jsonify({
                'success': False,
                'error': 'Migration not found'
            }), 404
        
        manager = active_migrations[migration_id]['manager']
        
        # Cancel migration
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            result = loop.run_until_complete(manager.cancel_migration())
        finally:
            loop.close()
        
        return jsonify({
            'success': True,
            'result': result
        })
        
    except Exception as e:
        logger.error(f"Error cancelling migration: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/migrations/<migration_id>/status', methods=['GET'])
def get_migration_status(migration_id: str):
    """Get migration status"""
    try:
        if migration_id not in active_migrations:
            return jsonify({
                'success': False,
                'error': 'Migration not found'
            }), 404
        
        manager = active_migrations[migration_id]['manager']
        status = manager.get_status()
        
        return jsonify({
            'success': True,
            'status': status
        })
        
    except Exception as e:
        logger.error(f"Error getting migration status: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/migrations/<migration_id>/metrics', methods=['GET'])
def get_migration_metrics(migration_id: str):
    """Get migration metrics"""
    try:
        if migration_id not in active_migrations:
            return jsonify({
                'success': False,
                'error': 'Migration not found'
            }), 404
        
        manager = active_migrations[migration_id]['manager']
        
        if not manager.monitor:
            return jsonify({
                'success': False,
                'error': 'Monitoring not initialized'
            }), 400
        
        current_metrics = manager.monitor.get_current_metrics()
        recent_alerts = manager.monitor.get_recent_alerts(60)  # Last hour
        recent_recommendations = manager.monitor.get_recent_recommendations(60)
        
        return jsonify({
            'success': True,
            'metrics': {
                'current_metrics': current_metrics,
                'alerts': [
                    {
                        'level': alert.level.value,
                        'title': alert.title,
                        'message': alert.message,
                        'timestamp': alert.timestamp.isoformat()
                    }
                    for alert in recent_alerts
                ],
                'recommendations': [
                    {
                        'priority': rec.priority,
                        'title': rec.title,
                        'description': rec.description,
                        'actions': rec.actions,
                        'timestamp': rec.timestamp.isoformat()
                    }
                    for rec in recent_recommendations
                ]
            }
        })
        
    except Exception as e:
        logger.error(f"Error getting migration metrics: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

# SocketIO Events
@socketio.on('connect')
def handle_connect():
    """Handle client connection"""
    logger.info(f"Client connected: {request.sid}")
    emit('connected', {'message': 'Connected to ZDIMP'})

@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection"""
    logger.info(f"Client disconnected: {request.sid}")

@socketio.on('join_migration')
def handle_join_migration(data):
    """Join migration room for real-time updates"""
    migration_id = data.get('migration_id')
    if migration_id:
        join_room(f'migration_{migration_id}')
        emit('joined_migration', {'migration_id': migration_id})
        logger.info(f"Client {request.sid} joined migration {migration_id}")

@socketio.on('leave_migration')
def handle_leave_migration(data):
    """Leave migration room"""
    migration_id = data.get('migration_id')
    if migration_id:
        leave_room(f'migration_{migration_id}')
        emit('left_migration', {'migration_id': migration_id})
        logger.info(f"Client {request.sid} left migration {migration_id}")

# Error Handlers
@app.errorhandler(404)
def not_found_error(error):
    return jsonify({
        'success': False,
        'error': 'Resource not found'
    }), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({
        'success': False,
        'error': 'Internal server error'
    }), 500

# Application startup
def create_app():
    """Create and configure the Flask application"""
    
    # Validate configuration
    config_errors = config.validate_config()
    if config_errors:
        logger.warning(f"Configuration warnings: {config_errors}")
    
    logger.info(f"ZDIMP application created successfully")
    logger.info(f"Debug mode: {config.debug}")
    logger.info(f"Host: {config.app_host}:{config.app_port}")
    
    return app

if __name__ == '__main__':
    app = create_app()
    
    # Run the application
    socketio.run(
        app,
        host=config.app_host,
        port=config.app_port,
        debug=config.debug,
        allow_unsafe_werkzeug=True  # For development only
    )
