"""Staff model extending User with employment details."""
from typing import Optional, List

from models import User
from models.base import ModelBase, ValidationError, NotFoundError
from config.constants import STAFF_DEPARTMENTS


class Staff(ModelBase):
    TABLE = "staff"
    PK = "id"
    FIELDS = [
        "id", "user_id", "employee_id", "hire_date", "department",
        "position", "created_at", "updated_at", "deleted_at"
    ]
    REQUIRED = ["user_id", "employee_id", "hire_date", "department", "position"]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.user_id: int = kwargs.get("user_id")
        self.employee_id: str = kwargs.get("employee_id", "")
        self.hire_date: str = kwargs.get("hire_date", "")
        self.department: str = kwargs.get("department", "")
        self.position: str = kwargs.get("position", "")

    def validate(self) -> None:
        super().validate()
        if self.department not in STAFF_DEPARTMENTS:
            raise ValidationError(f"Invalid department: {self.department}. Must be one of {STAFF_DEPARTMENTS}")
        if len(self.employee_id) < 3:
            raise ValidationError("Employee ID must be at least 3 characters")

    @classmethod
    def find_by_user_id(cls, user_id: int) -> Optional["Staff"]:
        row = cls.db().fetch_one(
            f"SELECT * FROM {cls.TABLE} WHERE user_id = ? AND deleted_at IS NULL",
            (user_id,)
        )
        return cls(**row) if row else None

    @classmethod
    def find_by_employee_id(cls, employee_id: str) -> Optional["Staff"]:
        row = cls.db().fetch_one(
            f"SELECT * FROM {cls.TABLE} WHERE employee_id = ? AND deleted_at IS NULL",
            (employee_id,)
        )
        return cls(**row) if row else None

    def get_user(self) -> Optional["User"]:
        from models.user import User
        return User.find_by_id(self.user_id)

    def to_dict(self) -> dict:
        d = super().to_dict()
        user = self.get_user()
        if user:
            d["username"] = user.username
            d["email"] = user.email
            d["role"] = user.role
        return d