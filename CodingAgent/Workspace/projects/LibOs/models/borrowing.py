from __future__ import annotations
from datetime import datetime, date, timedelta
from typing import Optional, List
from models.base import ModelBase, ValidationError, NotFoundError
from models.book import Book
from models.member import Member


class Borrowing(ModelBase):
    TABLE = "borrowings"
    PK = "id"
    FIELDS = [
        "id", "book_id", "member_id", "borrowed_date", "due_date",
        "returned_date", "status", "renewed_count", "notes",
        "created_at", "updated_at", "deleted_at"
    ]
    REQUIRED = ["book_id", "member_id", "borrowed_date", "due_date", "status"]
    STATUSES = ("borrowed", "returned", "overdue", "lost")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.book_id: int = kwargs.get("book_id")
        self.member_id: int = kwargs.get("member_id")
        self.borrowed_date: str = kwargs.get("borrowed_date", datetime.utcnow().date().isoformat())
        self.due_date: str = kwargs.get("due_date")
        self.returned_date: Optional[str] = kwargs.get("returned_date")
        self.status: str = kwargs.get("status", "borrowed")
        self.renewed_count: int = kwargs.get("renewed_count", 0)
        self.notes: Optional[str] = kwargs.get("notes")

    def validate(self) -> None:
        if self.status not in self.STATUSES:
            raise ValidationError(f"Invalid status: {self.status}. Must be one of {self.STATUSES}")
        if self.renewed_count < 0:
            raise ValidationError("renewed_count cannot be negative")
        if self.renewed_count > 2:
            raise ValidationError("Maximum renewals exceeded (2)")
        try:
            borrowed = date.fromisoformat(self.borrowed_date)
            due = date.fromisoformat(self.due_date)
            if due < borrowed:
                raise ValidationError("due_date cannot be before borrowed_date")
        except ValueError:
            raise ValidationError("Dates must be ISO format YYYY-MM-DD")
        if self.returned_date:
            try:
                returned = date.fromisoformat(self.returned_date)
                if returned < borrowed:
                    raise ValidationError("returned_date cannot be before borrowed_date")
            except ValueError:
                raise ValidationError("returned_date must be ISO format YYYY-MM-DD")

    @classmethod
    def create_borrowing(cls, book_id: int, member_id: int, loan_days: int = 14) -> "Borrowing":
        book = Book.find_by_id(book_id)
        if not book:
            raise NotFoundError("Book", book_id)
        if book.available_copies <= 0:
            raise ValidationError("No available copies")
        member = Member.find_by_id(member_id)
        if not member:
            raise NotFoundError("Member", member_id)
        if member.status != "active":
            raise ValidationError("Member account not active")
        borrowed_date = date.today()
        due_date = borrowed_date + timedelta(days=loan_days)
        borrowing = cls(
            book_id=book_id,
            member_id=member_id,
            borrowed_date=borrowed_date.isoformat(),
            due_date=due_date.isoformat(),
            status="borrowed"
        )
        borrowing.save()
        book.available_copies -= 1
        book.save()
        return borrowing

    def return_book(self, condition: str = "good", notes: str = "") -> None:
        if self.status == "returned":
            raise ValidationError("Book already returned")
        self.status = "returned"
        self.returned_date = date.today().isoformat()
        if notes:
            self.notes = (self.notes or "") + f"\nReturn condition: {condition}. {notes}"
        self.save()
        book = Book.find_by_id(self.book_id)
        if book:
            book.available_copies += 1
            book.save()

    def renew(self) -> None:
        if self.status != "borrowed":
            raise ValidationError("Can only renew borrowed books")
        if self.renewed_count >= 2:
            raise ValidationError("Maximum renewals reached")
        due = date.fromisoformat(self.due_date)
        self.due_date = (due + timedelta(days=14)).isoformat()
        self.renewed_count += 1
        self.save()

    def is_overdue(self) -> bool:
        if self.status != "borrowed":
            return False
        return date.today() > date.fromisoformat(self.due_date)

    def days_overdue(self) -> int:
        if not self.is_overdue():
            return 0
        return (date.today() - date.fromisoformat(self.due_date)).days

    def get_book(self) -> Optional[Book]:
        return Book.find_by_id(self.book_id)

    def get_member(self) -> Optional[Member]:
        return Member.find_by_id(self.member_id)

    @classmethod
    def find_overdue(cls) -> List["Borrowing"]:
        today = date.today().isoformat()
        rows = cls.db().fetch_all(
            f"SELECT * FROM {cls.TABLE} WHERE status = 'borrowed' AND due_date < ? AND deleted_at IS NULL",
            (today,)
        )
        return [cls(**row) for row in rows]

    @classmethod
    def find_by_member(cls, member_id: int) -> List["Borrowing"]:
        rows = cls.db().fetch_all(
            f"SELECT * FROM {cls.TABLE} WHERE member_id = ? AND deleted_at IS NULL ORDER BY borrowed_date DESC",
            (member_id,)
        )
        return [cls(**row) for row in rows]

    @classmethod
    def find_by_book(cls, book_id: int) -> List["Borrowing"]:
        rows = cls.db().fetch_all(
            f"SELECT * FROM {cls.TABLE} WHERE book_id = ? AND deleted_at IS NULL ORDER BY borrowed_date DESC",
            (book_id,)
        )
        return [cls(**row) for row in rows]

    def to_dict(self) -> dict:
        d = super().to_dict()
        d["is_overdue"] = self.is_overdue()
        d["days_overdue"] = self.days_overdue()
        return d
