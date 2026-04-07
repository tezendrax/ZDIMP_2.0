"""
ZDIMP Backup API
Production backup and recovery endpoints
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel

from src.auth.auth_service import get_current_user, auth_service
from src.database.models import User
from src.backup.backup_service import backup_service

router = APIRouter()


# Request/Response Models
class CreateBackupRequest(BaseModel):
    backup_name: Optional[str] = None
    include_user_data: bool = True
    include_configuration: bool = True
    include_application: bool = True
    include_database: bool = True


class RestoreRequest(BaseModel):
    backup_name: str
    components: Optional[List[str]] = None
    confirm_restore: bool = False


class BackupResponse(BaseModel):
    backup_name: str
    status: str
    created_at: str
    size_bytes: Optional[int] = None
    components: Dict[str, Any]


@router.get("/list")
async def list_backups(
    current_user: User = Depends(get_current_user)
):
    """List all available backups"""
    
    if not await auth_service.check_permission(current_user, "system:backup"):
        raise HTTPException(
            status_code=403,
            detail="Permission 'system:backup' required"
        )
    
    backups = await backup_service.list_backups()
    
    return {
        "backups": backups,
        "total": len(backups),
        "storage_location": str(backup_service.backup_dir)
    }


@router.post("/create")
async def create_backup(
    request: CreateBackupRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user)
):
    """Create a new system backup"""
    
    if not await auth_service.check_permission(current_user, "system:backup"):
        raise HTTPException(
            status_code=403,
            detail="Permission 'system:backup' required"
        )
    
    # Start backup in background
    backup_name = request.backup_name or f"manual_backup_{int(datetime.now().timestamp())}"
    
    async def run_backup():
        try:
            result = await backup_service.create_full_backup(backup_name)
            # In production, you might store the result or send notifications
            print(f"Backup completed: {result}")
        except Exception as e:
            # In production, you would log this and possibly send alerts
            print(f"Backup failed: {e}")
    
    background_tasks.add_task(run_backup)
    
    return {
        "message": "Backup started",
        "backup_name": backup_name,
        "status": "in_progress",
        "started_by": current_user.email,
        "started_at": datetime.now(timezone.utc).isoformat()
    }


@router.post("/restore")
async def restore_from_backup(
    request: RestoreRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user)
):
    """Restore system from backup"""
    
    if not await auth_service.check_permission(current_user, "system:backup"):
        raise HTTPException(
            status_code=403,
            detail="Permission 'system:backup' required"
        )
    
    # Additional safety check
    if not request.confirm_restore:
        raise HTTPException(
            status_code=400,
            detail="Restore operation must be confirmed by setting confirm_restore=true"
        )
    
    # Check if backup exists
    backups = await backup_service.list_backups()
    backup_exists = any(b["backup_name"] == request.backup_name for b in backups)
    
    if not backup_exists:
        raise HTTPException(
            status_code=404,
            detail=f"Backup '{request.backup_name}' not found"
        )
    
    # Start restore in background
    async def run_restore():
        try:
            result = await backup_service.restore_from_backup(
                backup_name=request.backup_name,
                components=request.components
            )
            # In production, you would store the result and send notifications
            print(f"Restore completed: {result}")
        except Exception as e:
            # In production, you would log this and send alerts
            print(f"Restore failed: {e}")
    
    background_tasks.add_task(run_restore)
    
    return {
        "message": "Restore started", 
        "backup_name": request.backup_name,
        "components": request.components or ["all"],
        "status": "in_progress",
        "started_by": current_user.email,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "warning": "System may be temporarily unavailable during restore"
    }


@router.get("/status/{backup_name}")
async def get_backup_status(
    backup_name: str,
    current_user: User = Depends(get_current_user)
):
    """Get status of a specific backup"""
    
    if not await auth_service.check_permission(current_user, "system:backup"):
        raise HTTPException(
            status_code=403,
            detail="Permission 'system:backup' required"
        )
    
    # Find backup in list
    backups = await backup_service.list_backups()
    backup = next((b for b in backups if b["backup_name"] == backup_name), None)
    
    if not backup:
        raise HTTPException(
            status_code=404,
            detail=f"Backup '{backup_name}' not found"
        )
    
    return backup


@router.delete("/delete/{backup_name}")
async def delete_backup(
    backup_name: str,
    current_user: User = Depends(get_current_user)
):
    """Delete a backup"""
    
    if not await auth_service.check_permission(current_user, "system:backup"):
        raise HTTPException(
            status_code=403,
            detail="Permission 'system:backup' required"
        )
    
    # Check if backup exists
    backup_file = backup_service.backup_dir / f"{backup_name}.tar.gz"
    
    if not backup_file.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Backup '{backup_name}' not found"
        )
    
    try:
        # Delete backup file
        backup_file.unlink()
        
        return {
            "message": "Backup deleted successfully",
            "backup_name": backup_name,
            "deleted_by": current_user.email,
            "deleted_at": datetime.now(timezone.utc).isoformat()
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete backup: {str(e)}"
        )


@router.post("/cleanup")
async def cleanup_old_backups(
    retention_days: int = 30,
    current_user: User = Depends(get_current_user)
):
    """Clean up old backups based on retention policy"""
    
    if not await auth_service.check_permission(current_user, "system:backup"):
        raise HTTPException(
            status_code=403,
            detail="Permission 'system:backup' required"
        )
    
    if retention_days < 1:
        raise HTTPException(
            status_code=400,
            detail="Retention days must be at least 1"
        )
    
    try:
        result = await backup_service.cleanup_old_backups(retention_days)
        
        return {
            "message": "Backup cleanup completed",
            "retention_days": retention_days,
            "deleted_backups": result["deleted_backups"],
            "total_deleted": result["total_deleted"],
            "total_size_freed_mb": result["total_size_freed_bytes"] / (1024 * 1024),
            "cleanup_by": current_user.email,
            "cleanup_at": result["cleanup_date"]
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Backup cleanup failed: {str(e)}"
        )


@router.get("/storage/info")
async def get_backup_storage_info(
    current_user: User = Depends(get_current_user)
):
    """Get backup storage information"""
    
    if not await auth_service.check_permission(current_user, "system:backup"):
        raise HTTPException(
            status_code=403,
            detail="Permission 'system:backup' required"
        )
    
    import os
    import psutil
    
    # Get storage information
    backup_dir = backup_service.backup_dir
    
    # Calculate total backup size
    total_backup_size = 0
    backup_count = 0
    
    for backup_file in backup_dir.glob("*.tar.gz"):
        total_backup_size += backup_file.stat().st_size
        backup_count += 1
    
    # Get disk usage for backup directory
    disk_usage = psutil.disk_usage(str(backup_dir))
    
    return {
        "backup_directory": str(backup_dir),
        "total_backups": backup_count,
        "total_backup_size_bytes": total_backup_size,
        "total_backup_size_mb": total_backup_size / (1024 * 1024),
        "total_backup_size_gb": total_backup_size / (1024 * 1024 * 1024),
        "disk_usage": {
            "total_gb": disk_usage.total / (1024 * 1024 * 1024),
            "used_gb": disk_usage.used / (1024 * 1024 * 1024),
            "free_gb": disk_usage.free / (1024 * 1024 * 1024),
            "used_percent": (disk_usage.used / disk_usage.total) * 100
        },
        "recommendations": {
            "cleanup_suggested": total_backup_size > (1024 * 1024 * 1024),  # > 1GB
            "disk_space_warning": (disk_usage.free / disk_usage.total) < 0.1  # < 10% free
        }
    }


@router.get("/schedule")
async def get_backup_schedule(
    current_user: User = Depends(get_current_user)
):
    """Get backup schedule configuration"""
    
    if not await auth_service.check_permission(current_user, "system:backup"):
        raise HTTPException(
            status_code=403,
            detail="Permission 'system:backup' required"
        )
    
    # In production, this would come from configuration
    return {
        "enabled": True,
        "frequency": "daily",
        "time": "02:00",
        "timezone": "UTC",
        "retention_days": 30,
        "components": ["database", "application", "configuration", "user_data"],
        "next_backup": "2024-01-02T02:00:00Z",
        "last_backup": "2024-01-01T02:00:00Z"
    }


@router.post("/test")
async def test_backup_system(
    current_user: User = Depends(get_current_user)
):
    """Test backup system functionality"""
    
    if not await auth_service.check_permission(current_user, "system:backup"):
        raise HTTPException(
            status_code=403,
            detail="Permission 'system:backup' required"
        )
    
    try:
        # Test backup directory access
        backup_dir = backup_service.backup_dir
        test_file = backup_dir / "test_backup_access.txt"
        
        # Write test file
        with open(test_file, "w") as f:
            f.write("Backup system test")
        
        # Read test file
        with open(test_file, "r") as f:
            content = f.read()
        
        # Delete test file
        test_file.unlink()
        
        # Test checksum calculation
        import tempfile
        with tempfile.NamedTemporaryFile(mode="w", delete=False) as tmp:
            tmp.write("test content for checksum")
            tmp_path = tmp.name
        
        checksum = backup_service.calculate_file_checksum(tmp_path)
        os.unlink(tmp_path)
        
        return {
            "status": "success",
            "tests": {
                "directory_access": "passed",
                "file_operations": "passed", 
                "checksum_calculation": "passed"
            },
            "backup_directory": str(backup_dir),
            "test_checksum": checksum,
            "tested_by": current_user.email,
            "tested_at": datetime.now(timezone.utc).isoformat()
        }
        
    except Exception as e:
        return {
            "status": "failed",
            "error": str(e),
            "tested_by": current_user.email,
            "tested_at": datetime.now(timezone.utc).isoformat()
        }
