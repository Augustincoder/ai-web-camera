"""
CLI Handler for recording live IP Camera streams into manageable chunks.
"""
import argparse
import structlog
import sys
import time
from datetime import datetime
from pathlib import Path

import cv2
from rich.console import Console

from ai_web_camera.core.video_writer import VideoWriter
from ai_web_camera.exceptions import AppError

logging.basicConfig(level=logging.WARNING)
logger = structlog.get_logger(__name__)
console = Console()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Live IP Camera Recording & Chunking")
    parser.add_argument("--url", type=str, required=True, 
                        help="IP Camera stream URL (e.g., http://192.168.1.100:8080/video or 0 for local webcam)")
    parser.add_argument("--out-dir", type=str, default="data/input", 
                        help="Directory to save the recorded chunks")
    parser.add_argument("--chunk-minutes", type=int, default=2, 
                        help="Number of minutes per video chunk (default: 2)")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    
    url = args.url
    # If the user passes "0", treat it as an integer for the local webcam
    if url.isdigit():
        url = int(url)
        
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    chunk_seconds = args.chunk_minutes * 60
    
    console.print(f"[bold blue]Connecting to Live Stream:[/bold blue] {url}")
    console.print(f"[bold cyan]Chunk Size:[/bold cyan] {args.chunk_minutes} minutes")
    
    cap = cv2.VideoCapture(url)
    if not cap.isOpened():
        console.print(f"[bold red]Failed to connect to the stream: {url}[/bold red]")
        sys.exit(1)
        
    # Attempt to get stream properties
    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0 or fps > 120:
        fps = 25.0  # Fallback for live streams that don't report valid FPS
        
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    if width <= 0 or height <= 0:
        # Read one frame to determine the shape
        ret, frame = cap.read()
        if not ret:
            console.print("[bold red]Failed to read the first frame from the stream.[/bold red]")
            sys.exit(1)
        height, width = frame.shape[:2]
        
    console.print(f"Stream Properties: {width}x{height} at ~{fps} FPS")
    console.print("[green]Recording started... Press Ctrl+C to stop.[/green]")

    writer = None
    chunk_start_time = 0.0
    frames_written = 0
    chunks_saved = 0
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                logger.warning("Stream dropped or frame unreadable. Retrying...")
                time.sleep(0.1)
                continue
                
            current_time = time.time()
            
            # Check if we need to create a new chunk
            if writer is None or (current_time - chunk_start_time) >= chunk_seconds:
                if writer is not None:
                    # Safely close the old chunk
                    writer.__exit__(None, None, None)
                    console.print(f"[dim]Saved chunk with {frames_written} frames.[/dim]")
                    chunks_saved += 1
                
                # Start a new chunk
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                chunk_filename = out_dir / f"live_chunk_{timestamp}.mp4"
                
                writer = VideoWriter(str(chunk_filename), fps, width, height)
                writer.__enter__()
                
                chunk_start_time = current_time
                frames_written = 0
                console.print(f"[yellow]Started writing to new chunk:[/yellow] {chunk_filename.name}")
                
            writer.write_frame(frame)
            frames_written += 1
            
            # Just to show it's alive in the console
            if frames_written % (int(fps) * 10) == 0:  # ~ Every 10 seconds
                console.print(f"  ... recording (chunk duration: {current_time - chunk_start_time:.0f}s)")
                
    except KeyboardInterrupt:
        console.print("\n[bold yellow]Recording stopped by user (Ctrl+C).[/bold yellow]")
    except AppError as e:
        console.print(f"\n[bold red]Application Error:[/bold red] {str(e)}")
    except Exception as e:
        console.print(f"\n[bold red]Unexpected Error:[/bold red] {str(e)}")
        logger.exception("unexpected_error")
    finally:
        # Cleanup
        if writer is not None:
            writer.__exit__(None, None, None)
            console.print(f"[dim]Saved final chunk with {frames_written} frames.[/dim]")
            chunks_saved += 1
        cap.release()
        console.print(f"[bold green]Session ended. Total chunks saved: {chunks_saved}[/bold green]")


if __name__ == "__main__":
    main()
