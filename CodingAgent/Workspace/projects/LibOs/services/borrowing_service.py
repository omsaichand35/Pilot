"""Borrowing service for loan management business logic."""

from __future__ import annotations
import logging
from typing import Optional, List, Dict, Any
from datetime import date, timedelta
from models.borrowing import Borrowing
from models.book import Book
from models.member import Member
from models.fine import Fine
from models.reservation import Reservation
from models.activity_log import ActivityLog
from database.connection import get_db

logger = logging.getLogger(__name__)


class BorrowingService:
    """Business logic for borrowing operations."""
    
    DEFAULT_LOAN_DAYS = 14
    MAX_RENEWALS = 2
    
    @classmethod
    def borrow_book(cls, book_id: int, member_id: int, loan_days: Optional[int] = None,
                    user_id: Optional[int] = None, notes: str = "") -> Borrowing:
        """Process a book borrowing."""
        loan_days = loan_days or cls.DEFAULT_LOAN_DAYS
        
        borrowing = Borrowing.create_borrowing(book_id, member_id, loan_days)
        
        if notes:
            borrowing.notes = notes
            borrowing.save()
        
        reservation = Reservation.find_pending_for_book_and_member(book_id, member_id)
        if reservation:
            reservation.fulfill()
        
        ActivityLog.log_action(
            user_id=user_id,
            action="book_borrowed",
            entity_type="borrowing",
            entity_id=borrowing.id,
            new_values=borrowing.to_dict()
        )
        
        logger.info(f"Book borrowed: Book {book_id} by Member {member_id}")
        return borrowing
    
    @classmethod
    def return_book(cls, borrowing_id: int, condition: str = "good",
                    notes: str = "", user_id: Optional[int] = None) -> Borrowing:
        """Process a book return."""
        borrowing = Borrowing.find_by_id(borrowing_id)
        if not borrowing:
            raise ValueError("Borrowing not found")
        
        if borrowing.status == "returned":
            raise ValueError("Book already returned")
        
        old_values = borrowing.to_dict()
        borrowing.return_book(condition, notes)
        
        if borrowing.is_overdue():
            fine = Fine.create_from_overdue(borrowing)
            logger.info(f"Overdue fine created: ${fine.amount:.2f} for borrowing {borrowing_id}")
        
        next_reservation = Reservation.get_next_pending_for_book(borrowing.book_id)
        if next_reservation:
            next_reservation.notify()
        
        ActivityLog.log_action(
            user_id=user_id,
            action="book_returned",
            entity_type="borrowing",
            entity_id=borrowing.id,
            old_values=old_values,
            new_values=borrowing.to_dict()
        )
        
        logger.info(f"Book returned: Borrowing {borrowing_id}, condition: {condition}")
        return borrowing
    
    @classmethod
    def renew_borrowing(cls, borrowing_id: int, user_id: Optional[int] = None) -> Borrowing:
        """Renew a borrowing."""
        borrowing = Borrowing.find_by_id(borrowing_id)
        if not borrowing:
            raise ValueError("Borrowing not found")
        
        if borrowing.status != "borrowed":
            raise ValueError("Can only renew borrowed books")
        
        if borrowing.renewed_count >= cls.MAX_RENEWALS:
            raise ValueError(f"Maximum renewals ({cls.MAX_RENEWALS}) reached")
        
        reservation = Reservation.get_next_pending_for_book(borrowing.book_id)
        if reservation and reservation.member_id != borrowing.member_id:
            raise ValueError("Cannot renew: another member has reserved this book")
        
        old_values = borrowing.to_dict()
        borrowing.renew()
        
        ActivityLog.log_action(
            user_id=user_id,
            action="borrowing_renewed",
            entity_type="borrowing",
            entity_id=borrowing.id,
            old_values=old_values,
            new_values=borrowing.to_dict()
        )
        
        logger.info(f"Borrowing renewed: {borrowing_id}, new due date: {borrowing.due_date}")
        return borrowing
    
    @classmethod
    def mark_lost(cls, borrowing_id: int, user_id: Optional[int] = None) -> Borrowing:
        """Mark a borrowed book as lost."""
        borrowing = Borrowing.find_by_id(borrowing_id)
        if not borrowing:
            raise ValueError("Borrowing not found")
        
        if borrowing.status != "borrowed":
            raise ValueError("Can only mark borrowed books as lost")
        
        old_values = borrowing.to_dict()
        borrowing.status = "lost"
        borrowing.save()
        
        book = Book.find_by_id(borrowing.book_id)
        if book:
            book.total_copies -= 1
            if book.available_copies > 0:
                book.available_copies -= 1
            book.save()
        
        fine = Fine.create_manual(
            member_id=borrowing.member_id,
            amount=book.replacement_cost if book else 50.0,
            reason="lost",
            borrowing_id=borrowing.id
        )
        
        ActivityLog.log_action(
            user_id=user_id,
            action="book_marked_lost",
            entity_type="borrowing",
            entity_id=borrowing.id,
            old_values=old_values,
            new_values=borrowing.to_dict()
        )
        
        logger.warning(f"Book marked lost: Borrowing {borrowing_id}")
        return borrowing
    
    @classmethod
    def get_overdue_borrowings(cls) -> List[Borrowing]:
        """Get all overdue borrowings."""
        return Borrowing.find_overdue()
    
    @classmethod
    def process_overdue_fines(cls, user_id: Optional[int] = None) -> int:
        """Create/update fines for all overdue borrowings."""
        overdue = cls.get_overdue_borrowings()
        count = 0
        for borrowing in overdue:
            try:
                Fine.create_from_overdue(borrowing)
                count += 1
            except Exception as e:
                logger.error(f"Failed to create fine for borrowing {borrowing.id}: {e}")
        
        if count > 0:
            ActivityLog.log_action(
                user_id=user_id,
                action="overdue_fines_processed",
                entity_type="fine",
                entity_id=0,
                new_values={"count": count}
            )
        
        logger.info(f"Processed {count} overdue fines")
        return count
    
    @classmethod
    def search_borrowings(cls, filters: Optional[Dict] = None,
                          page: int = 1, per_page: int = 20) -> Dict[str, Any]:
        """Search borrowings with filters."""
        filters = filters or {}
        conditions = ["b.deleted_at IS NULL"]
        params = []
        
        if filters.get("member_id"):
            conditions.append("b.member_id = ?")
            params.append(filters["member_id"])
        
        if filters.get("book_id"):
            conditions.append("b.book_id = ?")
            params.append(filters["book_id"])
        
        if filters.get("status"):
            conditions.append("b.status = ?")
            params.append(filters["status"])
        
        if filters.get("overdue_only"):
            conditions.append("b.status = 'borrowed' AND b.due_date < ?")
            params.append(date.today().isoformat())
        
        if filters.get("date_from"):
            conditions.append("b.borrowed_date >= ?")
            params.append(filters["date_from"])
        
        if filters.get("date_to"):
            conditions.append("b.borrowed_date <= ?")
            params.append(filters["date_to"])
        
        where_clause = " AND ".join(conditions)
        
        db = get_db()
        
        count_row = db.fetch_one(
            f"SELECT COUNT(*) as total FROM borrowings b WHERE {where_clause}",
            tuple(params)
        )
        total = count_row["total"] if count_row else 0
        
        offset = (page - 1) * per_page
        rows = db.fetch_all(
            f"""SELECT b.*, m.first_name as member_first, m.last_name as member_last,
                  bk.title as book_title, bk.isbn
               FROM borrowings b
               JOIN members m ON b.member_id = m.id
               JOIN books bk ON b.book_id = bk.id
               WHERE {where_clause}
               ORDER BY b.borrowed_date DESC
               LIMIT ? OFFSET ?""",
            tuple(params + [per_page, offset])
        )
        
        borrowings = []
        for row in rows:
            b = Borrowing(**{k: v for k, v in row.items() if k in Borrowing.FIELDS})
            d = b.to_dict()
            d["member_name"] = f"{row['member_first']} {row['member_last']}"
            d["book_title"] = row["book_title"]
            d["book_isbn"] = row["isbn"]
            borrowings.append(d)
        
        return {
            "borrowings": borrowings,
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": (total + per_page - 1) // per_page
        }
    
    @classmethod
    def get_borrowing_stats(cls) -> Dict[str, Any]:
        """Get borrowing statistics."""
        db = get_db()
        
        total = db.fetch_one("SELECT COUNT(*) as c FROM borrowings WHERE deleted_at IS NULL")["c"]
        active = db.fetch_one("SELECT COUNT(*) as c FROM borrowings WHERE status = 'borrowed' AND deleted_at IS NULL")["c"]
        overdue = db.fetch_one("SELECT COUNT(*) as c FROM borrowings WHERE status = 'borrowed' AND due_date < ? AND deleted_at IS NULL", (date.today().isoformat(),))["c"]
        returned = db.fetch_one("SELECT COUNT(*) as c FROM borrowings WHERE status = 'returned' AND deleted_at IS NULL")["c"]
        lost = db.fetch_one("SELECT COUNT(*) as c FROM borrowings WHERE status = 'lost' AND deleted_at IS NULL")["c"]
        
        return {
            "total": total,
            "active": active,
            "overdue": overdue,
            "returned": returned,
            "lost": lost
        }