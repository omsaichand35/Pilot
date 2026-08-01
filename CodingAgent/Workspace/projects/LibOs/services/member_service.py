"""Member service for member management business logic."""

from __future__ import annotations
import logging
import re
from typing import Optional, List, Dict, Any
from datetime import date, timedelta
from models.member import Member
from models.borrowing import Borrowing
from models.fine import Fine
from models.reservation import Reservation
from models.activity_log import ActivityLog
from database.connection import get_db

logger = logging.getLogger(__name__)


class MemberService:
    """Business logic for member operations."""
    
    MEMBERSHIP_TYPES = ("standard", "premium", "student", "senior")
    STATUSES = ("active", "inactive", "suspended", "expired")
    
    @classmethod
    def generate_member_number(cls) -> str:
        """Generate unique member number."""
        db = get_db()
        while True:
            number = f"LIB{secrets.token_hex(4).upper()}"
            if not Member.find_by_member_number(number):
                return number
    
    @classmethod
    def create_member(cls, data: Dict[str, Any], user_id: Optional[int] = None) -> Member:
        """Create a new member."""
        email = data.get("email", "").lower()
        if Member.find_by_email(email):
            raise ValueError("Member with this email already exists")
        
        if not cls._validate_email(email):
            raise ValueError("Invalid email format")
        
        phone = data.get("phone")
        if phone and not cls._validate_phone(phone):
            raise ValueError("Invalid phone format (use E.164: +1XXXXXXXXXX)")
        
        membership_type = data.get("membership_type", "standard")
        if membership_type not in cls.MEMBERSHIP_TYPES:
            raise ValueError(f"Invalid membership type. Must be one of: {cls.MEMBERSHIP_TYPES}")
        
        status = data.get("status", "active")
        if status not in cls.STATUSES:
            raise ValueError(f"Invalid status. Must be one of: {cls.STATUSES}")
        
        data["member_number"] = cls.generate_member_number()
        data["email"] = email
        if not data.get("join_date"):
            data["join_date"] = date.today().isoformat()
        if not data.get("expiry_date"):
            data["expiry_date"] = (date.today() + timedelta(days=365)).isoformat()
        
        member = Member(**data)
        member.save()
        
        ActivityLog.log_action(
            user_id=user_id,
            action="member_created",
            entity_type="member",
            entity_id=member.id,
            new_values=member.to_dict()
        )
        
        logger.info(f"Member created: {member.member_number} - {member.first_name} {member.last_name}")
        return member
    
    @classmethod
    def update_member(cls, member_id: int, data: Dict[str, Any], user_id: Optional[int] = None) -> Member:
        """Update an existing member."""
        member = Member.find_by_id(member_id)
        if not member:
            raise ValueError("Member not found")
        
        old_values = member.to_dict()
        
        if "email" in data:
            email = data["email"].lower()
            if email != member.email:
                if Member.find_by_email(email):
                    raise ValueError("Email already in use")
                if not cls._validate_email(email):
                    raise ValueError("Invalid email format")
                data["email"] = email
        
        if "phone" in data and data["phone"]:
            if not cls._validate_phone(data["phone"]):
                raise ValueError("Invalid phone format")
        
        if "membership_type" in data:
            if data["membership_type"] not in cls.MEMBERSHIP_TYPES:
                raise ValueError(f"Invalid membership type")
        
        if "status" in data:
            if data["status"] not in cls.STATUSES:
                raise ValueError(f"Invalid status")
        
        for key, value in data.items():
            if hasattr(member, key) and key not in ("id", "member_number", "created_at", "updated_at", "deleted_at"):
                setattr(member, key, value)
        
        member.save()
        
        ActivityLog.log_action(
            user_id=user_id,
            action="member_updated",
            entity_type="member",
            entity_id=member.id,
            old_values=old_values,
            new_values=member.to_dict()
        )
        
        logger.info(f"Member updated: {member.member_number}")
        return member
    
    @classmethod
    def delete_member(cls, member_id: int, user_id: Optional[int] = None) -> bool:
        """Soft delete a member if no active borrowings or unpaid fines."""
        member = Member.find_by_id(member_id)
        if not member:
            raise ValueError("Member not found")
        
        active_borrowings = [b for b in Borrowing.find_by_member(member_id) if b.status == "borrowed"]
        if active_borrowings:
            raise ValueError("Cannot delete member with active borrowings")
        
        unpaid_fines = Fine.find_by_member(member_id, status="pending")
        unpaid_fines += Fine.find_by_member(member_id, status="partial")
        if unpaid_fines:
            raise ValueError("Cannot delete member with unpaid fines")
        
        active_reservations = [r for r in Reservation.find_by_member(member_id) if r.status == "pending"]
        if active_reservations:
            raise ValueError("Cannot delete member with pending reservations")
        
        member.soft_delete()
        
        ActivityLog.log_action(
            user_id=user_id,
            action="member_deleted",
            entity_type="member",
            entity_id=member.id,
            old_values=member.to_dict()
        )
        
        logger.info(f"Member deleted: {member.member_number}")
        return True
    
    @classmethod
    def search_members(cls, query: str = "", filters: Optional[Dict] = None,
                       page: int = 1, per_page: int = 20) -> Dict[str, Any]:
        """Search members with filters and pagination."""
        filters = filters or {}
        conditions = ["deleted_at IS NULL"]
        params = []
        
        if query:
            conditions.append("(first_name LIKE ? OR last_name LIKE ? OR email LIKE ? OR member_number LIKE ? OR phone LIKE ?)")
            q = f"%{query}%"
            params.extend([q, q, q, q, q])
        
        if filters.get("status"):
            conditions.append("status = ?")
            params.append(filters["status"])
        
        if filters.get("membership_type"):
            conditions.append("membership_type = ?")
            params.append(filters["membership_type"])
        
        where_clause = " AND ".join(conditions)
        
        db = get_db()
        
        count_row = db.fetch_one(
            f"SELECT COUNT(*) as total FROM members WHERE {where_clause}",
            tuple(params)
        )
        total = count_row["total"] if count_row else 0
        
        offset = (page - 1) * per_page
        rows = db.fetch_all(
            f"SELECT * FROM members WHERE {where_clause} ORDER BY last_name, first_name LIMIT ? OFFSET ?",
            tuple(params + [per_page, offset])
        )
        
        members = [Member(**row).to_dict() for row in rows]
        
        return {
            "members": members,
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": (total + per_page - 1) // per_page
        }
    
    @classmethod
    def get_member_profile(cls, member_id: int) -> Optional[Dict[str, Any]]:
        """Get detailed member profile with history."""
        member = Member.find_by_id(member_id)
        if not member:
            return None
        
        result = member.to_dict()
        
        borrowings = Borrowing.find_by_member(member_id)
        result["borrowings"] = [b.to_dict() for b in borrowings]
        result["active_borrowings"] = [b.to_dict() for b in borrowings if b.status == "borrowed"]
        result["overdue_borrowings"] = [b.to_dict() for b in borrowings if b.is_overdue()]
        
        fines = Fine.find_by_member(member_id)
        result["fines"] = [f.to_dict() for f in fines]
        result["total_owed"] = Fine.total_owed_by_member(member_id)
        
        reservations = Reservation.find_by_member(member_id)
        result["reservations"] = [r.to_dict() for r in reservations]
        
        return result
    
    @classmethod
    def renew_membership(cls, member_id: int, years: int = 1, user_id: Optional[int] = None) -> Member:
        """Renew member's membership."""
        member = Member.find_by_id(member_id)
        if not member:
            raise ValueError("Member not found")
        
        old_expiry = member.expiry_date
        current_expiry = date.fromisoformat(member.expiry_date) if member.expiry_date else date.today()
        new_expiry = current_expiry + timedelta(days=365 * years)
        
        old_values = member.to_dict()
        member.expiry_date = new_expiry.isoformat()
        member.status = "active"
        member.save()
        
        ActivityLog.log_action(
            user_id=user_id,
            action="membership_renewed",
            entity_type="member",
            entity_id=member.id,
            old_values={"expiry_date": old_expiry},
            new_values={"expiry_date": new_expiry.isoformat()}
        )
        
        logger.info(f"Membership renewed for: {member.member_number} until {new_expiry}")
        return member
    
    @classmethod
    def check_expiring_memberships(cls, days: int = 30) -> List[Member]:
        """Get members with expiring memberships."""
        expiry_threshold = (date.today() + timedelta(days=days)).isoformat()
        db = get_db()
        rows = db.fetch_all(
            "SELECT * FROM members WHERE expiry_date <= ? AND status = 'active' AND deleted_at IS NULL",
            (expiry_threshold,)
        )
        return [Member(**row) for row in rows]
    
    @staticmethod
    def _validate_email(email: str) -> bool:
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, email))
    
    @staticmethod
    def _validate_phone(phone: str) -> bool:
        pattern = r'^\+[1-9]\d{1,14}$'
        return bool(re.match(pattern, phone))