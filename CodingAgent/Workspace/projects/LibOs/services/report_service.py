"""Report service for generating library reports."""

from __future__ import annotations
import logging
import csv
import io
from typing import Optional, List, Dict, Any
from datetime import date, datetime, timedelta
from models.book import Book
from models.member import Member
from models.borrowing import Borrowing
from models.fine import Fine
from models.author import Author
from models.activity_log import ActivityLog
from database.connection import get_db

logger = logging.getLogger(__name__)


class ReportService:
    """Business logic for report generation."""
    
    @classmethod
    def borrowing_report(cls, date_from: str, date_to: str,
                         group_by: str = "day") -> List[Dict[str, Any]]:
        """Generate borrowing activity report."""
        db = get_db()
        
        if group_by == "day":
            date_format = "%Y-%m-%d"
        elif group_by == "week":
            date_format = "%Y-W%W"
        elif group_by == "month":
            date_format = "%Y-%m"
        else:
            date_format = "%Y-%m-%d"
        
        rows = db.fetch_all(
            f"""SELECT strftime('{date_format}', borrowed_date) as period,
                  COUNT(*) as total_borrowings,
                  SUM(CASE WHEN status = 'returned' THEN 1 ELSE 0 END) as returned,
                  SUM(CASE WHEN status = 'borrowed' THEN 1 ELSE 0 END) as active,
                  SUM(CASE WHEN status = 'overdue' THEN 1 ELSE 0 END) as overdue
               FROM borrowings
               WHERE borrowed_date BETWEEN ? AND ? AND deleted_at IS NULL
               GROUP BY period
               ORDER BY period""",
            (date_from, date_to)
        )
        return [dict(row) for row in rows]
    
    @classmethod
    def overdue_report(cls, date_from: str, date_to: str) -> List[Dict[str, Any]]:
        """Generate overdue books report."""
        db = get_db()
        rows = db.fetch_all(
            """SELECT b.*, m.first_name, m.last_name, m.member_number, m.email,
                  bk.title, bk.isbn, bk.author_id
               FROM borrowings b
               JOIN members m ON b.member_id = m.id
               JOIN books bk ON b.book_id = bk.id
               WHERE b.status = 'borrowed' AND b.due_date < ?
                 AND b.due_date >= ? AND b.deleted_at IS NULL
               ORDER BY b.due_date""",
            (date_to, date_from)
        )
        
        result = []
        for row in rows:
            borrowing = Borrowing(**{k: v for k, v in row.items() if k in Borrowing.FIELDS})
            d = borrowing.to_dict()
            d["member_name"] = f"{row['first_name']} {row['last_name']}"
            d["member_number"] = row["member_number"]
            d["member_email"] = row["email"]
            d["book_title"] = row["title"]
            d["book_isbn"] = row["isbn"]
            d["days_overdue"] = borrowing.days_overdue()
            result.append(d)
        return result
    
    @classmethod
    def fine_collection_report(cls, date_from: str, date_to: str) -> Dict[str, Any]:
        """Generate fine collection report."""
        db = get_db()
        
        collected = db.fetch_one(
            """SELECT COUNT(*) as count, COALESCE(SUM(amount), 0) as total
               FROM fines
               WHERE status = 'paid' AND paid_date BETWEEN ? AND ? AND deleted_at IS NULL""",
            (date_from, date_to)
        )
        
        waived = db.fetch_one(
            """SELECT COUNT(*) as count, COALESCE(SUM(amount), 0) as total
               FROM fines
               WHERE status = 'waived' AND waived_reason IS NOT NULL
                 AND updated_at BETWEEN ? AND ? AND deleted_at IS NULL""",
            (date_from, date_to)
        )
        
        pending = db.fetch_one(
            """SELECT COUNT(*) as count, COALESCE(SUM(amount), 0) as total
               FROM fines
               WHERE status IN ('pending', 'partial') AND deleted_at IS NULL"""
        )
        
        by_method = db.fetch_all(
            """SELECT payment_method, COUNT(*) as count, COALESCE(SUM(amount), 0) as total
               FROM fine_payments
               WHERE payment_date BETWEEN ? AND ?
               GROUP BY payment_method""",
            (date_from, date_to)
        )
        
        return {
            "collected": dict(collected) if collected else {"count": 0, "total": 0},
            "waived": dict(waived) if waived else {"count": 0, "total": 0},
            "pending": dict(pending) if pending else {"count": 0, "total": 0},
            "by_payment_method": [dict(row) for row in by_method]
        }
    
    @classmethod
    def popular_books_report(cls, date_from: str, date_to: str, limit: int = 20) -> List[Dict[str, Any]]:
        """Generate popular books report."""
        db = get_db()
        rows = db.fetch_all(
            """SELECT bk.*, COUNT(br.id) as borrow_count,
                  COUNT(DISTINCT br.member_id) as unique_borrowers
               FROM books bk
               JOIN borrowings br ON bk.id = br.book_id
               WHERE br.borrowed_date BETWEEN ? AND ?
                 AND br.deleted_at IS NULL AND bk.deleted_at IS NULL
               GROUP BY bk.id
               ORDER BY borrow_count DESC
               LIMIT ?""",
            (date_from, date_to, limit)
        )
        return [dict(row) for row in rows]
    
    @classmethod
    def popular_authors_report(cls, date_from: str, date_to: str, limit: int = 20) -> List[Dict[str, Any]]:
        """Generate popular authors report."""
        db = get_db()
        rows = db.fetch_all(
            """SELECT a.*, COUNT(br.id) as borrow_count
               FROM authors a
               JOIN books bk ON a.id = bk.author_id
               JOIN borrowings br ON bk.id = br.book_id
               WHERE br.borrowed_date BETWEEN ? AND ?
                 AND br.deleted_at IS NULL AND bk.deleted_at IS NULL AND a.deleted_at IS NULL
               GROUP BY a.id
               ORDER BY borrow_count DESC
               LIMIT ?""",
            (date_from, date_to, limit)
        )
        return [dict(row) for row in rows]
    
    @classmethod
    def member_activity_report(cls, date_from: str, date_to: str) -> List[Dict[str, Any]]:
        """Generate member activity report."""
        db = get_db()
        rows = db.fetch_all(
            """SELECT m.*,
                  COUNT(DISTINCT br.id) as total_borrowings,
                  COUNT(DISTINCT CASE WHEN br.status = 'borrowed' THEN br.id END) as active_borrowings,
                  COUNT(DISTINCT f.id) as total_fines,
                  COALESCE(SUM(f.amount), 0) as total_fine_amount
               FROM members m
               LEFT JOIN borrowings br ON m.id = br.member_id
                   AND br.borrowed_date BETWEEN ? AND ? AND br.deleted_at IS NULL
               LEFT JOIN fines f ON m.id = f.member_id
                   AND f.issued_date BETWEEN ? AND ? AND f.deleted_at IS NULL
               WHERE m.deleted_at IS NULL
               GROUP BY m.id
               ORDER BY total_borrowings DESC""",
            (date_from, date_to, date_from, date_to)
        )
        return [dict(row) for row in rows]
    
    @classmethod
    def inventory_report(cls) -> Dict[str, Any]:
        """Generate inventory summary report."""
        db = get_db()
        
        total_books = db.fetch_one("SELECT COUNT(*) as c FROM books WHERE deleted_at IS NULL")["c"]
        total_copies = db.fetch_one("SELECT COALESCE(SUM(total_copies), 0) as c FROM books WHERE deleted_at IS NULL")["c"]
        available_copies = db.fetch_one("SELECT COALESCE(SUM(available_copies), 0) as c FROM books WHERE deleted_at IS NULL")["c"]
        borrowed_copies = total_copies - available_copies
        
        by_genre = db.fetch_all(
            "SELECT genre, COUNT(*) as count, COALESCE(SUM(total_copies), 0) as copies FROM books WHERE deleted_at IS NULL GROUP BY genre ORDER BY count DESC"
        )
        
        by_language = db.fetch_all(
            "SELECT language, COUNT(*) as count FROM books WHERE deleted_at IS NULL GROUP BY language ORDER BY count DESC"
        )
        
        low_stock = db.fetch_all(
            "SELECT * FROM books WHERE available_copies <= 2 AND deleted_at IS NULL ORDER BY available_copies"
        )
        
        return {
            "total_titles": total_books,
            "total_copies": total_copies,
            "available_copies": available_copies,
            "borrowed_copies": borrowed_copies,
            "by_genre": [dict(row) for row in by_genre],
            "by_language": [dict(row) for row in by_language],
            "low_stock": [Book(**row).to_dict() for row in low_stock]
        }
    
    @classmethod
    def export_to_csv(cls, data: List[Dict[str, Any]], filename: str) -> bytes:
        """Export report data to CSV format."""
        if not data:
            return b""
        
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)
        
        return output.getvalue().encode('utf-8')
    
    @classmethod
    def get_dashboard_stats(cls) -> Dict[str, Any]:
        """Get statistics for dashboard."""
        db = get_db()
        today = date.today().isoformat()
        
        stats = {}
        stats["total_books"] = db.fetch_one("SELECT COUNT(*) as c FROM books WHERE deleted_at IS NULL")["c"]
        stats["total_members"] = db.fetch_one("SELECT COUNT(*) as c FROM members WHERE deleted_at IS NULL")["c"]
        stats["active_borrowings"] = db.fetch_one("SELECT COUNT(*) as c FROM borrowings WHERE status = 'borrowed' AND deleted_at IS NULL")["c"]
        stats["overdue_books"] = db.fetch_one("SELECT COUNT(*) as c FROM borrowings WHERE status = 'borrowed' AND due_date < ? AND deleted_at IS NULL", (today,))["c"]
        stats["pending_reservations"] = db.fetch_one("SELECT COUNT(*) as c FROM reservations WHERE status = 'pending' AND deleted_at IS NULL")["c"]
        stats["pending_fines"] = db.fetch_one("SELECT COUNT(*) as c FROM fines WHERE status IN ('pending', 'partial') AND deleted_at IS NULL")["c"]
        stats["total_fines_owed"] = db.fetch_one("SELECT COALESCE(SUM(amount), 0) as c FROM fines WHERE status IN ('pending', 'partial') AND deleted_at IS NULL")["c"]
        
        return stats