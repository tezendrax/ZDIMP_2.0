"""
ZDIMP Demo API
FastAPI endpoints for real-time migration demonstration
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Depends
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi import Request
import json
import uuid
from datetime import datetime
from typing import Dict, List, Any, Optional
import logging

from demo_migration_service import demo_migration_service
from demo_data_sources import demo_data_sources, free_api_sources

logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="ZDIMP Demo API",
    description="Real-time migration demonstration with cost-effective data sources",
    version="2.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Templates
templates = Jinja2Templates(directory="templates")

@app.on_event("startup")
async def startup_event():
    """Initialize demo databases on startup"""
    logger.info("Initializing demo migration service...")
    success = await demo_migration_service.initialize_demo_databases()
    if success:
        logger.info("Demo migration service initialized successfully")
    else:
        logger.error("Failed to initialize demo migration service")

@app.get("/", response_class=HTMLResponse)
async def demo_dashboard(request: Request):
    """Serve the demo dashboard"""
    return templates.TemplateResponse("demo_dashboard.html", {"request": request})

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "service": "ZDIMP Demo API",
        "version": "2.0.0"
    }

@app.post("/api/v1/demo/initialize")
async def initialize_demo():
    """Initialize demo databases"""
    try:
        success = await demo_migration_service.initialize_demo_databases()
        if success:
            return {
                "success": True,
                "message": "Demo databases initialized successfully"
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to initialize demo databases")
    except Exception as e:
        logger.error(f"Error initializing demo: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/demo/migrations/start")
async def start_demo_migration(
    source_config: Dict[str, Any],
    target_config: Dict[str, Any],
    strategy: str = "demo"
):
    """Start a demo migration"""
    try:
        migration_id = str(uuid.uuid4())
        
        result = await demo_migration_service.start_demo_migration(
            migration_id=migration_id,
            source_config=source_config,
            target_config=target_config,
            strategy=strategy
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Error starting demo migration: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/demo/migrations/{migration_id}/status")
async def get_migration_status(migration_id: str):
    """Get migration status"""
    try:
        status = await demo_migration_service.get_migration_status(migration_id)
        return status
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting migration status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/demo/migrations")
async def get_migration_history():
    """Get migration history"""
    try:
        history = await demo_migration_service.get_migration_history()
        return {"migrations": history}
    except Exception as e:
        logger.error(f"Error getting migration history: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/demo/migrations/{migration_id}/stop")
async def stop_migration(migration_id: str):
    """Stop a migration"""
    try:
        result = await demo_migration_service.stop_migration(migration_id)
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error stopping migration: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/demo/database/stats")
async def get_database_stats():
    """Get database statistics"""
    try:
        stats = await demo_migration_service.get_database_stats()
        return stats
    except Exception as e:
        logger.error(f"Error getting database stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/demo/real-time-data")
async def get_real_time_data():
    """Get real-time data from various sources"""
    try:
        data = await demo_migration_service.get_real_time_data()
        return data
    except Exception as e:
        logger.error(f"Error getting real-time data: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/demo/metrics")
async def get_system_metrics():
    """Get system metrics"""
    try:
        import psutil
        import time
        
        # Get system metrics
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        network = psutil.net_io_counters()
        
        # Get process metrics
        process = psutil.Process()
        process_memory = process.memory_info()
        
        return {
            "system": {
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "memory_available_gb": memory.available / (1024**3),
                "memory_total_gb": memory.total / (1024**3),
                "disk_percent": disk.percent,
                "disk_free_gb": disk.free / (1024**3),
                "disk_total_gb": disk.total / (1024**3),
                "network_bytes_sent": network.bytes_sent,
                "network_bytes_recv": network.bytes_recv,
                "network_packets_sent": network.packets_sent,
                "network_packets_recv": network.packets_recv
            },
            "process": {
                "memory_rss_mb": process_memory.rss / (1024**2),
                "memory_vms_mb": process_memory.vms / (1024**2),
                "cpu_percent": process.cpu_percent(),
                "num_threads": process.num_threads(),
                "create_time": process.create_time()
            },
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting system metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.websocket("/ws/migration/{migration_id}")
async def websocket_migration_updates(websocket: WebSocket, migration_id: str):
    """WebSocket endpoint for real-time migration updates"""
    await demo_migration_service.add_websocket_connection(websocket)
    
    try:
        while True:
            # Send periodic updates
            status = await demo_migration_service.get_migration_status(migration_id)
            await websocket.send_text(json.dumps(status))
            await asyncio.sleep(2)  # Update every 2 seconds
            
    except WebSocketDisconnect:
        await demo_migration_service.remove_websocket_connection(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await demo_migration_service.remove_websocket_connection(websocket)

@app.websocket("/ws/real-time")
async def websocket_real_time_data(websocket: WebSocket):
    """WebSocket endpoint for real-time data updates"""
    await demo_migration_service.add_websocket_connection(websocket)
    
    try:
        while True:
            # Get real-time data
            data = await demo_migration_service.get_real_time_data()
            await websocket.send_text(json.dumps(data))
            await asyncio.sleep(5)  # Update every 5 seconds
            
    except WebSocketDisconnect:
        await demo_migration_service.remove_websocket_connection(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await demo_migration_service.remove_websocket_connection(websocket)

@app.get("/api/v1/demo/sample-data")
async def get_sample_data():
    """Get sample data for demonstration"""
    try:
        # Get sample data from databases
        import sqlite3
        
        source_conn = sqlite3.connect('demo_source.db')
        target_conn = sqlite3.connect('demo_target.db')
        
        source_cursor = source_conn.cursor()
        target_cursor = target_conn.cursor()
        
        # Get sample users
        source_cursor.execute('SELECT * FROM users LIMIT 10')
        source_users = source_cursor.fetchall()
        
        target_cursor.execute('SELECT * FROM users LIMIT 10')
        target_users = target_cursor.fetchall()
        
        # Get sample orders
        source_cursor.execute('SELECT * FROM orders LIMIT 10')
        source_orders = source_cursor.fetchall()
        
        target_cursor.execute('SELECT * FROM orders LIMIT 10')
        target_orders = target_cursor.fetchall()
        
        source_conn.close()
        target_conn.close()
        
        return {
            "source_database": {
                "users": [{"id": u[0], "name": u[1], "email": u[2], "city": u[4]} for u in source_users],
                "orders": [{"id": o[0], "user_id": o[1], "product": o[2], "price": o[3]} for o in source_orders]
            },
            "target_database": {
                "users": [{"id": u[0], "name": u[1], "email": u[2], "city": u[4]} for u in target_users],
                "orders": [{"id": o[0], "user_id": o[1], "product": o[2], "price": o[3]} for o in target_orders]
            },
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting sample data: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/demo/performance")
async def get_performance_metrics():
    """Get performance metrics for demonstration"""
    try:
        import time
        import psutil
        
        # Simulate performance metrics
        start_time = time.time()
        
        # CPU and memory usage
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        
        # Simulate migration performance
        migration_metrics = {
            "throughput_records_per_second": 150 + (cpu_percent * 2),  # Simulate based on CPU
            "latency_ms": 50 + (memory.percent * 0.5),  # Simulate based on memory
            "error_rate_percent": max(0, 2 - (cpu_percent / 50)),  # Lower error rate with more CPU
            "cpu_utilization": cpu_percent,
            "memory_utilization": memory.percent,
            "network_throughput_mbps": 100 + (cpu_percent * 1.5),
            "disk_io_ops_per_second": 1000 + (cpu_percent * 10)
        }
        
        return {
            "migration_metrics": migration_metrics,
            "system_health": "excellent" if cpu_percent < 50 and memory.percent < 70 else "good",
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting performance metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
