from pathlib import Path
from ai_web_camera.pipeline import SmartCameraPipeline

pipeline = SmartCameraPipeline(0)
pipeline.recorded_files = [Path("data/input/chained_live_20260813_121453.mp4")]
pipeline.index_events()
