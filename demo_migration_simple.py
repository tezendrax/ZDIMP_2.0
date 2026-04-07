"""
Simple Demo Migration System
Standalone demo migration with static data - No external dependencies required
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from typing import Dict, Any, List
import asyncio
import json
import logging
import sys
import time
import random
from datetime import datetime
from uuid import uuid4

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="ZDIMP Demo Migration",
    description="Zero Downtime Intelligent Migration Platform - Demo Version",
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

# Store active migrations
active_migrations: Dict[str, Dict[str, Any]] = {}

# Demo data sources
DEMO_DATA = {
    "users": [
        {"id": 1, "name": "John Doe", "email": "john@example.com", "city": "New York", "age": 30},
        {"id": 2, "name": "Jane Smith", "email": "jane@example.com", "city": "Los Angeles", "age": 25},
        {"id": 3, "name": "Bob Johnson", "email": "bob@example.com", "city": "Chicago", "age": 35},
        {"id": 4, "name": "Alice Brown", "email": "alice@example.com", "city": "Houston", "age": 28},
        {"id": 5, "name": "Charlie Wilson", "email": "charlie@example.com", "city": "Phoenix", "age": 42},
    ],
    "products": [
        {"id": 1, "name": "Laptop", "price": 999.99, "category": "Electronics", "stock": 50},
        {"id": 2, "name": "Phone", "price": 699.99, "category": "Electronics", "stock": 100},
        {"id": 3, "name": "Book", "price": 19.99, "category": "Education", "stock": 200},
        {"id": 4, "name": "Chair", "price": 149.99, "category": "Furniture", "stock": 75},
        {"id": 5, "name": "Table", "price": 299.99, "category": "Furniture", "stock": 30},
    ],
    "orders": [
        {"id": 1, "user_id": 1, "product_id": 1, "quantity": 1, "total": 999.99, "status": "completed"},
        {"id": 2, "user_id": 2, "product_id": 2, "quantity": 2, "total": 1399.98, "status": "pending"},
        {"id": 3, "user_id": 3, "product_id": 3, "quantity": 5, "total": 99.95, "status": "completed"},
        {"id": 4, "user_id": 4, "product_id": 4, "quantity": 1, "total": 149.99, "status": "shipped"},
        {"id": 5, "user_id": 5, "product_id": 5, "quantity": 1, "total": 299.99, "status": "completed"},
    ],
    "weather": [
        {"city": "New York", "temperature": 72, "humidity": 65, "condition": "Sunny", "wind_speed": 10},
        {"city": "Los Angeles", "temperature": 78, "humidity": 45, "condition": "Clear", "wind_speed": 5},
        {"city": "Chicago", "temperature": 68, "humidity": 70, "condition": "Cloudy", "wind_speed": 15},
        {"city": "Houston", "temperature": 85, "humidity": 80, "condition": "Hot", "wind_speed": 8},
        {"city": "Phoenix", "temperature": 95, "humidity": 25, "condition": "Very Hot", "wind_speed": 12},
    ],
    "crypto": [
        {"symbol": "BTC", "name": "Bitcoin", "price": 45000.00, "change": 2.5, "volume": 1000000},
        {"symbol": "ETH", "name": "Ethereum", "price": 3200.00, "change": 1.8, "volume": 800000},
        {"symbol": "ADA", "name": "Cardano", "price": 0.45, "change": -0.5, "volume": 500000},
        {"symbol": "SOL", "name": "Solana", "price": 95.00, "change": 3.2, "volume": 300000},
        {"symbol": "DOT", "name": "Polkadot", "price": 25.00, "change": 1.1, "volume": 200000},
    ]
}

@app.get("/")
async def root():
    """Serve the demo migration dashboard"""
    return FileResponse("templates/demo_migration_dashboard.html")

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "ZDIMP Demo Migration",
        "version": "2.0.0",
        "timestamp": datetime.now().isoformat()
    }

@app.post("/api/v1/demo-migration/create")
async def create_demo_migration(background_tasks: BackgroundTasks):
    """Create a new demo migration with static data transfer"""
    try:
        migration_id = str(uuid4())
        
        # Initialize migration data
        migration_data = {
            "migration_id": migration_id,
            "status": "initializing",
            "progress_percentage": 0.0,
            "source_records": 0,
            "target_records": 0,
            "records_per_second": 0.0,
            "start_time": datetime.now(),
            "is_running": True,
            "current_phase": "initializing",
            "total_records": 25,  # Total records across all data types
            "migrated_records": 0,
            "cpu_usage": 0.0,
            "memory_usage": 0.0,
            "network_io": 0.0,
            "errors_count": 0,
            "warnings_count": 0,
            "data_transfer_rate": 0.0,
            "current_data_type": "users",
            "migrated_data": {
                "users": [],
                "products": [],
                "orders": [],
                "weather": [],
                "crypto": []
            }
        }
        
        active_migrations[migration_id] = migration_data
        
        # Start migration in background
        background_tasks.add_task(run_demo_migration, migration_id)
        
        return {
            "status": "success",
            "migration_id": migration_id,
            "message": "Demo migration created and started",
            "stream_url": f"/api/v1/demo-migration/{migration_id}/stream",
            "migration_data": migration_data
        }
    except Exception as e:
        logger.error(f"Error creating demo migration: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/demo-migration/{migration_id}/stream")
async def stream_demo_migration_data(migration_id: str):
    """Stream real-time demo migration data as Server-Sent Events"""
    try:
        if migration_id not in active_migrations:
            raise HTTPException(status_code=404, detail="Migration not found")
        
        async def generate_stream():
            migration_data = active_migrations[migration_id]
            
            try:
                while migration_data["is_running"] and migration_data["progress_percentage"] < 100:
                    # Simulate data transfer
                    await simulate_demo_transfer(migration_data)
                    
                    # Create metrics data
                    metrics = {
                        "migration_id": migration_id,
                        "timestamp": datetime.now().isoformat(),
                        "status": migration_data["status"],
                        "progress_percentage": migration_data["progress_percentage"],
                        "source_records": migration_data["source_records"],
                        "target_records": migration_data["target_records"],
                        "records_per_second": migration_data["records_per_second"],
                        "cpu_usage": migration_data["cpu_usage"],
                        "memory_usage": migration_data["memory_usage"],
                        "network_io": migration_data["network_io"],
                        "errors_count": migration_data["errors_count"],
                        "warnings_count": migration_data["warnings_count"],
                        "data_transfer_rate": migration_data["data_transfer_rate"],
                        "current_phase": migration_data["current_phase"],
                        "current_data_type": migration_data["current_data_type"],
                        "migrated_data": migration_data["migrated_data"],
                        "estimated_completion": calculate_estimated_completion(migration_data)
                    }
                    
                    yield f"data: {json.dumps(metrics)}\n\n"
                    
                    # Check if migration is complete
                    if migration_data["progress_percentage"] >= 100:
                        migration_data["status"] = "completed"
                        migration_data["is_running"] = False
                        metrics["status"] = "completed"
                        yield f"data: {json.dumps(metrics)}\n\n"
                        break
                    
                    await asyncio.sleep(0.5)  # Update every 500ms for faster updates
                    
            except Exception as e:
                logger.error(f"Error in demo migration stream: {e}")
                error_data = {
                    "error": str(e),
                    "migration_id": migration_id,
                    "timestamp": datetime.now().isoformat(),
                    "status": "failed"
                }
                yield f"data: {json.dumps(error_data)}\n\n"
        
        return StreamingResponse(
            generate_stream(),
            media_type="text/plain",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Content-Type": "text/event-stream"
            }
        )
    except Exception as e:
        logger.error(f"Error creating demo migration stream: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def simulate_demo_transfer(migration_data: Dict[str, Any]):
    """Simulate demo data transfer with realistic metrics"""
    try:
        # Update system metrics (simulated)
        migration_data["cpu_usage"] = random.uniform(20, 80)
        migration_data["memory_usage"] = random.uniform(30, 70)
        migration_data["network_io"] = random.uniform(10, 100)
        
        # Determine which data type to migrate next
        data_types = ["users", "products", "orders", "weather", "crypto"]
        current_type = migration_data["current_data_type"]
        current_type_index = data_types.index(current_type)
        
        # Get data for current type
        current_data = DEMO_DATA[current_type]
        migrated_data = migration_data["migrated_data"][current_type]
        
        # Migrate 2-5 records at a time for faster migration
        records_to_migrate = min(random.randint(2, 5), len(current_data) - len(migrated_data))
        
        for i in range(records_to_migrate):
            if len(migrated_data) < len(current_data):
                # Add next record to migrated data
                record = current_data[len(migrated_data)].copy()
                record["migrated_at"] = datetime.now().isoformat()
                migrated_data.append(record)
                migration_data["migrated_records"] += 1
        
        # Update source and target records
        migration_data["source_records"] = migration_data["total_records"]
        migration_data["target_records"] = migration_data["migrated_records"]
        
        # Calculate progress
        migration_data["progress_percentage"] = (migration_data["migrated_records"] / migration_data["total_records"]) * 100
        
        # Calculate records per second
        elapsed_time = (datetime.now() - migration_data["start_time"]).total_seconds()
        if elapsed_time > 0:
            migration_data["records_per_second"] = migration_data["migrated_records"] / elapsed_time
        
        # Calculate data transfer rate (KB/s)
        migration_data["data_transfer_rate"] = migration_data["records_per_second"] * 0.5  # Simulate 0.5KB per record
        
        # Update phase based on progress
        if migration_data["progress_percentage"] < 20:
            migration_data["current_phase"] = "initializing"
        elif migration_data["progress_percentage"] < 40:
            migration_data["current_phase"] = "migrating_users"
        elif migration_data["progress_percentage"] < 60:
            migration_data["current_phase"] = "migrating_products"
        elif migration_data["progress_percentage"] < 80:
            migration_data["current_phase"] = "migrating_orders"
        elif migration_data["progress_percentage"] < 95:
            migration_data["current_phase"] = "migrating_weather"
        else:
            migration_data["current_phase"] = "migrating_crypto"
        
        # Move to next data type if current one is complete
        if len(migrated_data) >= len(current_data) and current_type_index < len(data_types) - 1:
            migration_data["current_data_type"] = data_types[current_type_index + 1]
        
        # Simulate occasional errors/warnings
        if random.random() < 0.05:  # 5% chance of error
            migration_data["errors_count"] += 1
        if random.random() < 0.1:  # 10% chance of warning
            migration_data["warnings_count"] += 1
        
        # Update status
        if migration_data["progress_percentage"] >= 100:
            migration_data["status"] = "completed"
        elif migration_data["progress_percentage"] > 0:
            migration_data["status"] = "in_progress"
            
    except Exception as e:
        logger.error(f"Error in demo transfer simulation: {e}")
        migration_data["errors_count"] += 1

def calculate_estimated_completion(migration_data: Dict[str, Any]) -> str:
    """Calculate estimated completion time"""
    if migration_data["records_per_second"] > 0:
        remaining_records = migration_data["total_records"] - migration_data["migrated_records"]
        estimated_seconds = remaining_records / migration_data["records_per_second"]
        completion_time = datetime.now().timestamp() + estimated_seconds
        return datetime.fromtimestamp(completion_time).isoformat()
    return datetime.now().isoformat()

@app.get("/api/v1/demo-migration/{migration_id}/status")
async def get_demo_migration_status(migration_id: str):
    """Get current status of a demo migration"""
    try:
        if migration_id not in active_migrations:
            raise HTTPException(status_code=404, detail="Migration not found")
        
        migration_data = active_migrations[migration_id]
        
        return {
            "status": "success",
            "migration_data": migration_data
        }
    except Exception as e:
        logger.error(f"Error getting demo migration status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/demo-migration/{migration_id}/stop")
async def stop_demo_migration(migration_id: str):
    """Stop a running demo migration"""
    try:
        if migration_id not in active_migrations:
            raise HTTPException(status_code=404, detail="Migration not found")
        
        migration_data = active_migrations[migration_id]
        migration_data["is_running"] = False
        migration_data["status"] = "stopped"
        
        return {
            "status": "success",
            "migration_id": migration_id,
            "message": "Demo migration stopped"
        }
    except Exception as e:
        logger.error(f"Error stopping demo migration: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/demo-migration/active")
async def get_active_demo_migrations():
    """Get list of active demo migrations"""
    try:
        active_list = []
        for migration_id, data in active_migrations.items():
            active_list.append({
                "migration_id": migration_id,
                "status": data["status"],
                "progress_percentage": data["progress_percentage"],
                "current_phase": data["current_phase"],
                "start_time": data["start_time"].isoformat()
            })
        
        return {
            "status": "success",
            "active_migrations": active_list,
            "count": len(active_list)
        }
    except Exception as e:
        logger.error(f"Error getting active demo migrations: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/demo-migration/demo-data")
async def get_demo_data():
    """Get sample demo data - INSTANT LOADING"""
    try:
        # Return data immediately without any delays
        return {
            "status": "success",
            "demo_data": DEMO_DATA,
            "total_records": sum(len(data) for data in DEMO_DATA.values()),
            "data_types": list(DEMO_DATA.keys()),
            "loading_time": "instant",
            "message": "Demo data loaded instantly - ready for migration!"
        }
    except Exception as e:
        logger.error(f"Error getting demo data: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def run_demo_migration(migration_id: str):
    """Background task to run demo migration"""
    try:
        migration_data = active_migrations[migration_id]
        migration_data["status"] = "in_progress"
        
        # Let the streaming handle the actual migration simulation
        # This is just a placeholder for the background task
        while migration_data["is_running"] and migration_data["progress_percentage"] < 100:
            await asyncio.sleep(1)
            
    except Exception as e:
        logger.error(f"Error in background demo migration: {e}")
        if migration_id in active_migrations:
            active_migrations[migration_id]["status"] = "failed"
            active_migrations[migration_id]["is_running"] = False

if __name__ == "__main__":
    import uvicorn
    print("="*60)
    print("ZDIMP Demo Migration System")
    print("="*60)
    print("Starting server...")
    print("Dashboard: http://localhost:8000")
    print("API Docs: http://localhost:8000/docs")
    print("Health Check: http://localhost:8000/health")
    print("="*60)
    
    uvicorn.run(
        "demo_migration_simple:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
