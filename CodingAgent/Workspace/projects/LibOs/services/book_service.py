"""Book service for book management business logic."""

from __future__ import annotations
import logging
from typing import Optional, List, Dict, Any
from datetime import date
from models.book import Book
from models.author import Author
from models.borrowing import Borrowing
from models.reservation import Reservation
from models.activity_log import ActivityLog
from database.connection import get_db

logger = logging.getLogger(__name__)


class BookService:
    """Business logic for book operations."""
    
    @classmethod
    def create_book(cls, data: Dict[str, Any], user_id: Optional[int] = None) -> Book:
        """Create a new book with validation."""
        if Book.find_by_isbn(data.get("isbn", "")):
            raise ValueError("Book with this ISBN already exists")
        
        author_id = data.get("author_id")
        if author_id and not Author.find_by_id(author_id):
            raise ValueError("Author not found")
        
        book = Book(**data)
        book.save()
        
        ActivityLog.log_action(
            user_id=user_id,
            action="book_created",
            entity_type="book",
            entity_id=book.id,
            new_values=book.to_dict()
        )
        
        logger.info(f"Book created: {book.title} (ISBN: {book.isbn})")
        return book
    
    @classmethod
    def update_book(cls, book_id: int, data: Dict[str, Any], user_id: Optional[int] = None) -> Book:
        """Update an existing book."""
        book = Book.find_by_id(book_id)
        if not book:
            raise ValueError("Book not found")
        
        old_values = book.to_dict()
        
        if "isbn" in data and data["isbn"] != book.isbn:
            if Book.find_by_isbn(data["isbn"]):
                raise ValueError("Book with this ISBN already exists")
        
        if "author_id" in data and data["author_id"]:
            if not Author.find_by_id(data["author_id"]):
                raise ValueError("Author not found")
        
        for key, value in data.items():
            if hasattr(book, key) and key not in ("id", "created_at", "updated_at", "deleted_at"):
                setattr(book, key, value)
        
        book.save()
        
        ActivityLog.log_action(
            user_id=user_id,
            action="book_updated",
            entity_type="book",
            entity_id=book.id,
            old_values=old_values,
            new_values=book.to_dict()
        )
        
        logger.info(f"Book updated: {book.title}")
        return book
    
    @classmethod
    def delete_book(cls, book_id: int, user_id: Optional[int] = None) -> bool:
        """Soft delete a book if no active borrowings/reservations."""
        book = Book.find_by_id(book_id)
        if not book:
            raise ValueError("Book not found")
        
        active_borrowings = Borrowing.find_by_book(book_id)
        active_borrowings = [b for b in active_borrowings if b.status == "borrowed"]
        if active_borrowings:
            raise ValueError("Cannot delete book with active borrowings")
        
        active_reservations = Reservation.find_by_book(book_id)
        active_reservations = [r for r in active_reservations if r.status == "pending"]
        if active_reservations:
            raise ValueError("Cannot delete book with pending reservations")
        
        book.soft_delete()
        
        ActivityLog.log_action(
            user_id=user_id,
            action="book_deleted",
            entity_type="book",
            entity_id=book.id,
            old_values=book.to_dict()
        )
        
        logger.info(f"Book deleted: {book.title}")
        return True
    
    @classmethod
    def search_books(cls, query: str = "", filters: Optional[Dict] = None,
                     page: int = 1, per_page: int = 20) -> Dict[str, Any]:
        """Search books with filters and pagination."""
        filters = filters or {}
        conditions = ["deleted_at IS NULL"]
        params = []
        
        if query:
            conditions.append("(title LIKE ? OR subtitle LIKE ? OR isbn LIKE ? OR description LIKE ?)")
            q = f"%{query}%"
            params.extend([q, q, q, q])
        
        if filters.get("author_id"):
            conditions.append("author_id = ?")
            params.append(filters["author_id"])
        
        if filters.get("genre"):
            conditions.append("genre = ?")
            params.append(filters["genre"])
        
        if filters.get("status"):
            if filters["status"] == "available":
                conditions.append("available_copies > 0")
            elif filters["status"] == "unavailable":
                conditions.append("available_copies = 0")
        
        if filters.get("language"):
            conditions.append("language = ?")
            params.append(filters["language"])
        
        where_clause = " AND ".join(conditions)
        
        db = get_db()
        
        count_row = db.fetch_one(
            f"SELECT COUNT(*) as total FROM books WHERE {where_clause}",
            tuple(params)
        )
        total = count_row["total"] if count_row else 0
        
        offset = (page - 1) * per_page
        rows = db.fetch_all(
            f"SELECT * FROM books WHERE {where_clause} ORDER BY title LIMIT ? OFFSET ?",
            tuple(params + [per_page, offset])
        )
        
        books = [Book(**row).to_dict() for row in rows]
        
        return {
            "books": books,
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": (total + per_page - 1) // per_page
        }
    
    @classmethod
    def get_book_details(cls, book_id: int) -> Optional[Dict[str, Any]]:
        """Get detailed book information with related data."""
        book = Book.find_by_id(book_id)
        if not book:
            return None
        
        result = book.to_dict()
        
        author = Author.find_by_id(book.author_id) if book.author_id else None
        result["author"] = author.to_dict() if author else None
        
        borrowings = Borrowing.find_by_book(book_id)
        result["borrowings"] = [b.to_dict() for b in borrowings[:10]]
        result["active_borrowings"] = len([b for b in borrowings if b.status == "borrowed"])
        
        reservations = Reservation.find_by_book(book_id)
        result["reservations"] = [r.to_dict() for r in reservations[:10]]
        result["pending_reservations"] = len([r for r in reservations if r.status == "pending"])
        
        return result
    
    @classmethod
    def adjust_copies(cls, book_id: int, delta: int, user_id: Optional[int] = None) -> Book:
        """Adjust total and available copies."""
        book = Book.find_by_id(book_id)
        if not book:
            raise ValueError("Book not found")
        
        new_total = book.total_copies + delta
        if new_total < 0:
            raise ValueError("Total copies cannot be negative")
        
        new_available = book.available_copies + delta
        if new_available < 0:
            raise ValueError("Available copies cannot be negative")
        
        old_values = book.to_dict()
        book.total_copies = new_total
        book.available_copies = new_available
        book.save()
        
        ActivityLog.log_action(
            user_id=user_id,
            action="copies_adjusted",
            entity_type="book",
            entity_id=book.id,
            old_values=old_values,
            new_values=book.to_dict()
        )
        
        return book
    
    @classmethod
    def get_popular_books(cls, limit: int = 10) -> List[Dict[str, Any]]:
        """Get most borrowed books."""
        db = get_db()
        rows = db.fetch_all(
            """SELECT b.*, COUNT(br.id) as borrow_count
               FROM books b
               LEFT JOIN borrowings br ON b.id = br.book_id AND br.deleted_at IS NULL
               WHERE b.deleted_at IS NULL
               GROUP BY b.id
               ORDER BY borrow_count DESC
               LIMIT ?""",
            (limit,)
        )
        return [dict(row) for row in rows]
    
    @classmethod
    def get_low_stock_books(cls, threshold: int = 2) -> List[Book]:
        """Get books with low available copies."""
        db = get_db()
        rows = db.fetch_all(
            "SELECT * FROM books WHERE available_copies <= ? AND deleted_at IS NULL ORDER BY available_copies",
            (threshold,)
        )
        return [Book(**row) for row in rows]