"""
ZDIMP Authentication Middleware
JWT-based authentication with enhanced security
"""

from typing import Dict, Any, Optional
from datetime import datetime, timedelta
import jwt
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import structlog

from src.config.settings import get_settings

logger = structlog.get_logger(__name__)

security = HTTPBearer()


async def require_authentication(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Dict[str, Any]:
    """
    Dependency to require valid JWT authentication
    """
    try:
        settings = get_settings()
        
        # Decode JWT token
        payload = jwt.decode(
            credentials.credentials,
            settings.security.secret_key.get_secret_value(),
            algorithms=[settings.security.algorithm]
        )
        
        # Check expiration
        exp = payload.get('exp')
        if exp and datetime.utcfromtimestamp(exp) < datetime.utcnow():
            raise HTTPException(
                status_code=401,
                detail="Token has expired"
            )
        
        # Extract user information
        user_data = {
            "user_id": payload.get("sub"),
            "username": payload.get("username"),
            "email": payload.get("email"),
            "roles": payload.get("roles", []),
            "permissions": payload.get("permissions", [])
        }
        
        logger.debug(
            "Authentication successful",
            user_id=user_data["user_id"],
            username=user_data["username"]
        )
        
        return user_data
        
    except jwt.ExpiredSignatureError:
        logger.warning("Token expired during authentication")
        raise HTTPException(
            status_code=401,
            detail="Token has expired"
        )
    except jwt.JWTError as e:
        logger.warning("JWT validation failed", error=str(e))
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication token"
        )
    except Exception as e:
        logger.error("Authentication error", error=str(e))
        raise HTTPException(
            status_code=401,
            detail="Authentication failed"
        )


async def require_permission(required_permission: str):
    """
    Dependency factory to require specific permission
    """
    async def permission_checker(
        current_user: Dict[str, Any] = Depends(require_authentication)
    ) -> Dict[str, Any]:
        user_permissions = current_user.get("permissions", [])
        
        if required_permission not in user_permissions:
            logger.warning(
                "Permission denied",
                user_id=current_user.get("user_id"),
                required_permission=required_permission,
                user_permissions=user_permissions
            )
            raise HTTPException(
                status_code=403,
                detail=f"Permission '{required_permission}' required"
            )
        
        return current_user
    
    return permission_checker


async def require_role(required_role: str):
    """
    Dependency factory to require specific role
    """
    async def role_checker(
        current_user: Dict[str, Any] = Depends(require_authentication)
    ) -> Dict[str, Any]:
        user_roles = current_user.get("roles", [])
        
        if required_role not in user_roles:
            logger.warning(
                "Role requirement not met",
                user_id=current_user.get("user_id"),
                required_role=required_role,
                user_roles=user_roles
            )
            raise HTTPException(
                status_code=403,
                detail=f"Role '{required_role}' required"
            )
        
        return current_user
    
    return role_checker


def create_access_token(user_data: Dict[str, Any]) -> str:
    """
    Create JWT access token
    """
    settings = get_settings()
    
    # Token payload
    payload = {
        "sub": user_data["user_id"],
        "username": user_data["username"],
        "email": user_data["email"],
        "roles": user_data.get("roles", []),
        "permissions": user_data.get("permissions", []),
        "iat": datetime.utcnow(),
        "exp": datetime.utcnow() + timedelta(minutes=settings.security.access_token_expire_minutes)
    }
    
    # Create token
    token = jwt.encode(
        payload,
        settings.security.secret_key.get_secret_value(),
        algorithm=settings.security.algorithm
    )
    
    logger.info(
        "Access token created",
        user_id=user_data["user_id"],
        username=user_data["username"]
    )
    
    return token


def create_refresh_token(user_id: str) -> str:
    """
    Create JWT refresh token
    """
    settings = get_settings()
    
    payload = {
        "sub": user_id,
        "type": "refresh",
        "iat": datetime.utcnow(),
        "exp": datetime.utcnow() + timedelta(days=settings.security.refresh_token_expire_days)
    }
    
    token = jwt.encode(
        payload,
        settings.security.secret_key.get_secret_value(),
        algorithm=settings.security.algorithm
    )
    
    return token


async def optional_authentication(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False))
) -> Optional[Dict[str, Any]]:
    """
    Optional authentication dependency - returns None if no token provided
    """
    if not credentials:
        return None
    
    try:
        return await require_authentication(credentials)
    except HTTPException:
        return None
