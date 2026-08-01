"""Book model for library catalog."""
import re
from typing import Optional, List
from models.base import ModelBase, ValidationError, NotFoundError
from models.author import Author


class Book(ModelBase):
    TABLE = "books"
    PK = "id"
    FIELDS = [
        "id", "isbn", "title", "subtitle", "author_id", "publisher",
        "publication_year", "edition", "pages", "language", "genre",
        "description", "cover_image_path", "total_copies", "available_copies",
        "location", "created_at", "updated_at", "deleted_at"
    ]
    REQUIRED = ["isbn", "title", "total_copies", "available_copies"]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.isbn: str = kwargs.get("isbn", "")
        self.title: str = kwargs.get("title", "")
        self.subtitle: Optional[str] = kwargs.get("subtitle")
        self.author_id: Optional[int] = kwargs.get("author_id")
        self.publisher: Optional[str] = kwargs.get("publisher")
        self.publication_year: Optional[int] = kwargs.get("publication_year")
        self.edition: Optional[str] = kwargs.get("edition")
        self.pages: Optional[int] = kwargs.get("pages")
        self.language: str = kwargs.get("language", "en")
        self.genre: Optional[str] = kwargs.get("genre")
        self.description: Optional[str] = kwargs.get("description")
        self.cover_image_path: Optional[str] = kwargs.get("cover_image_path")
        self.total_copies: int = kwargs.get("total_copies", 1)
        self.available_copies: int = kwargs.get("available_copies", 1)
        self.location: Optional[str] = kwargs.get("location")

    def validate(self) -> None:
        super().validate()
        if not self._valid_isbn(self.isbn):
            raise ValidationError("Invalid ISBN format")
        if len(self.title) > 200:
            raise ValidationError("Title too long (max 200 chars)")
        if self.total_copies < 0:
            raise ValidationError("Total copies cannot be negative")
        if self.available_copies < 0:
            raise ValidationError("Available copies cannot be negative")
        if self.available_copies > self.total_copies:
            raise ValidationError("Available copies cannot exceed total copies")
        if self.publication_year and (self.publication_year < 1000 or self.publication_year > 2100):
            raise ValidationError("Invalid publication year")

    @staticmethod
    def _valid_isbn(isbn: str) -> bool:
        clean = re.sub(r'[-\s]', '', isbn)
        if len(clean) == 10:
            return Book._valid_isbn10(clean)
        elif len(clean) == 13:
            return Book._valid_isbn13(clean)
        return False

    @staticmethod
    def _valid_isbn10(isbn: str) -> bool:
        if not isbn[:-1].isdigit() or (not isbn[-1].isdigit() and isbn[-1] != 'X'):
            return False
        total = sum((10 - i) * (10 if c == 'X' else int(c)) for i, c in enumerate(isbn))
        return total % 11 == 0

    @staticmethod
    def _valid_isbn13(isbn: str) -> bool:
        if not isbn.isdigit():
            return False
        total = sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(isbn))
        return total % 10 == 0

    @classmethod
    def find_by_isbn(cls, isbn: str) -> Optional["Book"]:
        clean = re.sub(r'[-\s]', '', isbn)
        row = cls.db().fetch_one(
            f"SELECT * FROM {cls.TABLE} WHERE REPLACE(REPLACE(isbn, '-', ''), ' ', '') = ? AND deleted_at IS NULL",
            (clean,)
        )
        return cls(**row) if row else None

    @classmethod
    def find_by_author(cls, author_id: int) -> List["Book"]:
        rows = cls.db().fetch_all(
            f"SELECT * FROM {cls.TABLE} WHERE author_id = ? AND deleted_at IS NULL ORDER BY title",
            (author_id,)
        )
        return [cls(**row) for row in rows]

    @classmethod
    def search(cls, query: str, genre: Optional[str] = None) -> List["Book"]:
        like = f"%{query}%"
        where = "(title LIKE ? OR subtitle LIKE ? OR isbn LIKE ?)"
        params = [like, like, like]
        if genre:
            where += " AND genre = ?"
            params.append(genre)
        return cls.find_where(where, tuple(params))

    def get_author(self) -> Optional[Author]:
        if self.author_id:
            return Author.find_by_id(self.author_id)
        return None

    def is_available(self) -> bool:
        return self.available_copies > 0

    def to_dict(self) -> dict:
        d = super().to_dict()
        author = self.get_author()
        if author:
            d["author_name"] = author.full_name
        d["is_available"] = self.is_available()
        return d