"""
Video writing module for safely encoding frames to an MP4 file.
"""
import structlog
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from ai_web_camera.exceptions import MediaError

logger = structlog.get_logger(__name__)


class VideoWriter:
    """
    Context manager for writing videos using OpenCV.
    Ensures that file handles are safely closed.
    """

    def __init__(self, output_path: str | Path, fps: float, width: int, height: int) -> None:
        self.output_path = Path(output_path).resolve()
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        self.fps = fps
        self.width = width
        self.height = height
        self._writer: cv2.VideoWriter | None = None

    def __enter__(self) -> "VideoWriter":
        # Using mp4v as it's standard and supported natively in OpenCV
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        self._writer = cv2.VideoWriter(
            str(self.output_path),
            fourcc,
            float(self.fps),
            (self.width, self.height)
        )
        
        if not self._writer.isOpened():
            raise MediaError(
                f"OpenCV failed to open the video writer for {self.output_path}",
                context={"path": str(self.output_path)}
            )
            
        logger.info("video_writer_opened", path=str(self.output_path))
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        if self._writer is not None:
            self._writer.release()
            logger.debug("video_writer_closed", path=str(self.output_path))

    def write_frame(self, frame: np.ndarray) -> None:
        """Writes a single frame to the video file."""
        if self._writer is None or not self._writer.isOpened():
            raise MediaError("Cannot write frame: VideoWriter is not opened.")
        self._writer.write(frame)
