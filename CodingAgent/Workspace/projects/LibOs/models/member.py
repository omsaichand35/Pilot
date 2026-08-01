"""Member model for library patrons."""
import re
from datetime import date
from typing import Optional, List
from models.base import ModelBase, ValidationError, NotFoundError
from config.constants import MEMBERSHIP_TYPES, MEMBER_STATUSES
from models.borrowing import Borrowing
from models.fine import Fine
from models.reservation import Reservation


class Member(ModelBase):
    TABLE = "members"
    PK = "id"
    FIELDS = [
        "id", "member_number", "first_name", "last_name", "email",
        "phone", "address", "date_of_birth", "membership_type",
        "status", "join_date", "expiry_date", "created_at", "updated_at", "deleted_at"
    ]
    REQUIRED = ["member_number", "first_name", "last_name", "email", "membership_type", "status"]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.member_number: str = kwargs.get("member_number", "")
        self.first_name: str = kwargs.get("first_name", "")
        self.last_name: str = kwargs.get("last_name", "")
        self.email: str = kwargs.get("email", "")
        self.phone: Optional[str] = kwargs.get("phone")
        self.address: Optional[str] = kwargs.get("address")
        self.date_of_birth: Optional[str] = kwargs.get("date_of_birth")
        self.membership_type: str = kwargs.get("membership_type", "standard")
        self.status: str = kwargs.get("status", "active")
        self.join_date: str = kwargs.get("join_date", date.today().isoformat())
        self.expiry_date: Optional[str] = kwargs.get("expiry_date")

    def validate(self) -> None:
        super().validate()
        if self.membership_type not in MEMBERSHIP_TYPES:
            raise ValidationError(f"Invalid membership type: {self.membership_type}")
        if self.status not in MEMBER_STATUSES:
            raise ValidationError(f"Invalid status: {self.status}")
        if "@" not in self.email:
            raise ValidationError("Invalid email format")
        if self.phone and not re.match(r'^\+?[1-9]\d{1,14}$', self.phone):
            raise ValidationError("Phone must be in E.164 format")
        if len(self.member_number) < 4:
            raise ValidationError("Member number too short")

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"

    @property
    def display_name(self) -> str:
        return f"{self.last_name}, {self.first_name} ({self.member_number})"

    def is_active(self) -> bool:
        return self.status == "active"

    def can_borrow(self) -> bool:
        if not self.is_active():
            return False
        if self.expiry_date and date.fromisoformat(self.expiry_date) < date.today():
            return False
        if Fine.total_owed_by_member(self.id) > 50.0:
            return False
        return True

    def get_borrowings(self) -> List[Borrowing]:
        return Borrowing.find_by_member(self.id)

    def get_active_borrowings(self) -> List[Borrowing]:
        return [b for b in self.get_borrowings() if b.status == "borrowed"]

    def get_fines(self, status: Optional[str] = None) -> List[Fine]:
        return Fine.find_by_member(self.id, status)

    def get_reservations(self) -> List[Reservation]:
        return Reservation.find_by_member(self.id)

    def total_fines_owed(self) -> float:
        return Fine.total_owed_by_member(self.id)

    @classmethod
    def find_by_member_number(cls, member_number: str) -> Optional["Member"]:
        row = cls.db().fetch_one(
            f"SELECT * FROM {cls.TABLE} WHERE member_number = ? AND deleted_at IS NULL",
            (member_number,)
        )
        return cls(**row) if row else None

    @classmethod
    def find_by_email(cls, email: str) -> Optional["Member"]:
        row = cls.db().fetch_one(
            f"SELECT * FROM {cls.TABLE} WHERE email = ? AND deleted_at IS NULL",
            (email,)
        )
        return cls(**row) if row else None

    @classmethod
    def search(cls, query: str) -> List["Member"]:
        like = f"%{query}%"
        return cls.find_where(
            "(first_name LIKE ? OR last_name LIKE ? OR email LIKE ? OR member_number LIKE ?)",
            (like, like, like, like)
        )

    def to_dict(self) -> dict:
        d = super().to_dict()
        d["full_name"] = self.full_name
        d["display_name"] = self.display_name
        d["can_borrow"] = self.can_borrow()
        d["total_fines_owed"] = self.total_fines_owed()
        d["active_borrowings_count"] = len(self.get_active_borrowings())
        return d