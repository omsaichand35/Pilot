"""Author model for book authors."""
from typing import Optional, List
from models.base import ModelBase, ValidationError
from models.book import Book


class Author(ModelBase):
    TABLE = "authors"
    PK = "id"
    FIELDS = [
        "id", "first_name", "last_name", "biography", "birth_date",
        "death_date", "nationality", "created_at", "updated_at", "deleted_at"
    ]
    REQUIRED = ["first_name", "last_name"]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.first_name: str = kwargs.get("first_name", "")
        self.last_name: str = kwargs.get("last_name", "")
        self.biography: Optional[str] = kwargs.get("biography")
        self.birth_date: Optional[str] = kwargs.get("birth_date")
        self.death_date: Optional[str] = kwargs.get("death_date")
        self.nationality: Optional[str] = kwargs.get("nationality")

    def validate(self) -> None:
        super().validate()
        if len(self.first_name) > 100:
            raise ValidationError("First name too long")
        if len(self.last_name) > 100:
            raise ValidationError("Last name too long")
        if self.birth_date and self.death_date:
            if self.death_date < self.birth_date:
                raise ValidationError("Death date cannot be before birth date")

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"

    @property
    def display_name(self) -> str:
        return f"{self.last_name}, {self.first_name}"

    def get_books(self) -> List[Book]:
        return Book.find_by_author(self.id)

    def book_count(self) -> int:
        row = self.db().fetch_one(
            "SELECT COUNT(*) as c FROM books WHERE author_id = ? AND deleted_at IS NULL",
            (self.id,)
        )
        return row["c"] if row else 0

    @classmethod
    def search(cls, query: str) -> List["Author"]:
        like = f"%{query}%"
        return cls.find_where(
            "(first_name LIKE ? OR last_name LIKE ?)",
            (like, like)
        )

    def to_dict(self) -> dict:
        d = super().to_dict()
        d["full_name"] = self.full_name
        d["display_name"] = self.display_name
        d["book_count"] = self.book_count()
        return d