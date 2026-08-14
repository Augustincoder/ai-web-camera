"""
CLI Handler for the Video Ingest Phase.
"""
import argparse
import sys
from pathlib import Path
import structlog

from rich.console import Console
from rich.table import Table

from ai_web_camera.core.video_reader import VideoReader
from ai_web_camera.exceptions import AppError

# Simple logging configuration for CLI
logging.basicConfig(level=logging.WARNING)
logger = structlog.get_logger(__name__)
console = Console()

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Test Video Ingest Module")
    parser.add_argument("--input", type=str, required=True, help="Path to the input video file (e.g. data/input/test_01.mp4)")
    parser.add_argument("--sample-every", type=int, default=1, help="Extract every N-th frame (default: 1)")
    return parser.parse_args()

def main() -> None:
    args = parse_args()
    input_path = Path(args.input)
    
    console.print(f"[bold blue]Starting Ingest Module for:[/bold blue] {input_path}")
    console.print(f"[bold blue]Sample Rate:[/bold blue] Every {args.sample_every} frame(s)")
    
    try:
        with VideoReader(input_path) as reader:
            metadata = reader.metadata
            
            # Print metadata in a nice table
            table = Table(title="Video Metadata", show_header=True, header_style="bold magenta")
            table.add_column("Property")
            table.add_column("Value")
            
            table.add_row("Resolution", f"{metadata.width}x{metadata.height}")
            table.add_row("FPS", f"{metadata.fps:.2f}")
            table.add_row("Total Frames", str(metadata.frame_count))
            table.add_row("Duration", f"{metadata.duration_seconds:.2f} seconds")
            
            console.print(table)
            console.print("\n[bold yellow]Iterating through frames...[/bold yellow]")
            
            processed_count = 0
            # Test frame reading
            for frame_idx, frame in reader.iter_frames(sample_every=args.sample_every):
                processed_count += 1
                # Just show progress periodically to avoid spamming the console
                if processed_count % 100 == 0:
                    console.print(f"Read frame {frame_idx} (shape: {frame.shape})")
                    
            console.print(f"[bold green]Success![/bold green] Processed {processed_count} frames successfully.")

    except AppError as e:
        console.print(f"[bold red]Application Error:[/bold red] {str(e)}")
        sys.exit(1)
    except Exception as e:
        console.print(f"[bold red]Unexpected Error:[/bold red] {str(e)}")
        logger.exception("unexpected_error")
        sys.exit(1)

if __name__ == "__main__":
    main()
