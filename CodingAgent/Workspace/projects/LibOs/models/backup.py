"""Backup model for database backup tracking."""
from __future__ import annotations
from datetime import datetime
from typing import Optional, List, Dict, Any
from models.base import ModelBase, ValidationError


class Backup(ModelBase):
    """Backup model for tracking database backups."""
    
    TABLE_NAME = "backups"
    PRIMARY_KEY = "id"
    
    # Backup status constants
    STATUS_IN_PROGRESS = "in_progress"
    STATUS_COMPLETED = "completed"
    STATUS_FAILED = "failed"
    STATUS_CORRUPTED = "corrupted"
    VALID_STATUSES = {STATUS_IN_PROGRESS, STATUS_COMPLETED, STATUS_FAILED, STATUS_CORRUPTED}
    
    # Backup type constants
    TYPE_MANUAL = "manual"
    TYPE_AUTO = "auto"
    TYPE_PRE_UPDATE = "pre_update"
    TYPE_PRE_MIGRATION = "pre_migration"
    VALID_TYPES = {TYPE_MANUAL, TYPE_AUTO, TYPE_PRE_UPDATE, TYPE_PRE_MIGRATION}
    
    def __init__(
        self,
        filename: str,
        file_path: str,
        size_bytes: int = 0,
        status: str = STATUS_IN_PROGRESS,
        backup_type: str = TYPE_MANUAL,
        started_at: Optional[str] = None,
        completed_at: Optional[str] = None,
        error_message: Optional[str] = None,
        checksum: Optional[str] = None,
        id: Optional[int] = None,
        created_at: Optional[str] = None,
        updated_at: Optional[str] = None
    ):
        self.id = id
        self.filename = filename
        self.file_path = file_path
        self.size_bytes = size_bytes
        self.status = status
        self.backup_type = backup_type
        self.started_at = started_at or datetime.utcnow().isoformat()
        self.completed_at = completed_at
        self.error_message = error_message
        self.checksum = checksum
        self.created_at = created_at
        self.updated_at = updated_at
    
    @classmethod
    def validate(cls, data: Dict[str, Any], is_update: bool = False) -> Dict[str, Any]:
        """Validate backup data."""
        errors = {}
        
        if not is_update:
            if not data.get('filename'):
                errors['filename'] = 'Filename is required'
            if not data.get('file_path'):
                errors['file_path'] = 'File path is required'
        
        if 'status' in data:
            if data['status'] not in cls.VALID_STATUSES:
                errors['status'] = f'Invalid status. Must be one of: {cls.VALID_STATUSES}'
        
        if 'backup_type' in data:
            if data['backup_type'] not in cls.VALID_TYPES:
                errors['backup_type'] = f'Invalid backup type. Must be one of: {cls.VALID_TYPES}'
        
        if 'size_bytes' in data:
            try:
                size = int(data['size_bytes'])
                if size < 0:
                    errors['size_bytes'] = 'Size must be non-negative'
            except (ValueError, TypeError):
                errors['size_bytes'] = 'Size must be an integer'
        
        if errors:
            raise ValidationError(errors)
        
        return data
    
    def to_dict(self, include_relations: bool = False) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'id': self.id,
            'filename': self.filename,
            'file_path': self.file_path,
            'size_bytes': self.size_bytes,
            'size_human': self._format_size(self.size_bytes),
            'status': self.status,
            'backup_type': self.backup_type,
            'started_at': self.started_at,
            'completed_at': self.completed_at,
            'duration_seconds': self._get_duration(),
            'error_message': self.error_message,
            'checksum': self.checksum,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }
    
    @classmethod
    def from_row(cls, row: Dict[str, Any]) -> 'Backup':
        """Create instance from database row."""
        return cls(
            id=row['id'],
            filename=row['filename'],
            file_path=row['file_path'],
            size_bytes=row['size_bytes'],
            status=row['status'],
            backup_type=row['backup_type'],
            started_at=row['started_at'],
            completed_at=row['completed_at'],
            error_message=row['error_message'],
            checksum=row['checksum'],
            created_at=row['created_at'],
            updated_at=row['updated_at']
        )
    
    def _format_size(self, size_bytes: int) -> str:
        """Format bytes as human readable string."""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} TB"
    
    def _get_duration(self) -> Optional[float]:
        """Get backup duration in seconds."""
        if self.started_at and self.completed_at:
            start = datetime.fromisoformat(self.started_at.replace('Z', '+00:00'))
            end = datetime.fromisoformat(self.completed_at.replace('Z', '+00:00'))
            return (end - start).total_seconds()
        return None
    
    def mark_completed(self, size_bytes: int, checksum: Optional[str] = None) -> None:
        """Mark backup as completed."""
        self.status = self.STATUS_COMPLETED
        self.size_bytes = size_bytes
        self.completed_at = datetime.utcnow().isoformat()
        self.checksum = checksum
        self.updated_at = datetime.utcnow().isoformat()
    
    def mark_failed(self, error_message: str) -> None:
        """Mark backup as failed."""
        self.status = self.STATUS_FAILED
        self.error_message = error_message
        self.completed_at = datetime.utcnow().isoformat()
        self.updated_at = datetime.utcnow().isoformat()
    
    def mark_corrupted(self, error_message: str = "Checksum verification failed") -> None:
        """Mark backup as corrupted."""
        self.status = self.STATUS_CORRUPTED
        self.error_message = error_message
        self.updated_at = datetime.utcnow().isoformat()
    
    @classmethod
    def find_by_status(cls, status: str) -> List['Backup']:
        """Find backups by status."""
        return cls.find_where(
            "status = ?",
            [status],
            order_by="started_at DESC"
        )
    
    @classmethod
    def find_by_type(cls, backup_type: str) -> List['Backup']:
        """Find backups by type."""
        return cls.find_where(
            "backup_type = ?",
            [backup_type],
            order_by="started_at DESC"
        )
    
    @classmethod
    def get_latest_backup(cls, backup_type: Optional[str] = None) -> Optional['Backup']:
        """Get the latest completed backup."""
        where = "status = ?"
        params = [cls.STATUS_COMPLETED]
        
        if backup_type:
            where += " AND backup_type = ?"
            params.append(backup_type)
        
        backups = cls.find_where(where, params, order_by="completed_at DESC", limit=1)
        return backups[0] if backups else None
    
    @classmethod
    def get_backup_history(cls, limit: int = 50) -> List['Backup']:
        """Get backup history."""
        return cls.find_all(order_by="started_at DESC", limit=limit)
    
    @classmethod
    def get_failed_backups(cls, limit: int = 20) -> List['Backup']:
        """Get recent failed backups."""
        return cls.find_where(
            "status IN (?, ?)",
            [cls.STATUS_FAILED, cls.STATUS_CORRUPTED],
            order_by="started_at DESC",
            limit=limit
        )
    
    @classmethod
    def get_backup_stats(cls) -> Dict[str, Any]:
        """Get backup statistics."""
        from database.connection import get_connection
        conn = get_connection()
        
        # Total backups
        cursor = conn.execute("SELECT COUNT(*) as total FROM backups")
        total = cursor.fetchone()['total']
        
        # By status
        cursor = conn.execute(
            """SELECT status, COUNT(*) as count 
               FROM backups GROUP BY status"""
        )
        by_status = {row['status']: row['count'] for row in cursor.fetchall()}
        
        # By type
        cursor = conn.execute(
            """SELECT backup_type, COUNT(*) as count 
               FROM backups GROUP BY backup_type"""
        )
        by_type = {row['backup_type']: row['count'] for row in cursor.fetchall()}
        
        # Total size
        cursor = conn.execute(
            """SELECT COALESCE(SUM(size_bytes), 0) as total_size 
               FROM backups WHERE status = ?""",
            [cls.STATUS_COMPLETED]
        )
        total_size = cursor.fetchone()['total_size']
        
        # Latest backup
        latest = cls.get_latest_backup()
        
        return {
            'total_backups': total,
            'by_status': by_status,
            'by_type': by_type,
            'total_size_bytes': total_size,
            'total_size_human': cls._format_size_static(total_size),
            'latest_backup': latest.to_dict() if latest else None
        }
    
    @staticmethod
    def _format_size_static(size_bytes: int) -> str:
        """Format bytes as human readable string (static)."""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} TB"
    
    @classmethod
    def cleanup_old_backups(cls, retention_days: int = 30) -> int:
        """Delete backup records older than retention days. Returns count deleted."""
        from database.connection import get_connection
        from datetime import datetime, timedelta
        cutoff = (datetime.utcnow() - timedelta(days=retention_days)).isoformat()
        conn = get_connection()
        cursor = conn.execute(
            "DELETE FROM backups WHERE started_at < ? AND status != ?",
            [cutoff, cls.STATUS_IN_PROGRESS]
        )
        conn.commit()
        return cursor.rowcount
    
    @classmethod
    def create_backup_record(
        cls,
        filename: str,
        file_path: str,
        backup_type: str = TYPE_MANUAL
    ) -> 'Backup':
        """Create a new backup record with in_progress status."""
        backup = cls(
            filename=filename,
            file_path=file_path,
            backup_type=backup_type,
            status=cls.STATUS_IN_PROGRESS
        )
        backup.save()
        return backup