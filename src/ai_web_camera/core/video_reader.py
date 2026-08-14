"""
Video reading module for safe and efficient frame extraction.
"""
import structlog
from dataclasses import dataclass
from pathlib import Path
from typing import Generator, Any

import cv2
import numpy as np

from ai_web_camera.exceptions import MediaError, ResourceNotFoundError

logger = structlog.get_logger(__name__)


@dataclass(frozen=True)
class VideoMetadata:
    """Metadata extracted from a video file."""
    path: Path
    fps: float
    frame_count: int
    duration_seconds: float
    width: int
    height: int


class VideoReader:
    """
    Context manager for reading videos using OpenCV.
    Ensures that file handles are safely closed even if an error occurs.
    Memory efficient: yields frames iteratively instead of loading all into RAM.
    """

    def __init__(self, file_path: str | Path) -> None:
        self.file_path = Path(file_path).resolve()
        self._cap: cv2.VideoCapture | None = None
        self._metadata: VideoMetadata | None = None

    def __enter__(self) -> "VideoReader":
        if not self.file_path.exists() or not self.file_path.is_file():
            raise ResourceNotFoundError(
                f"Video file not found at {self.file_path}",
                context={"path": str(self.file_path)}
            )

        self._cap = cv2.VideoCapture(str(self.file_path))
        
        if not self._cap.isOpened():
            raise MediaError(
                f"OpenCV failed to open the video file at {self.file_path}",
                context={"path": str(self.file_path)}
            )

        # Extract metadata
        try:
            fps = float(self._cap.get(cv2.CAP_PROP_FPS))
            frame_count = int(self._cap.get(cv2.CAP_PROP_FRAME_COUNT))
            width = int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            
            if fps <= 0:
                fps = 30.0  # Fallback for streams without explicit FPS
                
            duration = float(frame_count / fps) if frame_count > 0 else 0.0

            self._metadata = VideoMetadata(
                path=self.file_path,
                fps=fps,
                frame_count=frame_count,
                duration_seconds=duration,
                width=width,
                height=height
            )
            logger.info("video_opened", path=str(self.file_path), metadata=self._metadata)
        except Exception as e:
            self._cap.release()
            raise MediaError(
                f"Failed to extract metadata from {self.file_path}: {str(e)}",
                context={"path": str(self.file_path)}
            ) from e

        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        if self._cap is not None:
            self._cap.release()
            logger.debug("video_closed", path=str(self.file_path))
            
    @property
    def metadata(self) -> VideoMetadata:
        """Returns the extracted video metadata. Must be called inside context."""
        if self._metadata is None:
            raise MediaError("Cannot access metadata outside of context manager or before opening.")
        return self._metadata

    def iter_frames(self, sample_every: int = 1) -> Generator[tuple[int, np.ndarray], None, None]:
        """
        Iterates over frames, yielding (frame_index, frame_image).
        Skips frames to save CPU if sample_every > 1.
        
        Args:
            sample_every: Interval of frames to yield. 1 means every frame.
            
        Yields:
            tuple of (frame_index, frame_image as numpy array)
        """
        if self._cap is None or not self._cap.isOpened():
            raise MediaError("Cannot read frames: Video is not opened.")

        if sample_every < 1:
            raise ValueError(f"sample_every must be >= 1, got {sample_every}")

        frame_idx = 0
        while True:
            # We use grab() for skipping frames efficiently (it doesn't decode the image)
            success = self._cap.grab()
            if not success:
                break
                
            if frame_idx % sample_every == 0:
                ret, frame = self._cap.retrieve()
                if not ret:
                    logger.warning("frame_retrieve_failed", frame_index=frame_idx)
                    break
                yield frame_idx, frame
                
            frame_idx += 1
