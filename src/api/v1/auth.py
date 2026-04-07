"""
ZDIMP Authentication API
Complete production authentication endpoints
"""

from datetime import datetime, timezone
from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, EmailStr

from src.auth.auth_service import auth_service, get_current_user
from src.database.connection import get_db_session
from src.database.models import User

router = APIRouter()
security = HTTPBearer()


# Request/Response Models
class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "Bearer"
    expires_in: int
    user: dict


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class CreateUserRequest(BaseModel):
    email: EmailStr
    username: str
    full_name: str
    password: str
    roles: List[str] = ["viewer"]
    permissions: List[str] = ["migration:read"]


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


class UserResponse(BaseModel):
    id: str
    email: str
    username: str
    full_name: str
    roles: List[str]
    permissions: List[str]
    is_active: bool
    email_verified: bool
    last_login: Optional[datetime]
    created_at: datetime


@router.post("/login", response_model=LoginResponse)
async def login(
    request: LoginRequest,
    http_request: Request,
    session: AsyncSession = Depends(get_db_session)
):
    """Authenticate user and return access token"""
    
    # Get client information
    client_ip = http_request.client.host if http_request.client else None
    user_agent = http_request.headers.get("user-agent")
    
    # Authenticate user
    user = await auth_service.authenticate_user(
        email=request.email,
        password=request.password,
        session=session,
        ip_address=client_ip,
        user_agent=user_agent
    )
    
    if not user:
        raise HTTPException(
            status_code=401,
            detail={
                "message": "Invalid email or password",
                "type": "authentication_failed",
                "code": "INVALID_CREDENTIALS"
            }
        )
    
    # Create tokens
    access_token = auth_service.create_access_token(user)
    refresh_token = auth_service.create_refresh_token(str(user.id))
    
    # Return response
    return LoginResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=auth_service.settings.security.access_token_expire_minutes * 60,
        user={
            "id": str(user.id),
            "email": user.email,
            "username": user.username,
            "full_name": user.full_name,
            "roles": user.roles or [],
            "permissions": user.permissions or []
        }
    )


