from __future__ import annotations
import sqlite3
import threading
import time
import logging
from contextlib import contextmanager
from typing import Optional, Generator
from config.database import db_config


logger = logging.getLogger(__name__)


class DatabaseError(Exception):
    """Base exception for database errors."""
    pass


class ConnectionPool:
    """Thread-safe SQLite connection pool with retry logic and lifecycle management."""
    
    def __init__(self, config=None):
        self.config = config or db_config
        self._pool: list[sqlite3.Connection] = []
        self._lock = threading.Lock()
        self._closed = False
        self._local = threading.local()
        self._initialize_pool()
    
    def _initialize_pool(self) -> None:
        """Create initial pool of connections."""
        with self._lock:
            for _ in range(self.config.pool_size):
                conn = self._create_connection()
                self._pool.append(conn)
            logger.info(f"Connection pool initialized with {self.config.pool_size} connections")
    
    def _create_connection(self) -> sqlite3.Connection:
        """Create a new SQLite connection with configured pragmas."""
        conn = sqlite3.connect(
            self.config.database_path,
            timeout=self.config.timeout,
            check_same_thread=False
        )
        conn.row_factory = sqlite3.Row
        
        # Apply SQLite pragmas
        cursor = conn.cursor()
        if self.config.foreign_keys:
            cursor.execute("PRAGMA foreign_keys = ON")
        cursor.execute(f"PRAGMA journal_mode = {self.config.journal_mode}")
        cursor.execute(f"PRAGMA synchronous = {self.config.synchronous}")
        cursor.close()
        
        return conn
    
    def _get_thread_connection(self) -> Optional[sqlite3.Connection]:
        """Get connection bound to current thread."""
        return getattr(self._local, 'connection', None)
    
    def _set_thread_connection(self, conn: Optional[sqlite3.Connection]) -> None:
        """Bind connection to current thread."""
        if conn is None:
            if hasattr(self._local, 'connection'):
                delattr(self._local, 'connection')
        else:
            self._local.connection = conn
    
    def get_connection(self) -> sqlite3.Connection:
        """Get a connection from the pool with retry logic."""
        if self._closed:
            raise DatabaseError("Connection pool is closed")
        
        # Check for thread-local connection first
        thread_conn = self._get_thread_connection()
        if thread_conn:
            try:
                thread_conn.execute("SELECT 1")
                return thread_conn
            except sqlite3.Error:
                # Thread-local connection is stale
                self._set_thread_connection(None)
        
        last_exception = None
        for attempt in range(self.config.max_retries):
            with self._lock:
                if self._pool:
                    conn = self._pool.pop()
                elif len(self._pool) < self.config.pool_size * 2:
                    # Allow overflow up to 2x pool size
                    conn = self._create_connection()
                else:
                    conn = None
            
            if conn:
                try:
                    conn.execute("SELECT 1")
                    self._set_thread_connection(conn)
                    return conn
                except sqlite3.Error as e:
                    logger.warning(f"Connection validation failed: {e}")
                    try:
                        conn.close()
                    except Exception:
                        pass
                    conn = None
            
            if attempt < self.config.max_retries - 1:
                delay = self.config.retry_base_delay * (2 ** attempt)
                time.sleep(delay)
                last_exception = DatabaseError("No available connections in pool")
        
        raise last_exception or DatabaseError("Failed to acquire database connection")
    
    def return_connection(self, conn: Optional[sqlite3.Connection] = None) -> None:
        """Return a connection to the pool."""
        if conn is None:
            conn = self._get_thread_connection()
        
        if conn is None:
            return
        
        self._set_thread_connection(None)
        
        if self._closed:
            try:
                conn.close()
            except Exception:
                pass
            return
        
        try:
            conn.execute("SELECT 1")
            with self._lock:
                if len(self._pool) < self.config.pool_size:
                    self._pool.append(conn)
                else:
                    conn.close()
        except sqlite3.Error:
            try:
                conn.close()
            except Exception:
                pass
    
    @contextmanager
    def connection(self) -> Generator[sqlite3.Connection, None, None]:
        """Context manager for acquiring and releasing connections."""
        conn = self.get_connection()
        try:
            yield conn
        finally:
            self.return_connection(conn)
    
    @contextmanager
    def transaction(self) -> Generator[sqlite3.Connection, None, None]:
        """Context manager for database transactions."""
        conn = self.get_connection()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            self.return_connection(conn)
    
    def test_connectivity(self) -> bool:
        """Test database connectivity by executing a simple query."""
        try:
            with self.connection() as conn:
                conn.execute("SELECT 1").fetchone()
            logger.info("Database connectivity test passed")
            return True
        except Exception as e:
            logger.error(f"Database connectivity test failed: {e}")
            return False
    
    def execute(self, query: str, params: tuple = ()) -> sqlite3.Cursor:
        """Execute a query and return cursor."""
        with self.connection() as conn:
            return conn.execute(query, params)
    
    def fetch_one(self, query: str, params: tuple = ()) -> Optional[sqlite3.Row]:
        """Execute query and fetch one row."""
        with self.connection() as conn:
            return conn.execute(query, params).fetchone()
    
    def fetch_all(self, query: str, params: tuple = ()) -> list[sqlite3.Row]:
        """Execute query and fetch all rows."""
        with self.connection() as conn:
            return conn.execute(query, params).fetchall()
    
    def close_all(self) -> None:
        """Gracefully close all connections in the pool."""
        with self._lock:
            self._closed = True
            for conn in self._pool:
                try:
                    conn.close()
                except Exception as e:
                    logger.warning(f"Error closing connection: {e}")
            self._pool.clear()
            logger.info("All database connections closed")
    
    def __enter__(self) -> "ConnectionPool":
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close_all()


# Global pool instance
pool = ConnectionPool()


# Convenience functions
def get_connection() -> sqlite3.Connection:
    """Get a connection from the global pool."""
    return pool.get_connection()


def return_connection(conn: sqlite3.Connection) -> None:
    """Return a connection to the global pool."""
    pool.return_connection(conn)


def test_connectivity() -> bool:
    """Test global pool connectivity."""
    return pool.test_connectivity()


def close_pool() -> None:
    """Close the global connection pool."""
    pool.close_all()