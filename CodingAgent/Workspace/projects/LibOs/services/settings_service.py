from __future__ import annotations
import json
from typing import Any, Optional, Dict
from cryptography.fernet import Fernet
from models.settings import Settings
from models.base import ValidationError


class SettingsService:
    """Service for managing application settings with encryption support."""
    
    # Default settings with (value, description, is_encrypted)
    DEFAULTS = {
        "app.name": ("LibOs", "Application name", False),
        "app.theme": ("dark", "UI theme (light/dark/system)", False),
        "app.language": ("en", "Interface language", False),
        "loan.default_period_days": (14, "Default loan period in days", False),
        "loan.max_renewals": (2, "Maximum renewals per borrowing", False),
        "loan.max_books_per_member": (5, "Maximum books a member can borrow", False),
        "fine.daily_rate": (0.50, "Daily fine rate for overdue books", False),
        "fine.max_fine_per_book": (50.00, "Maximum fine per book", False),
        "fine.grace_period_days": (0, "Grace period before fines accrue", False),
        "reservation.hold_days": (3, "Days to hold reserved book", False),
        "reservation.max_per_member": (3, "Maximum active reservations per member", False),
        "notification.email_enabled": (False, "Enable email notifications", False),
        "notification.smtp_host": ("", "SMTP server host", False),
        "notification.smtp_port": (587, "SMTP server port", False),
        "notification.smtp_username": ("", "SMTP username", False),
        "notification.smtp_password": ("", "SMTP password", True),
        "notification.from_email": ("", "From email address", False),
        "backup.auto_enabled": (True, "Enable automatic backups", False),
        "backup.interval_hours": (24, "Backup interval in hours", False),
        "backup.retention_count": (10, "Number of backups to retain", False),
        "backup.retention_days": (30, "Days to retain backups", False),
        "security.session_timeout_minutes": (60, "Session timeout in minutes", False),
        "security.password_min_length": (8, "Minimum password length", False),
        "security.require_special_char": (True, "Require special character in password", False),
        "ui.animations_enabled": (True, "Enable UI animations", False),
        "ui.toast_duration_ms": (3000, "Toast notification duration", False),
        "ui.page_size": (25, "Default page size for tables", False),
    }
    
    def __init__(self):
        self._cache: Dict[str, Any] = {}
        self._fernet: Optional[Fernet] = None
        self._load_encryption_key()
        self._load_all()
    
    def _load_encryption_key(self) -> None:
        """Load or generate encryption key for sensitive settings."""
        key_setting = Settings.find_by_key("security.encryption_key")
        if key_setting:
            self._fernet = Fernet(key_setting.value.encode())
        else:
            # Generate new key
            key = Fernet.generate_key()
            self._fernet = Fernet(key)
            Settings(
                key="security.encryption_key",
                value=key.decode(),
                description="Encryption key for sensitive settings",
                is_encrypted=False
            ).save()
    
    def _load_all(self) -> None:
        """Load all settings into cache."""
        for setting in Settings.find_all():
            self._cache[setting.key] = self._decrypt_value(setting)
        # Apply defaults for missing settings
        for key, (default_val, desc, encrypted) in self.DEFAULTS.items():
            if key not in self._cache:
                self.set(key, default_val, desc, encrypted, save=True)
    
    def _decrypt_value(self, setting: Settings) -> Any:
        """Decrypt setting value if encrypted."""
        if setting.is_encrypted and self._fernet:
            try:
                return self._fernet.decrypt(setting.value.encode()).decode()
            except Exception:
                return setting.value
        # Try to parse JSON for complex types
        try:
            return json.loads(setting.value)
        except (json.JSONDecodeError, TypeError):
            # Return as appropriate type
            if setting.value.lower() in ("true", "false"):
                return setting.value.lower() == "true"
            try:
                return int(setting.value)
            except ValueError:
                try:
                    return float(setting.value)
                except ValueError:
                    return setting.value
    
    def _encrypt_value(self, value: Any, encrypted: bool) -> str:
        """Encrypt value if needed, otherwise serialize."""
        if encrypted and self._fernet:
            return self._fernet.encrypt(str(value).encode()).decode()
        if isinstance(value, (dict, list)):
            return json.dumps(value)
        return str(value)
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get setting value."""
        return self._cache.get(key, default)
    
    def get_typed(self, key: str, type_: type, default: Any = None) -> Any:
        """Get setting value with type conversion."""
        value = self.get(key, default)
        if value is None:
            return default
        try:
            return type_(value)
        except (ValueError, TypeError):
            return default
    
    def set(self, key: str, value: Any, description: str = "", 
            encrypted: bool = False, save: bool = True) -> Settings:
        """Set setting value."""
        if key in self.DEFAULTS:
            _, _, default_encrypted = self.DEFAULTS[key]
            encrypted = encrypted or default_encrypted
        
        encrypted_value = self._encrypt_value(value, encrypted)
        
        setting = Settings.find_by_key(key)
        if setting:
            setting.value = encrypted_value
            setting.description = description or setting.description
            setting.is_encrypted = encrypted
            if save:
                setting.save()
        else:
            setting = Settings(
                key=key,
                value=encrypted_value,
                description=description,
                is_encrypted=encrypted
            )
            if save:
                setting.save()
        
        self._cache[key] = value
        return setting
    
    def delete(self, key: str) -> bool:
        """Delete a setting (only non-default)."""
        if key in self.DEFAULTS:
            raise ValidationError("Cannot delete default setting")
        setting = Settings.find_by_key(key)
        if setting:
            setting.delete()
            self._cache.pop(key, None)
            return True
        return False
    
    def get_all(self) -> Dict[str, Any]:
        """Get all settings as dictionary."""
        return self._cache.copy()
    
    def get_category(self, prefix: str) -> Dict[str, Any]:
        """Get settings by category prefix (e.g., 'loan.')."""
        return {k: v for k, v in self._cache.items() if k.startswith(prefix)}
    
    def reset_to_defaults(self, category: Optional[str] = None) -> int:
        """Reset settings to defaults."""
        count = 0
        for key, (default_val, desc, encrypted) in self.DEFAULTS.items():
            if category is None or key.startswith(category):
                self.set(key, default_val, desc, encrypted)
                count += 1
        return count
    
    def export_settings(self, include_encrypted: bool = False) -> Dict[str, Any]:
        """Export settings for backup/migration."""
        result = {}
        for key, value in self._cache.items():
            setting = Settings.find_by_key(key)
            if setting and setting.is_encrypted and not include_encrypted:
                result[key] = "***ENCRYPTED***"
            else:
                result[key] = value
        return result
    
    def import_settings(self, settings: Dict[str, Any], overwrite: bool = True) -> int:
        """Import settings from dictionary."""
        count = 0
        for key, value in settings.items():
            if key == "security.encryption_key":
                continue
            if overwrite or key not in self._cache:
                encrypted = self.DEFAULTS.get(key, (None, None, False))[2]
                self.set(key, value, encrypted=encrypted)
                count += 1
        return count