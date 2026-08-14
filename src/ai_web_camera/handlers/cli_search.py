"""
CLI Handler for Searching the database and extracting clips.
"""
import argparse
import structlog
import sys
from pathlib import Path

from rich.console import Console
from rich.table import Table

from ai_web_camera.core.db_manager import DatabaseManager
from ai_web_camera.core.clipper import VideoClipper
from ai_web_camera.exceptions import AppError

logging.basicConfig(level=logging.WARNING)
logger = structlog.get_logger(__name__)
console = Console()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Search DB and Extract Clips")
    parser.add_argument("--color", type=str, required=True, help="Color to search for (e.g. Red, Blue, Black)")
    parser.add_argument("--db", type=str, default="data/db/events.db", help="Path to sqlite DB")
    parser.add_argument("--videos-dir", type=str, default="data/input", help="Directory where input videos are stored")
    parser.add_argument("--output-dir", type=str, default="data/clips", help="Directory to save the extracted clips")
    parser.add_argument("--padding-before", type=float, default=2.0, help="Seconds to include before the event")
    parser.add_argument("--duration", type=float, default=5.0, help="Total duration of the clip in seconds")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    db_path = Path(args.db)
    videos_dir = Path(args.videos_dir)
    output_dir = Path(args.output_dir)
    search_color = args.color.capitalize()
    
    console.print(f"[bold blue]Searching for Color:[/bold blue] {search_color}")
    
    try:
        if not db_path.exists():
            raise AppError(f"Database not found at {db_path}. Run cli_index.py first.")
            
        with DatabaseManager(db_path) as db:
            events = db.get_events_by_color(search_color)
            
        if not events:
            console.print(f"[yellow]No events found for color '{search_color}' in the database.[/yellow]")
            return
            
        console.print(f"[green]Found {len(events)} event(s) matching '{search_color}'.[/green]")
        
        table = Table(show_header=True, header_style="bold cyan")
        table.add_column("Event ID")
        table.add_column("Video")
        table.add_column("Track ID")
        table.add_column("Timestamp")
        
        for e in events:
            table.add_row(
                str(e["id"]), 
                e["video_path"], 
                str(e["track_id"]), 
                f"{e['timestamp_sec']:.2f}s"
            )
        console.print(table)
        
        clipper = VideoClipper()
        
        console.print("\n[bold yellow]Extracting Clips...[/bold yellow]")
        for e in events:
            video_filename = e["video_path"]
            timestamp = e["timestamp_sec"]
            track_id = e["track_id"]
            event_id = e["id"]
            
            # Reconstruct the full path to the input video
            full_input_path = videos_dir / video_filename
            
            if not full_input_path.exists():
                console.print(f"[red]Warning: Video file {full_input_path} not found. Skipping extraction for Event {event_id}.[/red]")
                continue
                
            # Calculate start time (ensure it doesn't go below 0)
            start_sec = max(0.0, timestamp - args.padding_before)
            
            # Form output filename
            out_filename = f"clip_{video_filename}_track{track_id}_{search_color}_ev{event_id}.mp4"
            out_path = output_dir / out_filename
            
            console.print(f"Extracting {out_filename} (Start: {start_sec:.2f}s, Dur: {args.duration}s)...")
            clipper.extract_clip(full_input_path, out_path, start_sec, args.duration)
            
        console.print("[bold green]All clips extracted successfully![/bold green]")
        
    except AppError as e:
        console.print(f"[bold red]Application Error:[/bold red] {str(e)}")
        sys.exit(1)
    except Exception as e:
        console.print(f"[bold red]Unexpected Error:[/bold red] {str(e)}")
        logger.exception("unexpected_error")
        sys.exit(1)


if __name__ == "__main__":
    main()
