"""
Custom exception hierarchy for the application.
"""
from typing import Any

class AppError(Exception):
    """Base exception. All custom exceptions inherit from this."""
    def __init__(self, message: str, *, context: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.context = context or {}

class ValidationError(AppError):
    """Raised when data validation fails (e.g. malformed natural language queries)."""
    pass

class DatabaseError(AppError):
    """Raised when a SQLite operation fails."""
    pass

class MediaError(AppError):
    """Raised when there is an issue reading or writing media files (MP4, FFmpeg issues)."""
    pass

class InferenceError(AppError):
    """Raised when YOLO or ByteTrack fail during frame processing."""
    pass

class ResourceNotFoundError(AppError):
    """Raised when a requested video file or database record is not found."""
    pass
