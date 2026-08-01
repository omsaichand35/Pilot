"""Base model class with CRUD operations and validation."""
import sqlite3
from datetime import datetime
from typing import Any, Dict, List, Optional, Type, TypeVar
from database.connection import DatabaseConnection, DatabaseError

T = TypeVar('T', bound='ModelBase')


class ValidationError(DatabaseError):
    """Raised when model validation fails."""
    pass


class NotFoundError(DatabaseError):
    """Raised when a record is not found."""
    pass


class IntegrityError(DatabaseError):
    """Raised when a database constraint is violated."""
    pass


class ModelBase:
    """Base class for all models providing Active Record pattern."""
    TABLE: str = ""
    PK: str = "id"
    FIELDS: List[str] = []
    REQUIRED: List[str] = []

    def __init__(self, **kwargs):
        self.id: Optional[int] = kwargs.get("id")
        self.created_at: Optional[str] = kwargs.get("created_at")
        self.updated_at: Optional[str] = kwargs.get("updated_at")
        self.deleted_at: Optional[str] = kwargs.get("deleted_at")
        for field in self.FIELDS:
            if field not in ("id", "created_at", "updated_at", "deleted_at"):
                setattr(self, field, kwargs.get(field))

    @classmethod
    def db(cls) -> DatabaseConnection:
        return DatabaseConnection()

    def validate(self) -> None:
        """Override in subclasses for custom validation."""
        for field in self.REQUIRED:
            value = getattr(self, field, None)
            if value is None or (isinstance(value, str) and not value.strip()):
                raise ValidationError(f"Field '{field}' is required")

    def save(self) -> 'ModelBase':
        """Insert or update the record."""
        self.validate()
        now = datetime.utcnow().isoformat()
        if self.id is None:
            self.created_at = now
            self.updated_at = now
            fields = [f for f in self.FIELDS if f != "id"]
            placeholders = ", ".join(["?"] * len(fields))
            values = [getattr(self, f) for f in fields]
            query = f"INSERT INTO {self.TABLE} ({', '.join(fields)}) VALUES ({placeholders})"
            cursor = self.db().execute(query, tuple(values))
            self.id = cursor.lastrowid
        else:
            self.updated_at = now
            fields = [f for f in self.FIELDS if f not in ("id", "created_at")]
            set_clause = ", ".join([f"{f} = ?" for f in fields])
            values = [getattr(self, f) for f in fields] + [self.id]
            query = f"UPDATE {self.TABLE} SET {set_clause} WHERE {self.PK} = ?"
            self.db().execute(query, tuple(values))
        return self

    def delete(self, soft: bool = True) -> None:
        """Soft or hard delete the record."""
        if self.id is None:
            return
        if soft:
            self.deleted_at = datetime.utcnow().isoformat()
            self.save()
        else:
            self.db().execute(f"DELETE FROM {self.TABLE} WHERE {self.PK} = ?", (self.id,))
            self.id = None

    @classmethod
    def find_by_id(cls: Type[T], id: int) -> Optional[T]:
        row = cls.db().fetch_one(
            f"SELECT * FROM {cls.TABLE} WHERE {cls.PK} = ? AND deleted_at IS NULL",
            (id,)
        )
        return cls(**row) if row else None

    @classmethod
    def find_all(cls: Type[T], limit: int = 100, offset: int = 0) -> List[T]:
        rows = cls.db().fetch_all(
            f"SELECT * FROM {cls.TABLE} WHERE deleted_at IS NULL ORDER BY {cls.PK} DESC LIMIT ? OFFSET ?",
            (limit, offset)
        )
        return [cls(**row) for row in rows]

    @classmethod
    def find_where(cls: Type[T], where: str, params: tuple, limit: int = 100, offset: int = 0) -> List[T]:
        rows = cls.db().fetch_all(
            f"SELECT * FROM {cls.TABLE} WHERE {where} AND deleted_at IS NULL ORDER BY {cls.PK} DESC LIMIT ? OFFSET ?",
            params + (limit, offset)
        )
        return [cls(**row) for row in rows]

    @classmethod
    def count(cls, where: str = "1=1", params: tuple = ()) -> int:
        row = cls.db().fetch_one(
            f"SELECT COUNT(*) as c FROM {cls.TABLE} WHERE {where} AND deleted_at IS NULL",
            params
        )
        return row["c"] if row else 0

    def to_dict(self) -> Dict[str, Any]:
        return {f: getattr(self, f, None) for f in self.FIELDS}

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} id={self.id}>"