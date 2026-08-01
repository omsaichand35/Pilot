from __future__ import annotations
import os
import shutil
import sqlite3
import threading
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Callable
from database.connection import DatabaseConnection
from models.backup import Backup
from utils.date_utils import now_utc_iso


class BackupService:
    """Service for database backup and restore operations."""
    
    def __init__(self, db_path: str, backup_dir: Optional[str] = None):
        self.db_path = Path(db_path)
        self.backup_dir = Path(backup_dir) if backup_dir else self.db_path.parent / "backups"
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        self._progress_callback: Optional[Callable[[int, int], None]] = None
        self._cancel_event = threading.Event()
    
    def set_progress_callback(self, callback: Callable[[int, int], None]) -> None:
        """Set callback for progress updates (current, total)."""
        self._progress_callback = callback
    
    def cancel(self) -> None:
        """Cancel ongoing backup/restore operation."""
        self._cancel_event.set()
    
    def create_backup(self, name: Optional[str] = None, description: str = "") -> Backup:
        """Create a full database backup using SQLite backup API."""
        self._cancel_event.clear()
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        filename = name or f"backup_{timestamp}.db"
        if not filename.endswith('.db'):
            filename += '.db'
        backup_path = self.backup_dir / filename
        
        # Record backup start
        backup_record = Backup(
            filename=filename,
            file_path=str(backup_path),
            size_bytes=0,
            status="in_progress",
            started_at=now_utc_iso(),
            completed_at=None,
            error_message=None
        )
        backup_record.save()
        
        try:
            # Use SQLite online backup API for consistent backup
            src_conn = sqlite3.connect(self.db_path)
            dst_conn = sqlite3.connect(backup_path)
            
            with src_conn, dst_conn:
                src_conn.backup(dst_conn, pages=100, progress=self._backup_progress)
            
            # Verify backup integrity
            if not self._verify_backup(backup_path):
                raise RuntimeError("Backup verification failed")
            
            size = backup_path.stat().st_size
            backup_record.size_bytes = size
            backup_record.status = "completed"
            backup_record.completed_at = now_utc_iso()
            backup_record.save()
            
            return backup_record
            
        except Exception as e:
            backup_record.status = "failed"
            backup_record.error_message = str(e)
            backup_record.completed_at = now_utc_iso()
            backup_record.save()
            if backup_path.exists():
                backup_path.unlink(missing_ok=True)
            raise
    
    def _backup_progress(self, status: int, remaining: int, total: int) -> bool:
        """SQLite backup progress callback."""
        if self._cancel_event.is_set():
            return False
        if self._progress_callback:
            self._progress_callback(total - remaining, total)
        return True
    
    def _verify_backup(self, backup_path: Path) -> bool:
        """Verify backup database integrity."""
        try:
            conn = sqlite3.connect(backup_path)
            cursor = conn.cursor()
            cursor.execute("PRAGMA integrity_check")
            result = cursor.fetchone()
            conn.close()
            return result[0] == "ok"
        except Exception:
            return False
    
    def restore_backup(self, backup_id: int) -> bool:
        """Restore database from backup."""
        self._cancel_event.clear()
        backup = Backup.find_by_id(backup_id)
        if not backup:
            raise ValueError(f"Backup {backup_id} not found")
        
        backup_path = Path(backup.file_path)
        if not backup_path.exists():
            raise FileNotFoundError(f"Backup file not found: {backup_path}")
        
        # Verify before restore
        if not self._verify_backup(backup_path):
            raise RuntimeError("Backup verification failed before restore")
        
        # Close existing connections
        DatabaseConnection.close_all()
        
        try:
            # Restore using SQLite backup API
            src_conn = sqlite3.connect(backup_path)
            dst_conn = sqlite3.connect(self.db_path)
            
            with src_conn, dst_conn:
                src_conn.backup(dst_conn, pages=100, progress=self._backup_progress)
            
            # Reinitialize connection pool
            DatabaseConnection.initialize(self.db_path)
            return True
            
        except Exception as e:
            DatabaseConnection.initialize(self.db_path)
            raise RuntimeError(f"Restore failed: {e}")
    
    def list_backups(self) -> list[Backup]:
        """List all backup records."""
        return Backup.find_all(order_by="created_at DESC")
    
    def delete_backup(self, backup_id: int) -> bool:
        """Delete backup record and file."""
        backup = Backup.find_by_id(backup_id)
        if not backup:
            return False
        
        backup_path = Path(backup.file_path)
        if backup_path.exists():
            backup_path.unlink()
        
        backup.delete()
        return True
    
    def cleanup_old_backups(self, keep_count: int = 10, keep_days: int = 30) -> int:
        """Remove old backups beyond retention policy."""
        backups = self.list_backups()
        deleted = 0
        cutoff_date = datetime.utcnow() - timedelta(days=keep_days)
        
        for i, backup in enumerate(backups):
            if i >= keep_count:
                created = datetime.fromisoformat(backup.created_at.replace('Z', ''))
                if created < cutoff_date:
                    self.delete_backup(backup.id)
                    deleted += 1
        return deleted


class ScheduledBackupManager:
    """Manages automated scheduled backups."""
    
    def __init__(self, backup_service: BackupService):
        self.backup_service = backup_service
        self._timer: Optional[threading.Timer] = None
        self._running = False
    
    def start(self, interval_hours: int = 24) -> None:
        """Start scheduled backups."""
        if self._running:
            return
        self._running = True
        self._schedule_next(interval_hours)
    
    def stop(self) -> None:
        """Stop scheduled backups."""
        self._running = False
        if self._timer:
            self._timer.cancel()
            self._timer = None
    
    def _schedule_next(self, interval_hours: int) -> None:
        if not self._running:
            return
        self._timer = threading.Timer(
            interval_hours * 3600,
            self._run_backup_and_reschedule,
            args=(interval_hours,)
        )
        self._timer.daemon = True
        self._timer.start()
    
    def _run_backup_and_reschedule(self, interval_hours: int) -> None:
        try:
            self.backup_service.create_backup()
            self.backup_service.cleanup_old_backups()
        except Exception:
            pass  # Log error in production
        finally:
            self._schedule_next(interval_hours)