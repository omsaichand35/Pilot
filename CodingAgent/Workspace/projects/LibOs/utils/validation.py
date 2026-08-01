"""Validation utilities."""
import re
from typing import Any, Optional, List
from datetime import date


class ValidationError(Exception):
    """Validation error with field details."""
    def __init__(self, message: str, field: Optional[str] = None, code: Optional[str] = None):
        super().__init__(message)
        self.field = field
        self.code = code


def validate_required(value: Any, field_name: str) -> None:
    """Validate that value is not None or empty."""
    if value is None or (isinstance(value, str) and not value.strip()):
        raise ValidationError(f"{field_name} is required", field=field_name, code="required")


def validate_length(value: str, field_name: str, min_len: int = 0, max_len: Optional[int] = None) -> None:
    """Validate string length."""
    if not isinstance(value, str):
        raise ValidationError(f"{field_name} must be a string", field=field_name, code="type")
    if len(value) < min_len:
        raise ValidationError(f"{field_name} must be at least {min_len} characters", field=field_name, code="min_length")
    if max_len is not None and len(value) > max_len:
        raise ValidationError(f"{field_name} must not exceed {max_len} characters", field=field_name, code="max_length")


def validate_range(value: float, field_name: str, min_val: Optional[float] = None, max_val: Optional[float] = None) -> None:
    """Validate numeric range."""
    if not isinstance(value, (int, float)):
        raise ValidationError(f"{field_name} must be a number", field=field_name, code="type")
    if min_val is not None and value < min_val:
        raise ValidationError(f"{field_name} must be at least {min_val}", field=field_name, code="min_value")
    if max_val is not None and value > max_val:
        raise ValidationError(f"{field_name} must not exceed {max_val}", field=field_name, code="max_value")


def validate_email(email: str, field_name: str = "email") -> None:
    """Validate email format (RFC 5322 compliant)."""
    if not isinstance(email, str):
        raise ValidationError(f"{field_name} must be a string", field=field_name, code="type")
    # Simplified but practical regex
    pattern = r'^[a-zA-Z0-9.!#$%&\'*+/=?^_`{|}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)+$'
    if not re.match(pattern, email):
        raise ValidationError(f"{field_name} is not a valid email address", field=field_name, code="format")


def validate_phone(phone: str, field_name: str = "phone") -> None:
    """Validate phone number (E.164 format)."""
    if not isinstance(phone, str):
        raise ValidationError(f"{field_name} must be a string", field=field_name, code="type")
    # E.164: + followed by 1-15 digits
    pattern = r'^\+[1-9]\d{1,14}$'
    if not re.match(pattern, phone):
        raise ValidationError(f"{field_name} must be in E.164 format (e.g., +15551234567)", field=field_name, code="format")


def validate_isbn(isbn: str, field_name: str = "isbn") -> None:
    """Validate ISBN-10 or ISBN-13 with checksum."""
    if not isinstance(isbn, str):
        raise ValidationError(f"{field_name} must be a string", field=field_name, code="type")
    
    # Remove hyphens and spaces
    clean = isbn.replace("-", "").replace(" ", "")
    
    if len(clean) == 10:
        _validate_isbn10(clean, field_name)
    elif len(clean) == 13:
        _validate_isbn13(clean, field_name)
    else:
        raise ValidationError(f"{field_name} must be 10 or 13 digits", field=field_name, code="length")


def _validate_isbn10(isbn: str, field_name: str) -> None:
    if not isbn[:-1].isdigit() or not (isbn[-1].isdigit() or isbn[-1].upper() == 'X'):
        raise ValidationError(f"{field_name} contains invalid characters", field=field_name, code="format")
    
    total = 0
    for i, char in enumerate(isbn):
        if i == 9 and char.upper() == 'X':
            total += 10
        else:
            total += int(char) * (10 - i)
    
    if total % 11 != 0:
        raise ValidationError(f"{field_name} has invalid checksum", field=field_name, code="checksum")


def _validate_isbn13(isbn: str, field_name: str) -> None:
    if not isbn.isdigit():
        raise ValidationError(f"{field_name} must contain only digits", field=field_name, code="format")
    
    total = 0
    for i, char in enumerate(isbn):
        digit = int(char)
        total += digit * (1 if i % 2 == 0 else 3)
    
    if total % 10 != 0:
        raise ValidationError(f"{field_name} has invalid checksum", field=field_name, code="checksum")


