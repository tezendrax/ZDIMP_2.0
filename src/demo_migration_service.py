"""
ZDIMP Demo Migration Service
Real-time migration demonstration with cost-effective data sources
"""

import asyncio
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import HTMLResponse
import sqlite3
import pandas as pd
from demo_data_sources import demo_data_sources, free_api_sources, MigrationMetrics
import logging

logger = logging.getLogger(__name__)

class DemoMigrationService:
    """Service for handling demo migrations with real-time data"""
    
    def __init__(self):
        self.active_migrations = {}
        self.websocket_connections = []
        self.migration_history = []
        
    async def initialize_demo_databases(self):
        """Initialize demo databases with sample data"""
        try:
            await demo_data_sources.generate_sample_databases()
            logger.info("Demo databases initialized successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize demo databases: {e}")
            return False
    
    async def start_demo_migration(
        self, 
        migration_id: str, 
        source_config: Dict[str, Any], 
        target_config: Dict[str, Any],
        strategy: str = "demo"
    ) -> Dict[str, Any]:
        """Start a demo migration"""
        
        try:
            # Create migration record
            migration = {
                "migration_id": migration_id,
                "source_config": source_config,
                "target_config": target_config,
                "strategy": strategy,
                "status": "starting",
                "started_at": datetime.now().isoformat(),
                "progress": 0,
                "records_migrated": 0,
                "total_records": 0,
                "errors": [],
                "warnings": []
            }
            
            self.active_migrations[migration_id] = migration
            self.migration_history.append(migration)
            
            # Start migration process
            asyncio.create_task(self._run_demo_migration(migration_id))
            
            return {
                "success": True,
                "migration_id": migration_id,
                "status": "started",
                "message": "Demo migration started successfully"
            }
            
        except Exception as e:
            logger.error(f"Failed to start demo migration: {e}")
            raise HTTPException(status_code=500, detail=f"Failed to start migration: {str(e)}")
    
    async def _run_demo_migration(self, migration_id: str):
        """Run the actual demo migration process"""
        
        migration = self.active_migrations.get(migration_id)
        if not migration:
            return
        
        try:
            migration["status"] = "running"
            
            # Get initial counts
            source_conn = sqlite3.connect('demo_source.db')
            target_conn = sqlite3.connect('demo_target.db')
            
            source_cursor = source_conn.cursor()
            target_cursor = target_conn.cursor()
            
            # Count total records
            source_cursor.execute('SELECT COUNT(*) FROM users')
            users_count = source_cursor.fetchone()[0]
            
            source_cursor.execute('SELECT COUNT(*) FROM orders')
            orders_count = source_cursor.fetchone()[0]
            
            source_cursor.execute('SELECT COUNT(*) FROM products')
            products_count = source_cursor.fetchone()[0]
            
            total_records = users_count + orders_count + products_count
            migration["total_records"] = total_records
            
            source_conn.close()
            target_conn.close()
            
            # Simulate migration process
            start_time = time.time()
            migration_duration = 300  # 5 minutes for demo
            
            while migration["status"] == "running":
                current_time = time.time()
                elapsed_time = current_time - start_time
                
                # Calculate progress
                progress = min(100, (elapsed_time / migration_duration) * 100)
                migration["progress"] = progress
                
                # Get current metrics
                metrics = await demo_data_sources.get_real_time_metrics(migration_id)
                migration["records_migrated"] = metrics.target_records
                
                # Simulate occasional errors and warnings
                if random.random() < 0.1:  # 10% chance of error
                    error = {
                        "timestamp": datetime.now().isoformat(),
                        "message": f"Temporary connection issue to {random.choice(['source', 'target'])} database",
                        "severity": "warning"
                    }
                    migration["warnings"].append(error)
                
                if random.random() < 0.05:  # 5% chance of error
                    error = {
                        "timestamp": datetime.now().isoformat(),
                        "message": f"Failed to migrate record {random.randint(1, 1000)}",
                        "severity": "error"
                    }
                    migration["errors"].append(error)
                
                # Update migration status
                if progress >= 100:
                    migration["status"] = "completed"
                    migration["completed_at"] = datetime.now().isoformat()
                    migration["duration_seconds"] = elapsed_time
                elif elapsed_time > migration_duration:
                    migration["status"] = "completed"
                    migration["completed_at"] = datetime.now().isoformat()
                    migration["duration_seconds"] = elapsed_time
                
                # Broadcast update to WebSocket connections
                await self._broadcast_migration_update(migration_id)
                
                # Simulate actual data migration
                if progress < 100:
                    await demo_data_sources._simulate_data_migration()
                
                await asyncio.sleep(2)  # Update every 2 seconds
                
        except Exception as e:
            logger.error(f"Error in demo migration {migration_id}: {e}")
            migration["status"] = "failed"
            migration["error"] = str(e)
            migration["failed_at"] = datetime.now().isoformat()
            await self._broadcast_migration_update(migration_id)
    
    async def get_migration_status(self, migration_id: str) -> Dict[str, Any]:
        """Get current migration status"""
        
        migration = self.active_migrations.get(migration_id)
        if not migration:
            raise HTTPException(status_code=404, detail="Migration not found")
        
        # Get real-time metrics
        metrics = await demo_data_sources.get_real_time_metrics(migration_id)
        
        return {
            "migration_id": migration_id,
            "status": migration["status"],
            "progress": migration["progress"],
            "records_migrated": migration["records_migrated"],
            "total_records": migration["total_records"],
            "started_at": migration["started_at"],
            "completed_at": migration.get("completed_at"),
            "duration_seconds": migration.get("duration_seconds"),
            "errors": migration["errors"],
            "warnings": migration["warnings"],
            "metrics": {
                "records_per_second": metrics.records_per_second,
                "lag_seconds": metrics.lag_seconds,
                "cpu_usage": metrics.cpu_usage,
                "memory_usage": metrics.memory_usage,
                "network_io": metrics.network_io,
                "errors_count": metrics.errors_count,
                "warnings_count": metrics.warnings_count
            }
        }
    
    async def get_migration_history(self) -> List[Dict[str, Any]]:
        """Get migration history"""
        return self.migration_history
    
    async def stop_migration(self, migration_id: str) -> Dict[str, Any]:
        """Stop a running migration"""
        
        migration = self.active_migrations.get(migration_id)
        if not migration:
            raise HTTPException(status_code=404, detail="Migration not found")
        
        if migration["status"] == "running":
            migration["status"] = "stopped"
            migration["stopped_at"] = datetime.now().isoformat()
            await self._broadcast_migration_update(migration_id)
            
            return {
                "success": True,
                "message": "Migration stopped successfully"
            }
        else:
            return {
                "success": False,
                "message": "Migration is not running"
            }
    
    async def get_database_stats(self) -> Dict[str, Any]:
        """Get database statistics"""
        
        try:
            source_conn = sqlite3.connect('demo_source.db')
            target_conn = sqlite3.connect('demo_target.db')
            
            source_cursor = source_conn.cursor()
            target_cursor = target_conn.cursor()
            
            # Source database stats
            source_cursor.execute('SELECT COUNT(*) FROM users')
            source_users = source_cursor.fetchone()[0]
            
            source_cursor.execute('SELECT COUNT(*) FROM orders')
            source_orders = source_cursor.fetchone()[0]
            
            source_cursor.execute('SELECT COUNT(*) FROM products')
            source_products = source_cursor.fetchone()[0]
            
            # Target database stats
            target_cursor.execute('SELECT COUNT(*) FROM users')
            target_users = target_cursor.fetchone()[0]
            
            target_cursor.execute('SELECT COUNT(*) FROM orders')
            target_orders = target_cursor.fetchone()[0]
            
            target_cursor.execute('SELECT COUNT(*) FROM products')
            target_products = target_cursor.fetchone()[0]
            
            source_conn.close()
            target_conn.close()
            
            return {
                "source_database": {
                    "users": source_users,
                    "orders": source_orders,
                    "products": source_products,
                    "total": source_users + source_orders + source_products
                },
                "target_database": {
                    "users": target_users,
                    "orders": target_orders,
                    "products": target_products,
                    "total": target_users + target_orders + target_products
                },
                "migration_progress": {
                    "users": (target_users / source_users * 100) if source_users > 0 else 0,
                    "orders": (target_orders / source_orders * 100) if source_orders > 0 else 0,
                    "products": (target_products / source_products * 100) if source_products > 0 else 0,
                    "overall": ((target_users + target_orders + target_products) / 
                               (source_users + source_orders + source_products) * 100) 
                               if (source_users + source_orders + source_products) > 0 else 0
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting database stats: {e}")
            return {
                "error": str(e),
                "source_database": {"users": 0, "orders": 0, "products": 0, "total": 0},
                "target_database": {"users": 0, "orders": 0, "products": 0, "total": 0},
                "migration_progress": {"users": 0, "orders": 0, "products": 0, "overall": 0}
            }
    
    async def get_real_time_data(self) -> Dict[str, Any]:
        """Get real-time data from various sources"""
        
        try:
            # Get weather data
            weather_data = await free_api_sources.get_weather_data()
            
            # Get crypto prices
            crypto_data = await free_api_sources.get_crypto_prices()
            
            # Get news data
            news_data = await free_api_sources.get_news_data()
            
            # Get system metrics
            import psutil
            system_metrics = {
                "cpu_percent": psutil.cpu_percent(interval=1),
                "memory_percent": psutil.virtual_memory().percent,
                "disk_usage": psutil.disk_usage('/').percent,
                "network_io": psutil.net_io_counters()._asdict()
            }
            
            return {
                "weather": weather_data,
                "crypto": crypto_data,
                "news": news_data,
                "system": system_metrics,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error getting real-time data: {e}")
            return {
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    async def add_websocket_connection(self, websocket: WebSocket):
        """Add a WebSocket connection for real-time updates"""
        await websocket.accept()
        self.websocket_connections.append(websocket)
        logger.info(f"WebSocket connection added. Total connections: {len(self.websocket_connections)}")
    
    async def remove_websocket_connection(self, websocket: WebSocket):
        """Remove a WebSocket connection"""
        if websocket in self.websocket_connections:
            self.websocket_connections.remove(websocket)
        logger.info(f"WebSocket connection removed. Total connections: {len(self.websocket_connections)}")
    
    async def _broadcast_migration_update(self, migration_id: str):
        """Broadcast migration update to all WebSocket connections"""
        
        migration = self.active_migrations.get(migration_id)
        if not migration:
            return
        
        # Get real-time metrics
        metrics = await demo_data_sources.get_real_time_metrics(migration_id)
        
        update_data = {
            "type": "migration_update",
            "migration_id": migration_id,
            "status": migration["status"],
            "progress": migration["progress"],
            "records_migrated": migration["records_migrated"],
            "total_records": migration["total_records"],
            "metrics": {
                "records_per_second": metrics.records_per_second,
                "lag_seconds": metrics.lag_seconds,
                "cpu_usage": metrics.cpu_usage,
                "memory_usage": metrics.memory_usage,
                "network_io": metrics.network_io,
                "errors_count": metrics.errors_count,
                "warnings_count": metrics.warnings_count
            },
            "timestamp": datetime.now().isoformat()
        }
        
        # Send to all connected clients
        disconnected = []
        for websocket in self.websocket_connections:
            try:
                await websocket.send_text(json.dumps(update_data))
            except Exception as e:
                logger.error(f"Error sending WebSocket update: {e}")
                disconnected.append(websocket)
        
        # Remove disconnected clients
        for websocket in disconnected:
            await self.remove_websocket_connection(websocket)

# Global service instance
demo_migration_service = DemoMigrationService()