@router.post("/refresh", response_model=LoginResponse)
async def refresh_token(
    request: RefreshTokenRequest,
    session: AsyncSession = Depends(get_db_session)
):
    """Refresh access token using refresh token"""
    
    try:
        # Verify refresh token
        payload = auth_service.verify_token(request.refresh_token)
        
        if payload.get("type") != "refresh":
            raise HTTPException(
                status_code=401,
                detail="Invalid refresh token"
            )
        
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(
                status_code=401,
                detail="Invalid refresh token payload"
            )
        
        # Get user
        from sqlalchemy import select
        result = await session.execute(
            select(User).where(User.id == user_id, User.is_active == True)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise HTTPException(
                status_code=401,
                detail="User not found"
            )
        
        # Create new tokens
        access_token = auth_service.create_access_token(user)
        new_refresh_token = auth_service.create_refresh_token(str(user.id))
        
        return LoginResponse(
            access_token=access_token,
            refresh_token=new_refresh_token,
            expires_in=auth_service.settings.security.access_token_expire_minutes * 60,
            user={
                "id": str(user.id),
                "email": user.email,
                "username": user.username,
                "full_name": user.full_name,
                "roles": user.roles or [],
                "permissions": user.permissions or []
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=401,
            detail="Invalid refresh token"
        )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """Get current user information"""
    
    return UserResponse(
        id=str(current_user.id),
        email=current_user.email,
        username=current_user.username,
        full_name=current_user.full_name,
        roles=current_user.roles or [],
        permissions=current_user.permissions or [],
        is_active=current_user.is_active,
        email_verified=current_user.email_verified,
        last_login=current_user.last_login,
        created_at=current_user.created_at
    )


@router.post("/users", response_model=UserResponse)
async def create_user(
    request: CreateUserRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session)
):
    """Create new user (admin only)"""
    
    # Check permissions
    if not await auth_service.check_permission(current_user, "user:create"):
        raise HTTPException(
            status_code=403,
            detail="Permission 'user:create' required"
        )
    
    # Create user
    user = await auth_service.create_user(
        email=request.email,
        username=request.username,
        full_name=request.full_name,
        password=request.password,
        roles=request.roles,
        permissions=request.permissions,
        created_by=current_user.email,
        session=session
    )
    
    return UserResponse(
        id=str(user.id),
        email=user.email,
        username=user.username,
        full_name=user.full_name,
        roles=user.roles or [],
        permissions=user.permissions or [],
        is_active=user.is_active,
        email_verified=user.email_verified,
        last_login=user.last_login,
        created_at=user.created_at
    )


@router.get("/users", response_model=List[UserResponse])
async def list_users(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    skip: int = 0,
    limit: int = 100
):
    """List all users (admin only)"""
    
    # Check permissions
    if not await auth_service.check_permission(current_user, "user:read"):
        raise HTTPException(
            status_code=403,
            detail="Permission 'user:read' required"
        )
    
    # Get users
    from sqlalchemy import select
    result = await session.execute(
        select(User)
        .where(User.is_active == True)
        .offset(skip)
        .limit(limit)
        .order_by(User.created_at.desc())
    )
    users = result.scalars().all()
    
    return [
        UserResponse(
            id=str(user.id),
            email=user.email,
            username=user.username,
            full_name=user.full_name,
            roles=user.roles or [],
            permissions=user.permissions or [],
            is_active=user.is_active,
            email_verified=user.email_verified,
            last_login=user.last_login,
            created_at=user.created_at
        )
        for user in users
    ]


@router.post("/change-password")
async def change_password(
    request: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session)
):
    """Change user password"""
    
    # Change password
    success = await auth_service.change_password(
        user=current_user,
        old_password=request.current_password,
        new_password=request.new_password,
        session=session
    )
    
    if success:
        return {"message": "Password changed successfully"}
    else:
        raise HTTPException(
            status_code=400,
            detail="Failed to change password"
        )


@router.post("/logout")
async def logout(current_user: User = Depends(get_current_user)):
    """Logout user (token invalidation would be handled by client)"""
    
    # In a production system, you would:
    # 1. Add token to blacklist
    # 2. Log logout event
    # 3. Clear any session data
    
    return {"message": "Logged out successfully"}


@router.get("/permissions")
async def get_available_permissions(current_user: User = Depends(get_current_user)):
    """Get list of available permissions"""
    
    # Check if user can view permissions
    if not await auth_service.check_role(current_user, "admin"):
        raise HTTPException(
            status_code=403,
            detail="Admin role required"
        )
    
    return {
        "permissions": [
            # Migration permissions
            "migration:create",
            "migration:read", 
            "migration:update",
            "migration:delete",
            "migration:execute",
            
            # User management permissions
            "user:create",
            "user:read",
            "user:update", 
            "user:delete",
            
            # System permissions
            "system:configure",
            "system:monitor",
            "system:audit",
            "system:backup",
            
            # Database permissions
            "database:connect",
            "database:configure",
            "database:monitor"
        ],
        "roles": [
            {
                "name": "admin",
                "description": "Full system access",
                "permissions": ["*"]
            },
            {
                "name": "operator", 
                "description": "Migration operations",
                "permissions": [
                    "migration:create", "migration:read", "migration:update", 
                    "migration:execute", "database:connect", "system:monitor"
                ]
            },
            {
                "name": "viewer",
                "description": "Read-only access",
                "permissions": ["migration:read", "system:monitor"]
            }
        ]
    }


@router.get("/validate-token")
async def validate_token(current_user: User = Depends(get_current_user)):
    """Validate current token"""
    
    return {
        "valid": True,
        "user_id": str(current_user.id),
        "email": current_user.email,
        "roles": current_user.roles or [],
        "permissions": current_user.permissions or []
    }