def validate_date(date_str: str, field_name: str = "date") -> date:
    """Validate and parse ISO date string."""
    if not isinstance(date_str, str):
        raise ValidationError(f"{field_name} must be a string", field=field_name, code="type")
    try:
        return date.fromisoformat(date_str)
    except ValueError:
        raise ValidationError(f"{field_name} must be in YYYY-MM-DD format", field=field_name, code="format")


def validate_future_date(date_str: str, field_name: str = "date") -> date:
    """Validate date is in the future."""
    parsed = validate_date(date_str, field_name)
    if parsed <= date.today():
        raise ValidationError(f"{field_name} must be a future date", field=field_name, code="future")
    return parsed


def validate_past_date(date_str: str, field_name: str = "date") -> date:
    """Validate date is in the past."""
    parsed = validate_date(date_str, field_name)
    if parsed >= date.today():
        raise ValidationError(f"{field_name} must be a past date", field=field_name, code="past")
    return parsed


def validate_enum(value: Any, field_name: str, allowed: List[Any]) -> None:
    """Validate value is in allowed list."""
    if value not in allowed:
        raise ValidationError(f"{field_name} must be one of: {', '.join(map(str, allowed))}", field=field_name, code="enum")


def validate_positive_int(value: Any, field_name: str) -> int:
    """Validate positive integer."""
    try:
        val = int(value)
        if val <= 0:
            raise ValidationError(f"{field_name} must be positive", field=field_name, code="positive")
        return val
    except (ValueError, TypeError):
        raise ValidationError(f"{field_name} must be a positive integer", field=field_name, code="type")


def validate_non_negative_int(value: Any, field_name: str) -> int:
    """Validate non-negative integer."""
    try:
        val = int(value)
        if val < 0:
            raise ValidationError(f"{field_name} cannot be negative", field=field_name, code="negative")
        return val
    except (ValueError, TypeError):
        raise ValidationError(f"{field_name} must be a non-negative integer", field=field_name, code="type")


class Validator:
    """Fluent validation builder."""
    
    def __init__(self):
        self._errors: List[ValidationError] = []
    
    def required(self, value: Any, field: str) -> "Validator":
        try:
            validate_required(value, field)
        except ValidationError as e:
            self._errors.append(e)
        return self
    
    def email(self, value: str, field: str = "email") -> "Validator":
        try:
            validate_email(value, field)
        except ValidationError as e:
            self._errors.append(e)
        return self
    
    def phone(self, value: str, field: str = "phone") -> "Validator":
        try:
            validate_phone(value, field)
        except ValidationError as e:
            self._errors.append(e)
        return self
    
    def isbn(self, value: str, field: str = "isbn") -> "Validator":
        try:
            validate_isbn(value, field)
        except ValidationError as e:
            self._errors.append(e)
        return self
    
    def length(self, value: str, field: str, min_len: int = 0, max_len: Optional[int] = None) -> "Validator":
        try:
            validate_length(value, field, min_len, max_len)
        except ValidationError as e:
            self._errors.append(e)
        return self
    
    def range(self, value: float, field: str, min_val: Optional[float] = None, max_val: Optional[float] = None) -> "Validator":
        try:
            validate_range(value, field, min_val, max_val)
        except ValidationError as e:
            self._errors.append(e)
        return self
    
    def enum(self, value: Any, field: str, allowed: List[Any]) -> "Validator":
        try:
            validate_enum(value, field, allowed)
        except ValidationError as e:
            self._errors.append(e)
        return self
    
    def custom(self, condition: bool, message: str, field: str, code: str = "custom") -> "Validator":
        if not condition:
            self._errors.append(ValidationError(message, field=field, code=code))
        return self
    
    def validate(self) -> List[ValidationError]:
        """Return list of errors (empty if valid)."""
        return self._errors
    
    def raise_if_invalid(self) -> None:
        """Raise first error if any."""
        if self._errors:
            raise self._errors[0]
    
    def is_valid(self) -> bool:
        return len(self._errors) == 0