"""Reservation model for book holds and waitlists."""
from datetime import date, timedelta
from typing import Optional, List
from models.base import ModelBase, ValidationError, NotFoundError
from models.book import Book
from models.member import Member
from config.constants import RESERVATION_STATUSES, RESERVATION_HOLD_DAYS


class Reservation(ModelBase):
    TABLE = "reservations"
    PK = "id"
    FIELDS = [
        "id", "book_id", "member_id", "reserved_date", "expiry_date",
        "status", "notified_date", "fulfilled_date",
        "created_at", "updated_at", "deleted_at"
    ]
    REQUIRED = ["book_id", "member_id", "reserved_date", "status"]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.book_id: int = kwargs.get("book_id")
        self.member_id: int = kwargs.get("member_id")
        self.reserved_date: str = kwargs.get("reserved_date", date.today().isoformat())
        self.expiry_date: Optional[str] = kwargs.get("expiry_date")
        self.status: str = kwargs.get("status", "pending")
        self.notified_date: Optional[str] = kwargs.get("notified_date")
        self.fulfilled_date: Optional[str] = kwargs.get("fulfilled_date")

    def validate(self) -> None:
        super().validate()
        if self.status not in RESERVATION_STATUSES:
            raise ValidationError(f"Invalid status: {self.status}")
        book = Book.find_by_id(self.book_id)
        if not book:
            raise NotFoundError("Book", self.book_id)
        member = Member.find_by_id(self.member_id)
        if not member:
            raise NotFoundError("Member", self.member_id)
        if not member.can_borrow():
            raise ValidationError("Member cannot borrow")

    @classmethod
    def create_reservation(cls, book_id: int, member_id: int) -> "Reservation":
        book = Book.find_by_id(book_id)
        if not book:
            raise NotFoundError("Book", book_id)
        member = Member.find_by_id(member_id)
        if not member:
            raise NotFoundError("Member", member_id)
        if not member.can_borrow():
            raise ValidationError("Member cannot borrow")
        existing = cls.find_active_for_book_member(book_id, member_id)
        if existing:
            raise ValidationError("Reservation already exists")
        position = cls.get_waitlist_position(book_id)
        if book.is_available() and position == 0:
            status = "ready"
            expiry = (date.today() + timedelta(days=RESERVATION_HOLD_DAYS)).isoformat()
        else:
            status = "pending"
            expiry = None
        reservation = cls(
            book_id=book_id,
            member_id=member_id,
            status=status,
            expiry_date=expiry
        )
        reservation.save()
        return reservation

    @classmethod
    def find_active_for_book_member(cls, book_id: int, member_id: int) -> Optional["Reservation"]:
        row = cls.db().fetch_one(
            f"SELECT * FROM {cls.TABLE} WHERE book_id = ? AND member_id = ? AND status IN ('pending', 'ready') AND deleted_at IS NULL",
            (book_id, member_id)
        )
        return cls(**row) if row else None

    @classmethod
    def get_waitlist_position(cls, book_id: int) -> int:
        row = cls.db().fetch_one(
            f"SELECT COUNT(*) as c FROM {cls.TABLE} WHERE book_id = ? AND status = 'pending' AND deleted_at IS NULL",
            (book_id,)
        )
        return row["c"] if row else 0

    @classmethod
    def find_by_member(cls, member_id: int) -> List["Reservation"]:
        rows = cls.db().fetch_all(
            f"SELECT * FROM {cls.TABLE} WHERE member_id = ? AND deleted_at IS NULL ORDER BY reserved_date DESC",
            (member_id,)
        )
        return [cls(**row) for row in rows]

    @classmethod
    def find_ready_for_pickup(cls) -> List["Reservation"]:
        rows = cls.db().fetch_all(
            f"SELECT * FROM {cls.TABLE} WHERE status = 'ready' AND deleted_at IS NULL ORDER BY reserved_date"
        )
        return [cls(**row) for row in rows]

    @classmethod
    def find_expired_ready(cls) -> List["Reservation"]:
        today = date.today().isoformat()
        rows = cls.db().fetch_all(
            f"SELECT * FROM {cls.TABLE} WHERE status = 'ready' AND expiry_date < ? AND deleted_at IS NULL",
            (today,)
        )
        return [cls(**row) for row in rows]

    def notify(self) -> None:
        if self.status != "ready":
            return
        self.notified_date = date.today().isoformat()
        self.save()

    def fulfill(self) -> None:
        if self.status not in ("pending", "ready"):
            raise ValidationError("Cannot fulfill reservation in current status")
        self.status = "fulfilled"
        self.fulfilled_date = date.today().isoformat()
        self.save()
        self._promote_next()

    def expire(self) -> None:
        if self.status != "ready":
            return
        self.status = "expired"
        self.save()
        self._promote_next()

    def cancel(self) -> None:
        if self.status in ("fulfilled", "cancelled", "expired"):
            raise ValidationError("Cannot cancel reservation in current status")
        was_ready = self.status == "ready"
        self.status = "cancelled"
        self.save()
        if was_ready:
            self._promote_next()

    def _promote_next(self) -> None:
        next_in_line = self.db().fetch_one(
            f"SELECT * FROM {self.TABLE} WHERE book_id = ? AND status = 'pending' AND deleted_at IS NULL ORDER BY reserved_date LIMIT 1",
            (self.book_id,)
        )
        if next_in_line:
            next_res = Reservation(**next_in_line)
            next_res.status = "ready"
            next_res.expiry_date = (date.today() + timedelta(days=RESERVATION_HOLD_DAYS)).isoformat()
            next_res.save()

    def get_book(self) -> Optional[Book]:
        return Book.find_by_id(self.book_id)

    def get_member(self) -> Optional[Member]:
        return Member.find_by_id(self.member_id)

    def to_dict(self) -> dict:
        d = super().to_dict()
        book = self.get_book()
        member = self.get_member()
        if book:
            d["book_title"] = book.title
        if member:
            d["member_name"] = member.full_name
        d["waitlist_position"] = self.get_waitlist_position(self.book_id) if self.status == "pending" else 0
        return d