"""Application settings management with environment variable support."""
import os
import json
from pathlib import Path
from typing import Any, Optional
from cryptography.fernet import Fernet


class Settings:
    """Manages application configuration with encryption for sensitive values."""
    _instance: Optional['Settings'] = None
    _config: dict = {}
    _fernet: Optional[Fernet] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._load()
        return cls._instance

    def _load(self) -> None:
        """Load settings from environment and config file."""
        self._config = {
            "app_name": os.getenv("LIBOS_APP_NAME", "LibOs"),
            "app_version": os.getenv("LIBOS_APP_VERSION", "1.0.0"),
            "debug": os.getenv("LIBOS_DEBUG", "false").lower() == "true",
            "database_path": os.getenv("LIBOS_DB_PATH", self._default_db_path()),
            "theme": os.getenv("LIBOS_THEME", "dark"),
            "language": os.getenv("LIBOS_LANGUAGE", "en"),
            "loan_days": int(os.getenv("LIBOS_LOAN_DAYS", "14")),
            "max_renewals": int(os.getenv("LIBOS_MAX_RENEWALS", "2")),
            "fine_daily_rate": float(os.getenv("LIBOS_FINE_RATE", "0.50")),
            "reservation_hold_days": int(os.getenv("LIBOS_RESERVATION_HOLD", "3")),
            "backup_enabled": os.getenv("LIBOS_BACKUP_ENABLED", "true").lower() == "true",
            "backup_interval_hours": int(os.getenv("LIBOS_BACKUP_INTERVAL", "24")),
            "backup_retention_days": int(os.getenv("LIBOS_BACKUP_RETENTION", "30")),
            "session_timeout_minutes": int(os.getenv("LIBOS_SESSION_TIMEOUT", "60")),
            "page_size": int(os.getenv("LIBOS_PAGE_SIZE", "25")),
        }
        config_file = Path.home() / ".config" / "LibOs" / "settings.json"
        if config_file.exists():
            try:
                with open(config_file) as f:
                    self._config.update(json.load(f))
            except Exception:
                pass
        self._init_encryption()

    def _default_db_path(self) -> str:
        data_dir = Path.home() / ".local" / "share" / "LibOs"
        data_dir.mkdir(parents=True, exist_ok=True)
        return str(data_dir / "library.db")

    def _init_encryption(self) -> None:
        key_file = Path.home() / ".config" / "LibOs" / "secret.key"
        key_file.parent.mkdir(parents=True, exist_ok=True)
        if key_file.exists():
            key = key_file.read_bytes()
        else:
            key = Fernet.generate_key()
            key_file.write_bytes(key)
            key_file.chmod(0o600)
        self._fernet = Fernet(key)

    def get(self, key: str, default: Any = None) -> Any:
        return self._config.get(key, default)

    def set(self, key: str, value: Any, persist: bool = True) -> None:
        self._config[key] = value
        if persist:
            self._save()

    def _save(self) -> None:
        config_file = Path.home() / ".config" / "LibOs" / "settings.json"
        config_file.parent.mkdir(parents=True, exist_ok=True)
        with open(config_file, "w") as f:
            json.dump(self._config, f, indent=2)

    def encrypt(self, value: str) -> str:
        return self._fernet.encrypt(value.encode()).decode()

    def decrypt(self, value: str) -> str:
        return self._fernet.decrypt(value.encode()).decode()

    @property
    def database_path(self) -> str:
        return self._config["database_path"]

    @property
    def debug(self) -> bool:
        return self._config["debug"]