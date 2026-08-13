# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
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
