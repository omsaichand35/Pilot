"""Configuration package for Library Management System."""
from config.settings import Settings
from config.constants import *

__all__ = ["Settings"] + [
    "APP_NAME", "APP_VERSION", "DB_NAME", "DEFAULT_LOAN_DAYS",
    "MAX_RENEWALS", "FINE_DAILY_RATE", "RESERVATION_HOLD_DAYS",
    "MEMBERSHIP_TYPES", "BOOK_STATUSES", "BORROWING_STATUSES",
    "FINE_STATUSES", "RESERVATION_STATUSES", "USER_ROLES"
]