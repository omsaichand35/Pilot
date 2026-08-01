"""Database migration system for schema versioning."""
import sqlite3
import logging
from typing import List, Tuple, Optional
from database.connection import DatabaseConnection, DatabaseError

logger = logging.getLogger(__name__)

MIGRATIONS: List[Tuple[int, str]] = [
    (1, """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'member',
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now')),
            deleted_at TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);
        CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
    """),
    (2, """
        CREATE TABLE IF NOT EXISTS staff (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER UNIQUE NOT NULL,
            employee_id TEXT UNIQUE NOT NULL,
            hire_date TEXT NOT NULL,
            department TEXT NOT NULL,
            position TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now')),
            deleted_at TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
        );
        CREATE INDEX IF NOT EXISTS idx_staff_employee_id ON staff(employee_id);
    """),
    (3, """
        CREATE TABLE IF NOT EXISTS authors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            biography TEXT,
            birth_date TEXT,
            death_date TEXT,
            nationality TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now')),
            deleted_at TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_authors_name ON authors(last_name, first_name);
    """),
    (4, """
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            isbn TEXT UNIQUE NOT NULL,
            title TEXT NOT NULL,
            subtitle TEXT,
            author_id INTEGER,
            publisher TEXT,
            publication_year INTEGER,
            edition TEXT,
            pages INTEGER,
            language TEXT DEFAULT 'en',
            genre TEXT,
            description TEXT,
            cover_image_path TEXT,
            total_copies INTEGER NOT NULL DEFAULT 1,
            available_copies INTEGER NOT NULL DEFAULT 1,
            location TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now')),
            deleted_at TEXT,
            FOREIGN KEY (author_id) REFERENCES authors(id) ON DELETE SET NULL
        );
        CREATE INDEX IF NOT EXISTS idx_books_author ON books(author_id);
        CREATE INDEX IF NOT EXISTS idx_books_isbn ON books(isbn);
        CREATE INDEX IF NOT EXISTS idx_books_title ON books(title);
    """),
    (5, """
        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_number TEXT UNIQUE NOT NULL,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT,
            address TEXT,
            date_of_birth TEXT,
            membership_type TEXT NOT NULL DEFAULT 'standard',
            status TEXT NOT NULL DEFAULT 'active',
            join_date TEXT NOT NULL DEFAULT (date('now')),
            expiry_date TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now')),
            deleted_at TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_members_email ON members(email);
        CREATE INDEX IF NOT EXISTS idx_members_member_number ON members(member_number);
    """),
    (6, """
        CREATE TABLE IF NOT EXISTS borrowings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER NOT NULL,
            member_id INTEGER NOT NULL,
            borrowed_date TEXT NOT NULL,
            due_date TEXT NOT NULL,
            returned_date TEXT,
            status TEXT NOT NULL DEFAULT 'borrowed',
            renewed_count INTEGER NOT NULL DEFAULT 0,
            notes TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now')),
            deleted_at TEXT,
            FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE RESTRICT,
            FOREIGN KEY (member_id) REFERENCES members(id) ON DELETE RESTRICT
        );
        CREATE INDEX IF NOT EXISTS idx_borrowings_book_member ON borrowings(book_id, member_id);
        CREATE INDEX IF NOT EXISTS idx_borrowings_due_date ON borrowings(due_date);
        CREATE INDEX IF NOT EXISTS idx_borrowings_status ON borrowings(status);
    """),
    (7, """
        CREATE TABLE IF NOT EXISTS fines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            borrowing_id INTEGER,
            member_id INTEGER NOT NULL,
            amount REAL NOT NULL DEFAULT 0.0,
            reason TEXT NOT NULL DEFAULT 'overdue',
            status TEXT NOT NULL DEFAULT 'pending',
            issued_date TEXT NOT NULL,
            paid_date TEXT,
            waived_by INTEGER,
            waived_reason TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now')),
            deleted_at TEXT,
            FOREIGN KEY (borrowing_id) REFERENCES borrowings(id) ON DELETE SET NULL,
            FOREIGN KEY (member_id) REFERENCES members(id) ON DELETE RESTRICT,
            FOREIGN KEY (waived_by) REFERENCES users(id) ON DELETE SET NULL
        );
        CREATE INDEX IF NOT EXISTS idx_fines_member_status ON fines(member_id, status);
    """),
    (8, """
        CREATE TABLE IF NOT EXISTS reservations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER NOT NULL,
            member_id INTEGER NOT NULL,
            reserved_date TEXT NOT NULL DEFAULT (date('now')),
            expiry_date TEXT,
            status TEXT NOT NULL DEFAULT 'pending',
            notified_date TEXT,
            fulfilled_date TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now')),
            deleted_at TEXT,
            FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE RESTRICT,
            FOREIGN KEY (member_id) REFERENCES members(id) ON DELETE RESTRICT
        );
        CREATE INDEX IF NOT EXISTS idx_reservations_book_status ON reservations(book_id, status);
    """),
    (9, """
        CREATE TABLE IF NOT EXISTS activity_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            action TEXT NOT NULL,
            entity_type TEXT NOT NULL,
            entity_id INTEGER,
            old_values TEXT,
            new_values TEXT,
            ip_address TEXT,
            user_agent TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
        );
        CREATE INDEX IF NOT EXISTS idx_activity_logs_user_created ON activity_logs(user_id, created_at);
    """),
    (10, """
        CREATE TABLE IF NOT EXISTS settings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            key TEXT UNIQUE NOT NULL,
            value TEXT NOT NULL,
            description TEXT,
            is_encrypted INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
    """),
    (11, """
        CREATE TABLE IF NOT EXISTS backups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            file_path TEXT NOT NULL,
            size_bytes INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            started_at TEXT NOT NULL,
            completed_at TEXT,
            error_message TEXT
        );
    """),
]


class MigrationError(DatabaseError):
    """Migration-specific error."""
    pass


class MigrationRunner:
    """Applies and tracks database migrations."""

    def __init__(self, db: Optional[DatabaseConnection] = None):
        self.db = db or DatabaseConnection()
        self._ensure_migration_table()

    def _ensure_migration_table(self) -> None:
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version INTEGER PRIMARY KEY,
                applied_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
        """)

    def get_version(self) -> int:
        """Get current schema version."""
        row = self.db.fetch_one("SELECT MAX(version) as v FROM schema_migrations")
        return row["v"] if row and row["v"] else 0

    def apply_migrations(self) -> int:
        """Apply all pending migrations. Returns number applied."""
        current = self.get_version()
        applied = 0
        for version, sql in MIGRATIONS:
            if version > current:
                logger.info(f"Applying migration {version}")
                try:
                    with self.db.transaction() as conn:
                        conn.executescript(sql)
                        conn.execute(
                            "INSERT INTO schema_migrations (version) VALUES (?)",
                            (version,)
                        )
                    applied += 1
                except sqlite3.Error as e:
                    logger.error(f"Migration {version} failed: {e}")
                    raise MigrationError(f"Migration {version} failed: {e}") from e
        if applied:
            logger.info(f"Applied {applied} migrations")
        return applied

    def rollback(self, target_version: int) -> None:
        """Rollback to target version (not fully implemented for SQLite)."""
        raise NotImplementedError("Rollback not supported in this version")


def run_migrations() -> int:
    """Convenience function to run all pending migrations."""
    runner = MigrationRunner()
    return runner.apply_migrations()