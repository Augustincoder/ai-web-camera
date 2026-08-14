"""
Database manager for SQLite to store and index detection events.
"""
import structlog
import sqlite3
from pathlib import Path
from typing import Any

from ai_web_camera.exceptions import AppError
from ai_web_camera.models import DetectionEvent

logger = structlog.get_logger(__name__)


class DatabaseManager:
    """
    Context manager for safely handling SQLite database connections.
    """

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path).resolve()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn: sqlite3.Connection | None = None

    def __enter__(self) -> "DatabaseManager":
        try:
            self._conn = sqlite3.connect(
                str(self.db_path),
                detect_types=sqlite3.PARSE_DECLTYPES | sqlite3.PARSE_COLNAMES,
                check_same_thread=False
            )
            # Enable foreign keys and set row factory
            self._conn.execute("PRAGMA foreign_keys = ON")
            self._conn.row_factory = sqlite3.Row
            
            self._init_schema()
            logger.info("database_connected", path=str(self.db_path))
            return self
        except sqlite3.Error as e:
            raise AppError(f"Failed to connect to database at {self.db_path}: {e}") from e

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        if self._conn is not None:
            # Commit if no exceptions occurred
            if exc_type is None:
                self._conn.commit()
            else:
                self._conn.rollback()
                
            self._conn.close()
            logger.debug("database_closed")

    def _init_schema(self) -> None:
        """Initializes the database schema if it doesn't exist."""
        if self._conn is None:
            raise AppError("Database connection is not open.")
            
        cursor = self._conn.cursor()
        
        # Create events table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                video_path TEXT NOT NULL,
                track_id INTEGER NOT NULL,
                object_type TEXT NOT NULL,
                color TEXT NOT NULL,
                color_confidence REAL NOT NULL,
                timestamp_sec REAL NOT NULL,
                bbox_x1 REAL,
                bbox_y1 REAL,
                bbox_x2 REAL,
                bbox_y2 REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create indexes for fast searching
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_events_color ON events(color)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_events_object_type ON events(object_type)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_events_color_obj ON events(color, object_type)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_events_video ON events(video_path)")
        
        self._conn.commit()

    def insert_event(self, video_path: str, event: DetectionEvent) -> int:
        """
        Inserts a single detection event into the database.
        Returns the inserted row ID.
        """
        if self._conn is None:
            raise AppError("Database connection is not open.")
            
        cursor = self._conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO events (
                    video_path, track_id, object_type, color, color_confidence, timestamp_sec,
                    bbox_x1, bbox_y1, bbox_x2, bbox_y2
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                video_path,
                event.track_id,
                event.object_type,
                event.color,
                event.color_confidence,
                event.timestamp_sec,
                event.bbox.x1,
                event.bbox.y1,
                event.bbox.x2,
                event.bbox.y2
            ))
            return cursor.lastrowid or 0
        except sqlite3.Error as e:
            logger.error("failed_to_insert_event", error=str(e))
            raise AppError(f"Database insert failed: {e}") from e

    def get_events_by_color(self, color: str, object_type: str | None = None) -> list[dict[str, Any]]:
        """
        Searches the database for events matching the specified color, and optionally object type.
        """
        if self._conn is None:
            raise AppError("Database connection is not open.")
            
        cursor = self._conn.cursor()
        
        if object_type:
            cursor.execute("""
                SELECT * FROM events 
                WHERE color = ? AND object_type = ?
                ORDER BY timestamp_sec ASC
            """, (color, object_type))
        else:
            cursor.execute("""
                SELECT * FROM events 
                WHERE color = ? 
                ORDER BY timestamp_sec ASC
            """, (color,))
        
        return [dict(row) for row in cursor.fetchall()]
