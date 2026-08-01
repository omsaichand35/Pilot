"""Application constants and enumerations."""

APP_NAME = "LibOs"
APP_VERSION = "1.0.0"
DB_NAME = "library.db"

DEFAULT_LOAN_DAYS = 14
MAX_RENEWALS = 2
FINE_DAILY_RATE = 0.50
RESERVATION_HOLD_DAYS = 3

MEMBERSHIP_TYPES = ("standard", "premium", "student", "senior", "staff")
MEMBER_STATUSES = ("active", "inactive", "suspended", "expired")

BOOK_STATUSES = ("available", "borrowed", "reserved", "maintenance", "lost", "withdrawn")
BORROWING_STATUSES = ("borrowed", "returned", "overdue", "lost")
FINE_STATUSES = ("pending", "paid", "waived", "partial")
FINE_REASONS = ("overdue", "lost", "damaged", "other")
RESERVATION_STATUSES = ("pending", "ready", "fulfilled", "expired", "cancelled")

USER_ROLES = ("admin", "librarian", "assistant", "member")
STAFF_DEPARTMENTS = ("circulation", "reference", "acquisitions", "cataloging", "administration", "IT")

ACTIVITY_ACTIONS = (
    "create", "read", "update", "delete",
    "login", "logout", "borrow", "return", "renew",
    "reserve", "pay_fine", "waive_fine", "backup", "restore"
)

DATE_FORMAT = "%Y-%m-%d"
DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S"
ISO_DATE_FORMAT = "%Y-%m-%d"
ISO_DATETIME_FORMAT = "%Y-%m-%dT%H:%M:%S"

PAGINATION_DEFAULT = 25
PAGINATION_MAX = 100

THEMES = ("dark", "light", "system")
LANGUAGES = ("en", "es", "fr", "de")

ISBN10_WEIGHTS = list(range(10, 1, -1))
ISBN13_WEIGHTS = [1, 3] * 6 + [1]