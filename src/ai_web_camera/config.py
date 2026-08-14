"""
Centralized application configuration with Pydantic Settings validation.
"""
from pathlib import Path
from pydantic_settings import BaseSettings

class AppConfig(BaseSettings):
    """
    Main application configuration.
    Validates environment variables at startup.
    """
    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}

    # --- Application ---
    environment: str = "development"
    log_level: str = "INFO"

    # --- Database ---
    database_url: str = "sqlite:///data/db/events.sqlite3"

    # --- Inference ---
    yolo_model_path: str = "models/yolo11s.pt"
    detection_confidence: float = 0.60
    frame_stride: int = 4
    imgsz: int = 640
    device: str = "cuda"  # Auto-detects in app or can be overridden via env
    
    # --- Paths ---
    base_dir: Path = Path(__file__).parent.parent.parent
    data_dir: Path = base_dir / "data"
    input_dir: Path = data_dir / "input"
    clips_dir: Path = data_dir / "clips"
    previews_dir: Path = data_dir / "previews"

# Singleton — instantiated once at startup, never mutated
config = AppConfig()
