"""
CLI Handler for the Person Detection Phase.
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

# Simple logging configuration for CLI
logging.basicConfig(level=logging.WARNING)
logger = structlog.get_logger(__name__)
console = Console()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Test Person Detection (YOLO)")
    parser.add_argument("--input", type=str, required=True, help="Path to input video")
    parser.add_argument("--preview", type=str, required=True, help="Path to save preview video")
    parser.add_argument("--sample-every", type=int, default=4, help="Extract every N-th frame")
    return parser.parse_args()


def draw_boxes(frame: np.ndarray, bboxes: list[BoundingBox]) -> np.ndarray:
    """Draws red bounding boxes and confidence scores on the frame."""
    annotated = frame.copy()
    for box in bboxes:
        start_point = (int(box.x1), int(box.y1))
        end_point = (int(box.x2), int(box.y2))
        
        # Draw red rectangle
        cv2.rectangle(annotated, start_point, end_point, (0, 0, 255), 2)
        
        # Draw label
        label = f"Person {box.confidence:.2f}"
        cv2.putText(
            annotated, label, (start_point[0], start_point[1] - 10),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2
        )
    return annotated


def main() -> None:
    args = parse_args()
    input_path = Path(args.input)
    preview_path = Path(args.preview)
    
    console.print("[bold blue]Starting Detection Module[/bold blue]")
    console.print(f"Input: {input_path}")
    console.print(f"Output: {preview_path}")
    
    try:
        console.print("[yellow]Loading YOLO model (this may download the model on first run)...[/yellow]")
        detector = PersonDetector()
        
        with VideoReader(input_path) as reader:
            metadata = reader.metadata
            
            # Adjust FPS for the output preview based on sample rate
            fps = metadata.fps / args.sample_every if args.sample_every > 1 else metadata.fps
            if fps <= 0:
                fps = 1.0
                
            total_iterations = max(1, metadata.frame_count // args.sample_every)
            
            with VideoWriter(preview_path, fps, metadata.width, metadata.height) as writer:
                frames_processed = 0
                
                # Use track for a visual progress bar
                for frame_idx, frame in track(
                    reader.iter_frames(sample_every=args.sample_every), 
                    total=total_iterations, 
                    description="Detecting..."
                ):
                    # 1. Run inference
                    bboxes = detector.detect(frame)
                    
                    # 2. Draw results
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
