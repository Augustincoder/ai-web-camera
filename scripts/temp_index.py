from pathlib import Path
from ai_web_camera.pipeline import SmartCameraPipeline

pipeline = SmartCameraPipeline(0)
pipeline.recorded_files = [
    Path("data/input/test_01.mp4"),
    Path("data/input/chained_live_20260813_114405.mp4"),
    Path("data/input/chained_live_20260813_115720.mp4"),
    Path("data/input/chained_live_20260813_120844.mp4"),
    Path("data/input/chained_live_20260813_121453.mp4")
]
pipeline.index_events()
