from __future__ import annotations
import os
from pathlib import Path
from typing import Optional
from config.settings import Settings


class DatabaseConfig:
    """Database configuration loaded from environment variables with sensible defaults."""
    
    def __init__(self, settings: Optional[Settings] = None):
        self.settings = settings or Settings()
        self._load_from_env()
    
    def _load_from_env(self) -> None:
        """Load configuration from environment variables."""
        # Database file path
        default_db_dir = Path.home() / ".local" / "share" / "LibOs"
        default_db_dir.mkdir(parents=True, exist_ok=True)
        default_db_path = default_db_dir / "library.db"
        
        self.database_path: str = os.getenv(
            "LIBOS_DATABASE_PATH",
            str(default_db_path)
        )
        
        # Connection pool settings
        self.pool_size: int = int(os.getenv("LIBOS_DB_POOL_SIZE", "5"))
        self.timeout: float = float(os.getenv("LIBOS_DB_TIMEOUT", "30.0"))
        self.max_retries: int = int(os.getenv("LIBOS_DB_MAX_RETRIES", "3"))
        self.retry_base_delay: float = float(os.getenv("LIBOS_DB_RETRY_DELAY", "0.1"))
        
        # SQLite pragmas
        self.foreign_keys: bool = os.getenv("LIBOS_DB_FOREIGN_KEYS", "true").lower() == "true"
        self.journal_mode: str = os.getenv("LIBOS_DB_JOURNAL_MODE", "WAL")
        self.synchronous: str = os.getenv("LIBOS_DB_SYNCHRONOUS", "NORMAL")
        
        # Backup settings
        self.backup_enabled: bool = os.getenv("LIBOS_BACKUP_ENABLED", "true").lower() == "true"
        self.backup_interval_hours: int = int(os.getenv("LIBOS_BACKUP_INTERVAL_HOURS", "24"))
        self.backup_retention_days: int = int(os.getenv("LIBOS_BACKUP_RETENTION_DAYS", "30"))
    
    def get_connection_string(self) -> str:
        """Return the database connection string (file path for SQLite)."""
        return self.database_path
    
    def __repr__(self) -> str:
        return f"DatabaseConfig(path={self.database_path}, pool_size={self.pool_size})"


# Global instance
db_config = DatabaseConfig()