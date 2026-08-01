"""Authentication service for user management and session handling."""

from __future__ import annotations
import bcrypt
import secrets
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from models.user import User
from models.activity_log import ActivityLog
from database.connection import get_db

logger = logging.getLogger(__name__)


class AuthService:
    """Handles authentication, authorization, and session management."""
    
    SESSION_DURATION_HOURS = 24
    TOKEN_LENGTH = 32
    
    @classmethod
    def hash_password(cls, password: str) -> str:
        """Hash a password using bcrypt."""
        salt = bcrypt.gensalt(rounds=12)
        return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
    
    @classmethod
    def verify_password(cls, password: str, password_hash: str) -> bool:
        """Verify a password against its hash."""
        try:
            return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))
        except Exception:
            return False
    
    @classmethod
    def generate_token(cls) -> str:
        """Generate a secure random session token."""
        return secrets.token_urlsafe(cls.TOKEN_LENGTH)
    
    @classmethod
    def hash_token(cls, token: str) -> str:
        """Hash a token for storage."""
        return cls.hash_password(token)
    
    @classmethod
    def authenticate(cls, username: str, password: str) -> Optional[Dict[str, Any]]:
        """Authenticate user with username/email and password."""
        user = User.find_by_username(username)
        if not user:
            user = User.find_by_email(username)
        
        if not user or not user.is_active:
            logger.warning(f"Failed login attempt for: {username}")
            return None
        
        if not cls.verify_password(password, user.password_hash):
            logger.warning(f"Invalid password for user: {user.username}")
            ActivityLog.log_action(
                user_id=user.id,
                action="login_failed",
                entity_type="user",
                entity_id=user.id,
                new_values={"reason": "invalid_password\