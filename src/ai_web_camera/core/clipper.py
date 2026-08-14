"""
Video Clipper module to extract segments from a video using FFmpeg.
"""
import structlog
import subprocess
from pathlib import Path

from ai_web_camera.exceptions import AppError

logger = structlog.get_logger(__name__)


class VideoClipper:
    """
    Extracts video clips using FFmpeg system calls without re-encoding.
    """

    @staticmethod
    def check_ffmpeg() -> bool:
        """Checks if ffmpeg is available on the system."""
        try:
            subprocess.run(
                ["ffmpeg", "-version"], 
                stdout=subprocess.PIPE, 
                stderr=subprocess.PIPE, 
                check=True
            )
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False

    def extract_clip(self, input_path: str | Path, output_path: str | Path, start_sec: float, duration_sec: float) -> Path:
        """
        Extracts a clip starting from start_sec for duration_sec.
        
        Args:
            input_path: Path to the source video.
            output_path: Path where the clip should be saved.
            start_sec: Start time in seconds.
            duration_sec: Duration in seconds.
            
        Returns:
            The Path to the successfully created output clip.
        """
        in_path = Path(input_path).resolve()
        out_path = Path(output_path).resolve()
        
        if not in_path.exists():
            raise AppError(f"Input video not found: {in_path}")
            
        out_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Ensure start_sec is not negative
        start_sec = max(0.0, start_sec)
        
        if not self.check_ffmpeg():
            raise AppError("FFmpeg is not installed or not found in system PATH.")

        # Construct FFmpeg command
        # -ss before -i seeks fast. -c copy copies streams without re-encoding.
        cmd = [
            "ffmpeg",
            "-y",  # Overwrite output files without asking
            "-ss", f"{start_sec:.3f}",
            "-i", str(in_path),
            "-t", f"{duration_sec:.3f}",
            "-c:v", "copy",
            "-c:a", "copy",
            str(out_path)
        ]
        
        logger.info("running_ffmpeg", command=" ".join(cmd))
        
        try:
            result = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=True
            )
            logger.debug("ffmpeg_success", output=result.stdout)
            return out_path
        except subprocess.CalledProcessError as e:
            logger.error("ffmpeg_failed", stderr=e.stderr)
            raise AppError(f"FFmpeg failed to extract clip: {e.stderr}") from e
