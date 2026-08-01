"""Date and time utilities."""
from datetime import datetime, date, timedelta, timezone
from typing import Optional, Union


def now_utc() -> datetime:
    """Get current UTC datetime with timezone."""
    return datetime.now(timezone.utc)


def now_utc_iso() -> str:
    """Get current UTC datetime as ISO 8601 string."""
    return now_utc().isoformat()


def today_iso() -> str:
    """Get today's date as ISO string."""
    return date.today().isoformat()


def parse_iso_date(date_str: str) -> date:
    """Parse ISO date string to date object."""
    return date.fromisoformat(date_str)


def parse_iso_datetime(dt_str: str) -> datetime:
    """Parse ISO datetime string to datetime object."""
    return datetime.fromisoformat(dt_str.replace('Z', '+00:00'))


def format_date(dt: Union[date, datetime], fmt: str = "%Y-%m-%d") -> str:
    """Format date/datetime as string."""
    if isinstance(dt, datetime):
        return dt.strftime(fmt)
    return dt.strftime(fmt)


def format_datetime(dt: datetime, fmt: str = "%Y-%m-%d %H:%M:%S") -> str:
    """Format datetime as string."""
    return dt.strftime(fmt)


def days_between(start: Union[date, str], end: Union[date, str]) -> int:
    """Calculate days between two dates."""
    if isinstance(start, str):
        start = parse_iso_date(start)
    if isinstance(end, str):
        end = parse_iso_date(end)
    return (end - start).days


def add_days(base: Union[date, str], days: int) -> date:
    """Add days to a date."""
    if isinstance(base, str):
        base = parse_iso_date(base)
    return base + timedelta(days=days)


def subtract_days(base: Union[date, str], days: int) -> date:
    """Subtract days from a date."""
    return add_days(base, -days)


def is_overdue(due_date: Union[date, str], check_date: Optional[Union[date, str]] = None) -> bool:
    """Check if a date is overdue."""
    if isinstance(due_date, str):
        due_date = parse_iso_date(due_date)
    if check_date is None:
        check_date = date.today()
    elif isinstance(check_date, str):
        check_date = parse_iso_date(check_date)
    return check_date > due_date


def days_overdue(due_date: Union[date, str], check_date: Optional[Union[date, str]] = None) -> int:
    """Calculate days overdue."""
    if isinstance(due_date, str):
        due_date = parse_iso_date(due_date)
    if check_date is None:
        check_date = date.today()
    elif isinstance(check_date, str):
        check_date = parse_iso_date(check_date)
    
    if check_date <= due_date:
        return 0
    return (check_date - due_date).days


def start_of_day(dt: datetime) -> datetime:
    """Get start of day for datetime."""
    return dt.replace(hour=0, minute=0, second=0, microsecond=0)


def end_of_day(dt: datetime) -> datetime:
    """Get end of day for datetime."""
    return dt.replace(hour=23, minute=59, second=59, microsecond=999999)


def start_of_week(dt: Union[date, datetime], monday: bool = True) -> date:
    """Get start of week (Monday or Sunday)."""
    if isinstance(dt, datetime):
        dt = dt.date()
    weekday = dt.weekday()  # Monday=0
    if not monday:
        weekday = (weekday + 1) % 7
    return dt - timedelta(days=weekday)


def end_of_week(dt: Union[date, datetime], monday: bool = True) -> date:
    """Get end of week."""
    return start_of_week(dt, monday) + timedelta(days=6)


def start_of_month(dt: Union[date, datetime]) -> date:
    """Get first day of month."""
    if isinstance(dt, datetime):
        dt = dt.date()
    return dt.replace(day=1)


def end_of_month(dt: Union[date, datetime]) -> date:
    """Get last day of month."""
    if isinstance(dt, datetime):
        dt = dt.date()
    if dt.month == 12:
        return dt.replace(year=dt.year + 1, month=1, day=1) - timedelta(days=1)
    return dt.replace(month=dt.month + 1, day=1) - timedelta(days=1)


def age_from_birthdate(birthdate: Union[date, str], reference: Optional[Union[date, str]] = None) -> int:
    """Calculate age from birthdate."""
    if isinstance(birthdate, str):
        birthdate = parse_iso_date(birthdate)
    if reference is None:
        reference = date.today()
    elif isinstance(reference, str):
        reference = parse_iso_date(reference)
    
    age = reference.year - birthdate.year
    if (reference.month, reference.day) < (birthdate.month, birthdate.day):
        age -= 1
    return age


def date_range(start: Union[date, str], end: Union[date, str]) -> list[date]:
    """Generate list of dates between start and end inclusive."""
    if isinstance(start, str):
        start = parse_iso_date(start)
    if isinstance(end, str):
        end = parse_iso_date(end)
    
    dates = []
    current = start
    while current <= end:
        dates.append(current)
        current += timedelta(days=1)
    return dates


def business_days_between(start: Union[date, str], end: Union[date, str]) -> int:
    """Count business days (Mon-Fri) between two dates."""
    if isinstance(start, str):
        start = parse_iso_date(start)
    if isinstance(end, str):
        end = parse_iso_date(end)
    
    if start > end:
        start, end = end, start
    
    count = 0
    current = start
    while current <= end:
        if current.weekday() < 5:  # Mon-Fri
            count += 1
        current += timedelta(days=1)
    return count


def is_business_day(dt: Union[date, str]) -> bool:
    """Check if date is a business day."""
    if isinstance(dt, str):
        dt = parse_iso_date(dt)
    return dt.weekday() < 5


def next_business_day(dt: Union[date, str]) -> date:
    """Get next business day."""
    if isinstance(dt, str):
        dt = parse_iso_date(dt)
    next_day = dt + timedelta(days=1)
    while next_day.weekday() >= 5:
        next_day += timedelta(days=1)
    return next_day