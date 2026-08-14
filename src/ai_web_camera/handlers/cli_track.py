"""
CLI Handler for the Object Tracking Phase.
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
from ai_web_camera.core.video_reader import VideoReader
from ai_web_camera.core.video_writer import VideoWriter
from ai_web_camera.exceptions import AppError
from ai_web_camera.models import BoundingBox

logging.basicConfig(level=logging.WARNING)
logger = structlog.get_logger(__name__)
console = Console()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Test Person Tracking (YOLO + ByteTrack)")
    parser.add_argument("--input", type=str, required=True, help="Path to input video")
    parser.add_argument("--preview", type=str, required=True, help="Path to save preview video")
    parser.add_argument("--sample-every", type=int, default=1, help="Extract every N-th frame")
    return parser.parse_args()


def draw_boxes(frame: np.ndarray, bboxes: list[BoundingBox]) -> np.ndarray:
    """Draws bounding boxes and Track IDs on the frame."""
    annotated = frame.copy()
    for box in bboxes:
        start_point = (int(box.x1), int(box.y1))
        end_point = (int(box.x2), int(box.y2))
        
        # Color coding: Green if tracked, Red if just detected (no ID)
        color = (0, 255, 0) if box.track_id is not None else (0, 0, 255)
        
        cv2.rectangle(annotated, start_point, end_point, color, 2)
        
        # Draw label with Track ID if available
        if box.track_id is not None:
            label = f"Person ID: {box.track_id} ({box.confidence:.2f})"
        else:
            label = f"Detecting... ({box.confidence:.2f})"
            
        cv2.putText(
            annotated, label, (start_point[0], start_point[1] - 10),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2
        )
    return annotated


def main() -> None:
    args = parse_args()
    input_path = Path(args.input)
    preview_path = Path(args.preview)
    
    console.print("[bold blue]Starting Tracking Module[/bold blue]")
    console.print(f"Input: {input_path}")
    console.print(f"Output: {preview_path}")
    
    try:
        console.print("[yellow]Loading YOLO model (with ByteTrack)...[/yellow]")
        detector = PersonDetector()
        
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
                    description="Tracking..."
                ):
                    # 1. Run tracking (not just detection)
                    bboxes = detector.track(frame)
                    
                    # 2. Draw results with IDs
                    annotated_frame = draw_boxes(frame, bboxes)
                    
                    # 3. Write to output file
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
