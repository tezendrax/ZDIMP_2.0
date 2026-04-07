"""
ZDIMP Production Authentication Service
Secure authentication and authorization for production deployment
"""

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any, List
import jwt
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
import structlog

from src.database.models import User, AuditLog, APIKey
from src.database.connection import get_db_session
from src.config.settings import get_settings

logger = structlog.get_logger(__name__)

security = HTTPBearer()


class AuthenticationService:
    """Production authentication service"""
    
    def __init__(self):
        self.settings = get_settings()
        
    def hash_password(self, password: str, salt: str) -> str:
        """Hash password with salt using PBKDF2"""
        return hashlib.pbkdf2_hmac(
            'sha256',
            password.encode('utf-8'),
            salt.encode('utf-8'),
            100000  # 100k iterations
        ).hex()
    
    def verify_password(self, password: str, salt: str, password_hash: str) -> bool:
        """Verify password against hash"""
        return self.hash_password(password, salt) == password_hash
    
    def generate_salt(self) -> str:
        """Generate cryptographically secure salt"""
        return secrets.token_hex(32)
    
    def create_access_token(self, user: User) -> str:
        """Create JWT access token"""
        payload = {
            "sub": str(user.id),
            "email": user.email,
            "username": user.username,
            "roles": user.roles or [],
            "permissions": user.permissions or [],
            "iat": datetime.utcnow(),
            "exp": datetime.utcnow() + timedelta(minutes=self.settings.security.access_token_expire_minutes)
        }
        
        return jwt.encode(
            payload,
            self.settings.security.secret_key.get_secret_value(),
            algorithm=self.settings.security.algorithm
        )
    
    def create_refresh_token(self, user_id: str) -> str:
        """Create JWT refresh token"""
        payload = {
            "sub": user_id,
            "type": "refresh",
            "iat": datetime.utcnow(),
            "exp": datetime.utcnow() + timedelta(days=self.settings.security.refresh_token_expire_days)
        }
        
        return jwt.encode(
            payload,
            self.settings.security.secret_key.get_secret_value(),
            algorithm=self.settings.security.algorithm
        )
    
    def verify_token(self, token: str) -> Dict[str, Any]:
        """Verify JWT token and return payload"""
        try:
            payload = jwt.decode(
                token,
                self.settings.security.secret_key.get_secret_value(),
                algorithms=[self.settings.security.algorithm]
            )
            
            # Check expiration
            exp = payload.get('exp')
            if exp and datetime.utcfromtimestamp(exp) < datetime.utcnow():
                raise HTTPException(status_code=401, detail="Token has expired")
            
            return payload
            
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="Token has expired")
        except jwt.JWTError:
            raise HTTPException(status_code=401, detail="Invalid token")
    
    async def authenticate_user(
        self, 
        email: str, 
        password: str, 
        session: AsyncSession,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> Optional[User]:
        """Authenticate user with email and password"""
        try:
            # Get user by email
            result = await session.execute(
                select(User).where(User.email == email, User.is_active == True)
            )
            user = result.scalar_one_or_none()
            
            if not user:
                await self.log_auth_event(
                    session, "LOGIN_FAILED", email, 
                    "User not found", ip_address, user_agent, False
                )
                return None
            
            # Check if account is locked
            if user.locked_until and user.locked_until > datetime.now(timezone.utc):
                await self.log_auth_event(
                    session, "LOGIN_BLOCKED", email,
                    "Account locked", ip_address, user_agent, False
                )
                raise HTTPException(
                    status_code=423, 
                    detail=f"Account locked until {user.locked_until}"
                )
            
            # Verify password
            if not self.verify_password(password, user.salt, user.password_hash):
                # Increment failed attempts
                user.failed_login_attempts = (user.failed_login_attempts or 0) + 1
                
                # Lock account if too many failures
                if user.failed_login_attempts >= self.settings.security.max_login_attempts:
                    user.locked_until = datetime.now(timezone.utc) + timedelta(
                        minutes=self.settings.security.lockout_duration_minutes
                    )
                    await self.log_auth_event(
                        session, "ACCOUNT_LOCKED", email,
                        f"Account locked after {user.failed_login_attempts} failed attempts",
                        ip_address, user_agent, False
                    )
                
                await session.commit()
                
                await self.log_auth_event(
                    session, "LOGIN_FAILED", email,
                    "Invalid password", ip_address, user_agent, False
                )
                return None
            
            # Successful login - reset failed attempts
            user.failed_login_attempts = 0
            user.locked_until = None
            user.last_login = datetime.now(timezone.utc)
            
            await session.commit()
            
            await self.log_auth_event(
                session, "LOGIN_SUCCESS", email,
                "Successful login", ip_address, user_agent, True
            )
            
            return user
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error("Authentication error", error=str(e), email=email)
            await self.log_auth_event(
                session, "LOGIN_ERROR", email,
                f"Authentication error: {str(e)}", ip_address, user_agent, False
            )
            raise HTTPException(status_code=500, detail="Authentication failed")
    
    async def get_current_user(
        self,
        credentials: HTTPAuthorizationCredentials = Depends(security),
        session: AsyncSession = Depends(get_db_session)
    ) -> User:
        """Get current authenticated user"""
        try:
            # Verify token
            payload = self.verify_token(credentials.credentials)
            user_id = payload.get("sub")
            
            if not user_id:
                raise HTTPException(status_code=401, detail="Invalid token payload")
            
            # Get user from database
            result = await session.execute(
                select(User).where(User.id == user_id, User.is_active == True)
            )
            user = result.scalar_one_or_none()
            
            if not user:
                raise HTTPException(status_code=401, detail="User not found")
            
            return user
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error("Get current user error", error=str(e))
            raise HTTPException(status_code=401, detail="Authentication failed")
    
    async def check_permission(
        self,
        user: User,
        required_permission: str
    ) -> bool:
        """Check if user has required permission"""
        if not user.permissions:
            return False
        
        return required_permission in user.permissions
    
    async def check_role(
        self,
        user: User,
        required_role: str
    ) -> bool:
        """Check if user has required role"""
        if not user.roles:
            return False
        
        return required_role in user.roles
    
    async def require_permission(self, permission: str):
        """Dependency factory for permission checking"""
        async def permission_checker(
            current_user: User = Depends(self.get_current_user)
        ) -> User:
            if not await self.check_permission(current_user, permission):
                raise HTTPException(
                    status_code=403,
                    detail=f"Permission '{permission}' required"
                )
            return current_user
        
        return permission_checker
    
    async def require_role(self, role: str):
        """Dependency factory for role checking"""
        async def role_checker(
            current_user: User = Depends(self.get_current_user)
        ) -> User:
            if not await self.check_role(current_user, role):
                raise HTTPException(
                    status_code=403,
                    detail=f"Role '{role}' required"
                )
            return current_user
        
        return role_checker
    
    async def create_user(
        self,
        email: str,
        username: str,
        full_name: str,
        password: str,
        roles: List[str],
        permissions: List[str],
        created_by: str,
        session: AsyncSession
    ) -> User:
        """Create new user"""
        try:
            # Check if user already exists
            result = await session.execute(
                select(User).where(
                    (User.email == email) | (User.username == username)
                )
            )
            existing_user = result.scalar_one_or_none()
            
            if existing_user:
                raise HTTPException(
                    status_code=400,
                    detail="User with this email or username already exists"
                )
            
            # Generate password hash
            salt = self.generate_salt()
            password_hash = self.hash_password(password, salt)
            
            # Create user
            user = User(
                email=email,
                username=username,
                full_name=full_name,
                password_hash=password_hash,
                salt=salt,
                roles=roles,
                permissions=permissions,
                created_by=created_by,
                password_changed_at=datetime.now(timezone.utc)
            )
            
            session.add(user)
            await session.commit()
            await session.refresh(user)
            
            logger.info("User created", email=email, username=username, created_by=created_by)
            
            return user
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error("User creation error", error=str(e), email=email)
            raise HTTPException(status_code=500, detail="User creation failed")
    
    async def change_password(
        self,
        user: User,
        old_password: str,
        new_password: str,
        session: AsyncSession
    ) -> bool:
        """Change user password"""
        try:
            # Verify old password
            if not self.verify_password(old_password, user.salt, user.password_hash):
                raise HTTPException(status_code=400, detail="Invalid current password")
            
            # Generate new password hash
            new_salt = self.generate_salt()
            new_password_hash = self.hash_password(new_password, new_salt)
            
            # Update user
            user.password_hash = new_password_hash
            user.salt = new_salt
            user.password_changed_at = datetime.now(timezone.utc)
            
            await session.commit()
            
            logger.info("Password changed", user_id=str(user.id), email=user.email)
            
            return True
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error("Password change error", error=str(e), user_id=str(user.id))
            raise HTTPException(status_code=500, detail="Password change failed")
    
    async def log_auth_event(
        self,
        session: AsyncSession,
        action: str,
        user_identifier: str,
        details: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        success: bool = True
    ):
        """Log authentication event for audit"""
        try:
            audit_log = AuditLog(
                action=action,
                resource_type="authentication",
                resource_id=user_identifier,
                user_id=user_identifier,
                ip_address=ip_address,
                user_agent=user_agent,
                details={"message": details},
                success=success
            )
            
            session.add(audit_log)
            await session.commit()
            
        except Exception as e:
            logger.error("Failed to log auth event", error=str(e))


# Global authentication service instance
auth_service = AuthenticationService()


# Dependency functions for FastAPI
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    session: AsyncSession = Depends(get_db_session)
) -> User:
    """FastAPI dependency for getting current user"""
    return await auth_service.get_current_user(credentials, session)


async def require_permission(permission: str):
    """FastAPI dependency factory for permission checking"""
    return await auth_service.require_permission(permission)


async def require_role(role: str):
    """FastAPI dependency factory for role checking"""
    return await auth_service.require_role(role)


# Optional authentication for public endpoints
async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False)),
    session: AsyncSession = Depends(get_db_session)
) -> Optional[User]:
    """Optional authentication dependency"""
    if not credentials:
        return None
    
    try:
        return await auth_service.get_current_user(credentials, session)
    except HTTPException:
        return None
