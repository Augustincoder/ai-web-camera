"""
Helper script to mock a database entry for testing search and clipping.
"""
from pathlib import Path
from ai_web_camera.core.db_manager import DatabaseManager
from ai_web_camera.models import DetectionEvent, BoundingBox

def main():
    db_path = Path("data/db/events.db")
    with DatabaseManager(db_path) as db:
        event = DetectionEvent(
            track_id=99,
            bbox=BoundingBox(x1=10, y1=10, x2=100, y2=100, confidence=0.99),
            color="Red",
            color_confidence=0.95,
            timestamp_sec=1.0  # 1 second into the video
        )
        # Assuming test_01.mp4 is in data/input/
        inserted_id = db.insert_event("test_01.mp4", event)
        print(f"Mock event inserted successfully with ID {inserted_id}")

if __name__ == "__main__":
    main()
