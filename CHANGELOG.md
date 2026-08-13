# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- **Phase 8:** Implemented **Gaussian Weighting Mask** (Spatial Smoothing) in `color_analyzer.py`. This focuses color counting strictly on the physical center of the detected person (the torso) while mathematically ignoring background edges (e.g. chairs, walls), vastly improving detection accuracy in complex environments.
- **Phase 8:** Implemented **Temporal Smoothing** in `pipeline.py` to aggregate color history per tracked individual and save only the most confident dominant color, preventing glare-induced false positives.
- **Phase 8:** Refined HSV boundaries in `color_analyzer.py` (specifically for Black and Gray) and centralized torso cropping to improve color accuracy.
- CLI tool `cli_live_record.py` (`src/ai_web_camera/handlers/cli_live_record.py`) to connect to live IP Camera streams and automatically save recordings in manageable timed chunks (e.g., 2 minutes) using `VideoWriter` context manager handling.
- `VideoClipper` module (`src/ai_web_camera/core/clipper.py`) to fast-extract video segments using FFmpeg without re-encoding.
- CLI tool `cli_search.py` (`src/ai_web_camera/handlers/cli_search.py`) to query the database by color and automatically extract corresponding video clips.
- `mock_db_event.py` helper script to generate fake detection events for testing.
- `DatabaseManager` context manager (`src/ai_web_camera/core/db_manager.py`) to handle SQLite connections, schema initialization, and querying.
- `events` table creation with indexes on `color` and `video_path` for fast retrieval.
- CLI tool `cli_index.py` (`src/ai_web_camera/handlers/cli_index.py`) that integrates detection, tracking, color analysis, and database insertion, filtering out duplicate track IDs.
- `ColorAnalyzer` module (`src/ai_web_camera/core/color_analyzer.py`) to estimate the dominant clothing color of the upper body using OpenCV HSV color space masking.
- Integrated `DetectionEvent` model in `types.py` to structure and bundle Track ID, Bounding Box, Color, and Confidence.
- CLI tool `cli_color.py` (`src/ai_web_camera/handlers/cli_color.py`) to test the full pipeline (Detection -> Tracking -> Color Analysis) and save annotated output.
- `lap` dependency in `requirements.txt` to support advanced YOLO tracking algorithms.
- Tracking capability using YOLO's built-in ByteTrack mechanism in `PersonDetector.track()` (`src/ai_web_camera/core/detector.py`).
- Extracted `track_id` added to `BoundingBox` model (`src/ai_web_camera/types.py`) to uniquely identify people across frames.
- CLI tool `cli_track.py` (`src/ai_web_camera/handlers/cli_track.py`) to test object tracking and generate previews with track IDs.
- `PersonDetector` wrapper in `src/ai_web_camera/core/detector.py` utilizing Ultralytics YOLO (`yolo11n.pt`) to detect people (`class=0`). Includes dynamic fallback to CPU if the GPU compute capability is outdated for modern PyTorch.
- `VideoWriter` context manager in `src/ai_web_camera/core/video_writer.py` to safely encode and save output frames (MP4).
- CLI tool `cli_detect.py` (`src/ai_web_camera/handlers/cli_detect.py`) to run the detection pipeline and save an annotated preview video.
- `BoundingBox` and `DetectionEvent` schemas in `types.py` for structured detection data.
- `VideoReader` context manager for safe and memory-efficient MP4 frame extraction using OpenCV generator patterns (`src/ai_web_camera/core/video_reader.py`).
- CLI tool `cli_ingest.py` to test the video reader metadata and extraction functionality (`src/ai_web_camera/handlers/cli_ingest.py`).
- Dummy test video generation script `create_test_video.py`.
- Initial project architecture and folder structure (`src/`, `tests/`, `data/`, `models/`).
- Core python virtual environment configuration.
- Base configurations: `.gitignore`, `.project-mode`, `requirements.txt`.
- AI strict guidelines applied (`CHANGELOG.md`, `config.py`, `exceptions.py`).
