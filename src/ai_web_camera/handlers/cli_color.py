"""
CLI Handler for the Color Detection Phase.
"""
import argparse
import structlog
import sys
from pathlib import Path

import cv2
import numpy as np
from rich.console import Console
from rich.progress import track

from ai_web_camera.core.detector import PersonDetector
from ai_web_camera.core.color_analyzer import ColorAnalyzer
from ai_web_camera.core.video_reader import VideoReader
from ai_web_camera.core.video_writer import VideoWriter
from ai_web_camera.exceptions import AppError
from ai_web_camera.models import BoundingBox, DetectionEvent

logging.basicConfig(level=logging.WARNING)
logger = structlog.get_logger(__name__)
console = Console()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Test Color Detection (YOLO + HSV)")
    parser.add_argument("--input", type=str, required=True, help="Path to input video")
    parser.add_argument("--preview", type=str, required=True, help="Path to save preview video")
    parser.add_argument("--sample-every", type=int, default=1, help="Extract every N-th frame")
    return parser.parse_args()


def draw_events(frame: np.ndarray, events: list[DetectionEvent]) -> np.ndarray:
    """Draws bounding boxes, Track IDs, and Colors on the frame."""
    annotated = frame.copy()
    for event in events:
        box = event.bbox
        start_point = (int(box.x1), int(box.y1))
        end_point = (int(box.x2), int(box.y2))
        
        # Color coding: Green if tracked, Red if just detected (no ID)
        rect_color = (0, 255, 0) if event.track_id is not None else (0, 0, 255)
        cv2.rectangle(annotated, start_point, end_point, rect_color, 2)
        
        # Draw label with Track ID and Color
        if event.track_id is not None:
            label = f"ID:{event.track_id} | {event.color} ({event.color_confidence:.0%})"
        else:
            label = f"{event.color} ({event.color_confidence:.0%})"
            
        cv2.putText(
            annotated, label, (start_point[0], start_point[1] - 10),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, rect_color, 2
        )
        
        # Optionally, draw a small rectangle to visualize the torso region we cropped
        box_h = box.y2 - box.y1
        box_w = box.x2 - box.x1
        torso_y1 = int(box.y1 + box_h * 0.15)
        torso_y2 = int(box.y1 + box_h * 0.50)
        torso_x1 = int(box.x1 + box_w * 0.15)
        torso_x2 = int(box.x2 - box_w * 0.15)
        
        # Draw thin blue box around torso region to debug
        cv2.rectangle(annotated, (torso_x1, torso_y1), (torso_x2, torso_y2), (255, 0, 0), 1)

    return annotated


def main() -> None:
    args = parse_args()
    input_path = Path(args.input)
    preview_path = Path(args.preview)
    
    console.print("[bold blue]Starting Color Detection Module[/bold blue]")
    
    try:
        console.print("[yellow]Loading YOLO model (with ByteTrack) and Color Analyzer...[/yellow]")
        detector = PersonDetector()
        color_analyzer = ColorAnalyzer()
        
        with VideoReader(input_path) as reader:
            metadata = reader.metadata
            fps = metadata.fps / args.sample_every if args.sample_every > 1 else metadata.fps
            if fps <= 0:
                fps = 1.0
                
            total_iterations = max(1, metadata.frame_count // args.sample_every)
            
            with VideoWriter(preview_path, fps, metadata.width, metadata.height) as writer:
                frames_processed = 0
                
                for frame_idx, frame in track(
                    reader.iter_frames(sample_every=args.sample_every), 
                    total=total_iterations, 
                    description="Analyzing..."
                ):
                    # 1. Run tracking
                    bboxes = detector.track(frame)
                    
                    # 2. Run color analysis for each detected box
                    events = []
                    # Approximate timestamp for this frame
                    current_time_sec = frame_idx / metadata.fps if metadata.fps > 0 else 0.0
                    
                    for box in bboxes:
                        color_name, color_conf = color_analyzer.estimate_color(frame, box)
                        
                        event = DetectionEvent(
                            track_id=box.track_id if box.track_id is not None else -1,
                            bbox=box,
                            color=color_name,
                            color_confidence=color_conf,
                            timestamp_sec=current_time_sec
                        )
                        events.append(event)
                        
                    # 3. Draw results
                    annotated_frame = draw_events(frame, events)
                    
                    # 4. Write to output file
                    writer.write_frame(annotated_frame)
                    frames_processed += 1
                    
        console.print(f"[bold green]Success![/bold green] Processed {frames_processed} frames.")
        console.print(f"Preview video saved to: {preview_path}")

    except AppError as e:
        console.print(f"[bold red]Application Error:[/bold red] {str(e)}")
        sys.exit(1)
    except Exception as e:
        console.print(f"[bold red]Unexpected Error:[/bold red] {str(e)}")
        logger.exception("unexpected_error")
        sys.exit(1)


if __name__ == "__main__":
    main()
