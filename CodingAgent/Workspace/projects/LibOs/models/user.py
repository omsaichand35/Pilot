"""User model for authentication and authorization."""
import bcrypt
from typing import Optional, List
from models.base import ModelBase, ValidationError, NotFoundError
from config.constants import USER_ROLES


class User(ModelBase):
    TABLE = "users"
    PK = "id"
    FIELDS = [
        "id", "username", "email", "password_hash", "role",
        "is_active", "created_at", "updated_at", "deleted_at"
    ]
    REQUIRED = ["username", "email", "password_hash", "role"]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.username: str = kwargs.get("username", "")
        self.email: str = kwargs.get("email", "")
        self.password_hash: str = kwargs.get("password_hash", "")
        self.role: str = kwargs.get("role", "member")
        self.is_active: int = kwargs.get("is_active", 1)

    def validate(self) -> None:
        super().validate()
        if self.role not in USER_ROLES:
            raise ValidationError(f"Invalid role: {self.role}. Must be one of {USER_ROLES}")
        if len(self.username) < 3:
            raise ValidationError("Username must be at least 3 characters")
        if len(self.username) > 50:
            raise ValidationError("Username must not exceed 50 characters")
        if "@" not in self.email:
            raise ValidationError("Invalid email format")

    def set_password(self, password: str) -> None:
        """Hash and set password."""
        if len(password) < 8:
            raise ValidationError("Password must be at least 8 characters")
        self.password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt(12)).decode()

    def check_password(self, password: str) -> bool:
        """Verify password against hash."""
        return bcrypt.checkpw(password.encode(), self.password_hash.encode())

    @classmethod
    def create_user(cls, username: str, email: str, password: str, role: str = "member") -> "User":
        if cls.find_by_username(username):
            raise ValidationError("Username already exists")
        if cls.find_by_email(email):
            raise ValidationError("Email already registered")
        user = cls(username=username, email=email, role=role)
        user.set_password(password)
        user.save()
        return user

    @classmethod
    def find_by_username(cls, username: str) -> Optional["User"]:
        row = cls.db().fetch_one(
            f"SELECT * FROM {cls.TABLE} WHERE username = ? AND deleted_at IS NULL",
            (username,)
        )
        return cls(**row) if row else None

    @classmethod
    def find_by_email(cls, email: str) -> Optional["User"]:
        row = cls.db().fetch_one(
            f"SELECT * FROM {cls.TABLE} WHERE email = ? AND deleted_at IS NULL",
            (email,)
        )
        return cls(**row) if row else None

    @classmethod
    def authenticate(cls, username: str, password: str) -> Optional["User"]:
        user = cls.find_by_username(username)
        if user and user.is_active and user.check_password(password):
            return user
        return None

    def get_staff(self) -> Optional["Staff"]:
        from models.staff import Staff
        return Staff.find_by_user_id(self.id)

    def to_dict(self) -> dict:
        d = super().to_dict()
        d.pop("password_hash", None)
        return d