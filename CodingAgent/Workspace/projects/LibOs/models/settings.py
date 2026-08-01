"""Settings model for application configuration."""
from __future__ import annotations
from datetime import datetime
from typing import Optional, List, Dict, Any, Union
import json
from models.base import ModelBase, ValidationError, NotFoundError
from config.settings import Settings


class Settings(ModelBase):
    """Settings model for persistent application configuration."""
    
    TABLE_NAME = "settings"
    PRIMARY_KEY = "id"
    
    # Setting keys
    KEY_THEME = "theme"
    KEY_LANGUAGE = "language"
    KEY_LOAN_PERIOD_DAYS = "loan_period_days"
    KEY_MAX_RENEWALS = "max_renewals"
    KEY_FINE_RATE_PER_DAY = "fine_rate_per_day"
    KEY_RESERVATION_HOLD_DAYS = "reservation_hold_days"
    KEY_MAX_RESERVATIONS_PER_MEMBER = "max_reservations_per_member"
    KEY_EMAIL_NOTIFICATIONS = "email_notifications"
    KEY_OVERDUE_REMINDER_DAYS = "overdue_reminder_days"
    KEY_AUTO_BACKUP_ENABLED = "auto_backup_enabled"
    KEY_AUTO_BACKUP_INTERVAL_HOURS = "auto_backup_interval_hours"
    KEY_AUTO_BACKUP_RETENTION_DAYS = "auto_backup_retention_days"
    KEY_BACKUP_PATH = "backup_path"
    KEY_LIBRARY_NAME = "library_name"
    KEY_LIBRARY_ADDRESS = "library_address"
    KEY_LIBRARY_PHONE = "library_phone"
    KEY_LIBRARY_EMAIL = "library_email"
    KEY_REQUIRE_PASSWORD_CHANGE_DAYS = "require_password_change_days"
    KEY_SESSION_TIMEOUT_MINUTES = "session_timeout_minutes"
    KEY_MAX_LOGIN_ATTEMPTS = "max_login_attempts"
    KEY_LOCKOUT_DURATION_MINUTES = "lockout_duration_minutes"
    # Default values
    DEFAULTS = {
        KEY_THEME: "system",
        KEY_LANGUAGE: "en",
        KEY_LOAN_PERIOD_DAYS: "14",
        KEY_MAX_RENEWALS: "2",
        KEY_FINE_RATE_PER_DAY: "0.50",
        KEY_RESERVATION_HOLD_DAYS: "3",
        KEY_MAX_RESERVATIONS_PER_MEMBER: "5",
        KEY_EMAIL_NOTIFICATIONS: "true",
        KEY_OVERDUE_REMINDER_DAYS: "3",
        KEY_AUTO_BACKUP_ENABLED: "true",
        KEY_AUTO_BACKUP_INTERVAL_HOURS: "24",
        KEY_AUTO_BACKUP_RETENTION_DAYS: "30",
        KEY_BACKUP_PATH: "",
        KEY_LIBRARY_NAME: "Library Management System",
        KEY_LIBRARY_ADDRESS: "",
        KEY_LIBRARY_PHONE: "",
        KEY_LIBRARY_EMAIL: "",
        KEY_REQUIRE_PASSWORD_CHANGE_DAYS: "90",
        KEY_SESSION_TIMEOUT_MINUTES: "60",
        KEY_MAX_LOGIN_ATTEMPTS: "5",
        KEY_LOCKOUT_DURATION_MINUTES: "15",
    }
    
    # Settings that are encrypted
    ENCRYPTED_KEYS = {
        KEY_LIBRARY_EMAIL,  # Could contain SMTP credentials
        KEY_BACKUP_PATH,    # Could contain sensitive paths
    }
    
    def __init__(
        self,
        key: str,
        value: str,
        description: str = "",
        is_encrypted: bool = False,
        id: Optional[int] = None,
        created_at: Optional[str] = None,
        updated_at: Optional[str] = None
    ):
        self.id = id
        self.key = key
        self.value = value
        self.description = description
        self.is_encrypted = is_encrypted
        self.created_at = created_at
        self.updated_at = updated_at
    
    @classmethod
    def validate(cls, data: Dict[str, Any], is_update: bool = False) -> Dict[str, Any]:
        """Validate settings data."""
        errors = {}
        
        if not is_update:
            if not data.get('key'):
                errors['key'] = 'Setting key is required'
            elif not isinstance(data['key'], str) or len(data['key']) > 100:
                errors['key'] = 'Key must be a string up to 100 characters'
        
        if 'value' in data:
            if not isinstance(data['value'], str):
                errors['value'] = 'Value must be a string'
            elif len(data['value']) > 5000:
                errors['value'] = 'Value too long (max 5000 characters)'
        
        if 'description' in data and data['description']:
            if len(data['description']) > 500:
                errors['description'] = 'Description too long (max 500 characters)'
        
        if errors:
            raise ValidationError(errors)
        
        return data
    
    def to_dict(self, include_relations: bool = False, decrypt: bool = False) -> Dict[str, Any]:
        """Convert to dictionary."""
        value = self.value
        if decrypt and self.is_encrypted:
            try:
                from cryptography.fernet import Fernet
                from config.settings import ConfigManager
                config = ConfigManager()
                key = config.get_encryption_key()
                if key:
                    f = Fernet(key)
                    value = f.decrypt(self.value.encode()).decode()
            except Exception:
                value = "[ENCRYPTED]"
        
        return {
            'id': self.id,
            'key': self.key,
            'value': value,
            'description': self.description,
            'is_encrypted': self.is_encrypted,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }
    
    @classmethod
    def from_row(cls, row: Dict[str, Any]) -> 'Settings':
        """Create instance from database row."""
        return cls(
            id=row['id'],
            key=row['key'],
            value=row['value'],
            description=row['description'],
            is_encrypted=bool(row['is_encrypted']),
            created_at=row['created_at'],
            updated_at=row['updated_at']
        )
    
    @classmethod
    def get_value(cls, key: str, default: Any = None, decrypt: bool = False) -> Any:
        """Get a setting value by key."""
        setting = cls.find_where("key = ?", [key])
        if setting:
            return setting[0].to_dict(decrypt=decrypt)['value']
        return cls.DEFAULTS.get(key, default)
    
    @classmethod
    def get_typed_value(cls, key: str, type_hint: type = str, default: Any = None) -> Any:
        """Get a setting value with type conversion."""
        value = cls.get_value(key)
        if value is None:
            return default
        
        try:
            if type_hint == bool:
                return value.lower() in ('true', '1', 'yes', 'on')
            elif type_hint == int:
                return int(value)
            elif type_hint == float:
                return float(value)
            elif type_hint == list:
                return json.loads(value)
            elif type_hint == dict:
                return json.loads(value)
            return str(value)
        except (ValueError, json.JSONDecodeError):
            return default
    
    @classmethod
    def set_value(cls, key: str, value: Any, description: str = "", encrypt: bool = False) -> 'Settings':
        """Set a setting value."""
        # Convert value to string
        if isinstance(value, (dict, list)):
            str_value = json.dumps(value)
        elif isinstance(value, bool):
            str_value = "true" if value else "false"
        else:
            str_value = str(value)
        
        # Check if exists
        existing = cls.find_where("key = ?", [key])
        if existing:
            setting = existing[0]
            setting.value = str_value
            setting.description = description
            setting.is_encrypted = encrypt or key in cls.ENCRYPTED_KEYS
            setting.updated_at = datetime.utcnow().isoformat()
            setting.save()
            return setting
        else:
            setting = cls(
                key=key,
                value=str_value,
                description=description,
                is_encrypted=encrypt or key in cls.ENCRYPTED_KEYS
            )
            setting.save()
            return setting
    
    @classmethod
    def get_all_settings(cls, decrypt: bool = False) -> Dict[str, Any]:
        """Get all settings as a dictionary."""
        settings = cls.find_all(order_by="key")
        result = {}
        for setting in settings:
            d = setting.to_dict(decrypt=decrypt)
            result[d['key']] = d['value']
        return result
    
    @classmethod
    def initialize_defaults(cls) -> int:
        """Initialize default settings if not present. Returns count created."""
        count = 0
        for key, default_value in cls.DEFAULTS.items():
            existing = cls.find_where("key = ?", [key])
            if not existing:
                setting = cls(
                    key=key,
                    value=str(default_value),
                    description=f"Default setting for {key}",
                    is_encrypted=key in cls.ENCRYPTED_KEYS
                )
                setting.save()
                count += 1
        return count
    
    @classmethod
    def get_loan_policy(cls) -> Dict[str, Any]:
        """Get loan policy settings."""
        return {
            'loan_period_days': cls.get_typed_value(cls.KEY_LOAN_PERIOD_DAYS, int, 14),
            'max_renewals': cls.get_typed_value(cls.KEY_MAX_RENEWALS, int, 2),
            'fine_rate_per_day': cls.get_typed_value(cls.KEY_FINE_RATE_PER_DAY, float, 0.50),
            'reservation_hold_days': cls.get_typed_value(cls.KEY_RESERVATION_HOLD_DAYS, int, 3),
            'max_reservations_per_member': cls.get_typed_value(cls.KEY_MAX_RESERVATIONS_PER_MEMBER, int, 5),
            'overdue_reminder_days': cls.get_typed_value(cls.KEY_OVERDUE_REMINDER_DAYS, int, 3),
        }
    
    @classmethod
    def get_security_policy(cls) -> Dict[str, Any]:
        """Get security policy settings."""
        return {
            'require_password_change_days': cls.get_typed_value(cls.KEY_REQUIRE_PASSWORD_CHANGE_DAYS, int, 90),
            'session_timeout_minutes': cls.get_typed_value(cls.KEY_SESSION_TIMEOUT_MINUTES, int, 60),
            'max_login_attempts': cls.get_typed_value(cls.KEY_MAX_LOGIN_ATTEMPTS, int, 5),
            'lockout_duration_minutes': cls.get_typed_value(cls.KEY_LOCKOUT_DURATION_MINUTES, int, 15),
        }
    
    @classmethod
    def get_notification_settings(cls) -> Dict[str, Any]:
        """Get notification settings."""
        return {
            'email_notifications': cls.get_typed_value(cls.KEY_EMAIL_NOTIFICATIONS, bool, True),
            'overdue_reminder_days': cls.get_typed_value(cls.KEY_OVERDUE_REMINDER_DAYS, int, 3),
        }
    
    @classmethod
    def get_backup_settings(cls) -> Dict[str, Any]:
        """Get backup settings."""
        return {
            'auto_backup_enabled': cls.get_typed_value(cls.KEY_AUTO_BACKUP_ENABLED, bool, True),
            'auto_backup_interval_hours': cls.get_typed_value(cls.KEY_AUTO_BACKUP_INTERVAL_HOURS, int, 24),
            'auto_backup_retention_days': cls.get_typed_value(cls.KEY_AUTO_BACKUP_RETENTION_DAYS, int, 30),
            'backup_path': cls.get_value(cls.KEY_BACKUP_PATH, ""),
        }
    
    @classmethod
    def get_library_info(cls) -> Dict[str, str]:
        """Get library information settings."""
        return {
            'name': cls.get_value(cls.KEY_LIBRARY_NAME, "Library Management System"),
            'address': cls.get_value(cls.KEY_LIBRARY_ADDRESS, ""),
            'phone': cls.get_value(cls.KEY_LIBRARY_PHONE, ""),
            'email': cls.get_value(cls.KEY_LIBRARY_EMAIL, ""),
        }