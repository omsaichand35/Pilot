"""Fine service for fine management business logic."""

from __future__ import annotations
import logging
from typing import Optional, List, Dict, Any
from datetime import date
from models.fine import Fine
from models.member import Member
from models.borrowing import Borrowing
from models.activity_log import ActivityLog
from database.connection import get_db

logger = logging.getLogger(__name__)


class FineService:
    """Business logic for fine operations."""
    
    @classmethod
    def pay_fine(cls, fine_id: int, amount: Optional[float] = None,
                 user_id: Optional[int] = None, payment_method: str = "cash") -> Fine:
        """Process a fine payment."""
        fine = Fine.find_by_id(fine_id)
        if not fine:
            raise ValueError("Fine not found")
        
        if fine.status in ("paid", "waived"):
            raise ValueError("Fine already paid or waived")
        
        old_values = fine.to_dict()
        fine.pay(amount)
        
        ActivityLog.log_action(
            user_id=user_id,
            action="fine_paid",
            entity_type="fine",
            entity_id=fine.id,
            old_values=old_values,
            new_values={**fine.to_dict(), "payment_method": payment_method, "amount_paid": amount or fine.amount}
        )
        
        logger.info(f"Fine paid: {fine_id}, amount: ${amount or fine.amount:.2f}")
        return fine
    
    @classmethod
    def waive_fine(cls, fine_id: int, user_id: int, reason: str) -> Fine:
        """Waive a fine (admin only)."""
        fine = Fine.find_by_id(fine_id)
        if not fine:
            raise ValueError("Fine not found")
        
        if fine.status in ("paid", "waived"):
            raise ValueError("Fine already paid or waived")
        
        old_values = fine.to_dict()
        fine.waive(user_id, reason)
        
        ActivityLog.log_action(
            user_id=user_id,
            action="fine_waived",
            entity_type="fine",
            entity_id=fine.id,
            old_values=old_values,
            new_values=fine.to_dict()
        )
        
        logger.info(f"Fine waived: {fine_id} by user {user_id}, reason: {reason}")
        return fine
    
    @classmethod
    def create_manual_fine(cls, member_id: int, amount: float, reason: str,
                           borrowing_id: Optional[int] = None, user_id: Optional[int] = None) -> Fine:
        """Create a manual fine (damage, lost, etc.)."""
        fine = Fine.create_manual(member_id, amount, reason, borrowing_id)
        
        ActivityLog.log_action(
            user_id=user_id,
            action="fine_created_manual",
            entity_type="fine",
            entity_id=fine.id,
            new_values=fine.to_dict()
        )
        
        logger.info(f"Manual fine created: Member {member_id}, ${amount:.2f}, reason: {reason}")
        return fine
    
    @classmethod
    def get_member_fines(cls, member_id: int, status: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get all fines for a member with details."""
        fines = Fine.find_by_member(member_id, status)
        result = []
        for fine in fines:
            d = fine.to_dict()
            borrowing = fine.get_borrowing()
            if borrowing:
                book = borrowing.get_book()
                d["book_title"] = book.title if book else "Unknown"
                d["borrowed_date"] = borrowing.borrowed_date
                d["due_date"] = borrowing.due_date
            result.append(d)
        return result
    
    @classmethod
    def get_pending_fines(cls) -> List[Dict[str, Any]]:
        """Get all pending fines with member details."""
        fines = Fine.find_pending()
        result = []
        for fine in fines:
            d = fine.to_dict()
            member = fine.get_member()
            if member:
                d["member_name"] = f"{member.first_name} {member.last_name}"
                d["member_number"] = member.member_number
                d["member_email"] = member.email
            borrowing = fine.get_borrowing()
            if borrowing:
                book = borrowing.get_book()
                d["book_title"] = book.title if book else "Unknown"
            result.append(d)
        return result
    
    @classmethod
    def get_fine_summary(cls) -> Dict[str, Any]:
        """Get fine statistics summary."""
        db = get_db()
        
        total_pending = db.fetch_one(
            "SELECT COALESCE(SUM(amount), 0) as total FROM fines WHERE status IN ('pending', 'partial') AND deleted_at IS NULL"
        )["total"]
        
        total_paid = db.fetch_one(
            "SELECT COALESCE(SUM(amount), 0) as total FROM fines WHERE status = 'paid' AND deleted_at IS NULL"
        )["total"]
        
        total_waived = db.fetch_one(
            "SELECT COALESCE(SUM(amount), 0) as total FROM fines WHERE status = 'waived' AND deleted_at IS NULL"
        )["total"]
        
        pending_count = db.fetch_one(
            "SELECT COUNT(*) as c FROM fines WHERE status IN ('pending', 'partial') AND deleted_at IS NULL"
        )["c"]
        
        paid_count = db.fetch_one(
            "SELECT COUNT(*) as c FROM fines WHERE status = 'paid' AND deleted_at IS NULL"
        )["c"]
        
        waived_count = db.fetch_one(
            "SELECT COUNT(*) as c FROM fines WHERE status = 'waived' AND deleted_at IS NULL"
        )["c"]
        
        by_reason = db.fetch_all(
            "SELECT reason, COUNT(*) as count, COALESCE(SUM(amount), 0) as total FROM fines WHERE deleted_at IS NULL GROUP BY reason"
        )
        
        return {
            "total_pending_amount": float(total_pending),
            "total_paid_amount": float(total_paid),
            "total_waived_amount": float(total_waived),
            "pending_count": pending_count,
            "paid_count": paid_count,
            "waived_count": waived_count,
            "by_reason": [dict(row) for row in by_reason]
        }
    
    @classmethod
    def bulk_waive_fines(cls, fine_ids: List[int], user_id: int, reason: str) -> int:
        """Waive multiple fines at once."""
        count = 0
        for fine_id in fine_ids:
            try:
                cls.waive_fine(fine_id, user_id, reason)
                count += 1
            except Exception as e:
                logger.error(f"Failed to waive fine {fine_id}: {e}")
        
        if count > 0:
            ActivityLog.log_action(
                user_id=user_id,
                action="fines_bulk_waived",
                entity_type="fine",
                entity_id=0,
                new_values={"count": count, "reason": reason}
            )
        
        return count
    
    @classmethod
    def search_fines(cls, filters: Optional[Dict] = None,
                     page: int = 1, per_page: int = 20) -> Dict[str, Any]:
        """Search fines with filters."""
        filters = filters or {}
        conditions = ["f.deleted_at IS NULL"]
        params = []
        
        if filters.get("member_id"):
            conditions.append("f.member_id = ?")
            params.append(filters["member_id"])
        
        if filters.get("status"):
            conditions.append("f.status = ?")
            params.append(filters["status"])
        
        if filters.get("reason"):
            conditions.append("f.reason = ?")
            params.append(filters["reason"])
        
        if filters.get("date_from"):
            conditions.append("f.issued_date >= ?")
            params.append(filters["date_from"])
        
        if filters.get("date_to"):
            conditions.append("f.issued_date <= ?")
            params.append(filters["date_to"])
        
        if filters.get("min_amount"):
            conditions.append("f.amount >= ?")
            params.append(filters["min_amount"])
        
        if filters.get("max_amount"):
            conditions.append("f.amount <= ?")
            params.append(filters["max_amount"])
        
        where_clause = " AND ".join(conditions)
        
        db = get_db()
        
        count_row = db.fetch_one(
            f"SELECT COUNT(*) as total FROM fines f WHERE {where_clause}",
            tuple(params)
        )
        total = count_row["total"] if count_row else 0
        
        offset = (page - 1) * per_page
        rows = db.fetch_all(
            f"""SELECT f.*, m.first_name, m.last_name, m.member_number
               FROM fines f
               JOIN members m ON f.member_id = m.id
               WHERE {where_clause}
               ORDER BY f.issued_date DESC
               LIMIT ? OFFSET ?""",
            tuple(params + [per_page, offset])
        )
        
        fines = []
        for row in rows:
            f = Fine(**{k: v for k, v in row.items() if k in Fine.FIELDS})
            d = f.to_dict()
            d["member_name"] = f"{row['first_name']} {row['last_name']}"
            d["member_number"] = row["member_number"]
            fines.append(d)
        
        return {
            "fines": fines,
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": (total + per_page - 1) // per_page
        }