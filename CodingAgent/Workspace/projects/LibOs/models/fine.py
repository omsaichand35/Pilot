from __future__ import annotations
from datetime import date, datetime
from typing import Optional, List
from models.base import ModelBase, ValidationError, NotFoundError
from models.member import Member
from models.borrowing import Borrowing


class Fine(ModelBase):
    TABLE = "fines"
    PK = "id"
    FIELDS = [
        "id", "borrowing_id", "member_id", "amount", "reason",
        "status", "issued_date", "paid_date", "waived_by", "waived_reason",
        "created_at", "updated_at", "deleted_at"
    ]
    REQUIRED = ["borrowing_id", "member_id", "amount", "reason", "status", "issued_date"]
    STATUSES = ("pending", "paid", "waived", "partial")
    REASONS = ("overdue", "lost", "damaged", "other")
    DAILY_RATE = 0.50

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.borrowing_id: int = kwargs.get("borrowing_id")
        self.member_id: int = kwargs.get("member_id")
        self.amount: float = kwargs.get("amount", 0.0)
        self.reason: str = kwargs.get("reason", "overdue")
        self.status: str = kwargs.get("status", "pending")
        self.issued_date: str = kwargs.get("issued_date", date.today().isoformat())
        self.paid_date: Optional[str] = kwargs.get("paid_date")
        self.waived_by: Optional[int] = kwargs.get("waived_by")
        self.waived_reason: Optional[str] = kwargs.get("waived_reason")

    def validate(self) -> None:
        if self.status not in self.STATUSES:
            raise ValidationError(f"Invalid status: {self.status}. Must be one of {self.STATUSES}")
        if self.reason not in self.REASONS:
            raise ValidationError(f"Invalid reason: {self.reason}. Must be one of {self.REASONS}")
        if self.amount < 0:
            raise ValidationError("Amount cannot be negative")
        try:
            date.fromisoformat(self.issued_date)
        except ValueError:
            raise ValidationError("issued_date must be ISO format YYYY-MM-DD")
        if self.paid_date:
            try:
                date.fromisoformat(self.paid_date)
            except ValueError:
                raise ValidationError("paid_date must be ISO format YYYY-MM-DD")
        if self.status == "paid" and not self.paid_date:
            raise ValidationError("paid_date required when status is paid")
        if self.status == "waived" and not self.waived_by:
            raise ValidationError("waived_by required when status is waived")

    @classmethod
    def create_from_overdue(cls, borrowing: Borrowing) -> "Fine":
        days = borrowing.days_overdue()
        if days <= 0:
            raise ValidationError("Borrowing not overdue")
        amount = days * cls.DAILY_RATE
        existing = cls.find_by_borrowing(borrowing.id)
        if existing:
            if existing.status in ("paid", "waived"):
                return existing
            existing.amount = amount
            existing.save()
            return existing
        fine = cls(
            borrowing_id=borrowing.id,
            member_id=borrowing.member_id,
            amount=amount,
            reason="overdue",
            status="pending",
            issued_date=date.today().isoformat()
        )
        fine.save()
        return fine

    @classmethod
    def create_manual(cls, member_id: int, amount: float, reason: str, borrowing_id: Optional[int] = None) -> "Fine":
        if reason not in cls.REASONS:
            raise ValidationError(f"Invalid reason: {reason}")
        member = Member.find_by_id(member_id)
        if not member:
            raise NotFoundError("Member", member_id)
        if borrowing_id:
            borrowing = Borrowing.find_by_id(borrowing_id)
            if not borrowing:
                raise NotFoundError("Borrowing", borrowing_id)
            if borrowing.member_id != member_id:
                raise ValidationError("Borrowing does not belong to member")
        fine = cls(
            borrowing_id=borrowing_id,
            member_id=member_id,
            amount=amount,
            reason=reason,
            status="pending",
            issued_date=date.today().isoformat()
        )
        fine.save()
        return fine

    def pay(self, amount: Optional[float] = None) -> None:
        if self.status == "paid":
            raise ValidationError("Fine already paid")
        if self.status == "waived":
            raise ValidationError("Fine was waived")
        pay_amount = amount or self.amount
        if pay_amount > self.amount:
            raise ValidationError("Payment exceeds fine amount")
        if pay_amount == self.amount:
            self.status = "paid"
            self.paid_date = date.today().isoformat()
        else:
            self.status = "partial"
            self.amount -= pay_amount
        self.save()

    def waive(self, user_id: int, reason: str) -> None:
        if self.status == "paid":
            raise ValidationError("Cannot waive paid fine")
        if self.status == "waived":
            raise ValidationError("Fine already waived")
        self.status = "waived"
        self.waived_by = user_id
        self.waived_reason = reason
        self.save()

    @classmethod
    def find_by_member(cls, member_id: int, status: Optional[str] = None) -> List["Fine"]:
        query = f"SELECT * FROM {cls.TABLE} WHERE member_id = ? AND deleted_at IS NULL"
        params = [member_id]
        if status:
            query += " AND status = ?"
            params.append(status)
        query += " ORDER BY issued_date DESC"
        rows = cls.db().fetch_all(query, tuple(params))
        return [cls(**row) for row in rows]

    @classmethod
    def find_by_borrowing(cls, borrowing_id: int) -> Optional["Fine"]:
        row = cls.db().fetch_one(
            f"SELECT * FROM {cls.TABLE} WHERE borrowing_id = ? AND deleted_at IS NULL",
            (borrowing_id,)
        )
        return cls(**row) if row else None

    @classmethod
    def find_pending(cls) -> List["Fine"]:
        rows = cls.db().fetch_all(
            f"SELECT * FROM {cls.TABLE} WHERE status IN ('pending', 'partial') AND deleted_at IS NULL ORDER BY issued_date"
        )
        return [cls(**row) for row in rows]

    @classmethod
    def total_owed_by_member(cls, member_id: int) -> float:
        row = cls.db().fetch_one(
            f"SELECT COALESCE(SUM(amount), 0) as total FROM {cls.TABLE} WHERE member_id = ? AND status IN ('pending', 'partial') AND deleted_at IS NULL",
            (member_id,)
        )
        return float(row["total"]) if row else 0.0

    def get_member(self) -> Optional[Member]:
        return Member.find_by_id(self.member_id)

    def get_borrowing(self) -> Optional[Borrowing]:
        if self.borrowing_id:
            return Borrowing.find_by_id(self.borrowing_id)
        return None

    def to_dict(self) -> dict:
        d = super().to_dict()
        d["formatted_amount"] = f"${self.amount:.2f}"
        return d
