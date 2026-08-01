"""Activity log model for audit trail."""
import json
from datetime import datetime
from typing import Optional, List, Any
from models.base import ModelBase
from config.constants import ACTIVITY_ACTIONS


class ActivityLog(ModelBase):
    TABLE = "activity_logs"
    PK = "id"
    FIELDS = [
        "id", "user_id", "action", "entity_type", "entity_id",
        "old_values", "new_values", "ip_address", "user_agent", "created_at"
    ]
    REQUIRED = ["action", "entity_type"]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.user_id: Optional[int] = kwargs.get("user_id")
        self.action: str = kwargs.get("action", "")
        self.entity_type: str = kwargs.get("entity_type", "")
        self.entity_id: Optional[int] = kwargs.get("entity_id")
        self.old_values: Optional[str] = kwargs.get("old_values")
        self.new_values: Optional[str] = kwargs.get("new_values")
        self.ip_address: Optional[str] = kwargs.get("ip_address")
        self.user_agent: Optional[str] = kwargs.get("user_agent")

    def validate(self) -> None:
        super().validate()
        if self.action not in ACTIVITY_ACTIONS:
            raise ValueError(f"Invalid action: {self.action}")

    @classmethod
    def log(cls, user_id: Optional[int], action: str, entity_type: str,
            entity_id: Optional[int] = None, old_values: Any = None,
            new_values: Any = None, ip_address: Optional[str] = None,
            user_agent: Optional[str] = None) -> "ActivityLog":
        log = cls(
            user_id=user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            old_values=json.dumps(old_values) if old_values else None,
            new_values=json.dumps(new_values) if new_values else None,
            ip_address=ip_address,
            user_agent=user_agent
        )
        log.save()
        return log

    @classmethod
    def find_by_user(cls, user_id: int, limit: int = 100) -> List["ActivityLog"]:
        rows = cls.db().fetch_all(
            f"SELECT * FROM {cls.TABLE} WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
            (user_id, limit)
        )
        return [cls(**row) for row in rows]

    @classmethod
    def find_by_entity(cls, entity_type: str, entity_id: int) -> List["ActivityLog"]:
        rows = cls.db().fetch_all(
            f"SELECT * FROM {cls.TABLE} WHERE entity_type = ? AND entity_id = ? ORDER BY created_at DESC",
            (entity_type, entity_id)
        )
        return [cls(**row) for row in rows]

    @classmethod
    def find_recent(cls, limit: int = 100) -> List["ActivityLog"]:
        rows = cls.db().fetch_all(
            f"SELECT * FROM {cls.TABLE} ORDER BY created_at DESC LIMIT ?",
            (limit,)
        )
        return [cls(**row) for row in rows]

    def get_old_values(self) -> Optional[dict]:
        if self.old_values:
            return json.loads(self.old_values)
        return None

    def get_new_values(self) -> Optional[dict]:
        if self.new_values:
            return json.loads(self.new_values)
        return None

    def to_dict(self) -> dict:
        d = super().to_dict()
        d["old_values"] = self.get_old_values()
        d["new_values"] = self.get_new_values()
        return d