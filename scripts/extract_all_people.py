"""
Helper script to extract 7-second video clips for EVERY person detected in the database.
"""
import logging
import sys
from pathlib import Path

from rich.console import Console
from rich.table import Table

from ai_web_camera.core.db_manager import DatabaseManager
from ai_web_camera.core.clipper import VideoClipper

logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger(__name__)
console = Console()

def main():
    db_path = Path("data/db/events.db")
    videos_dir = Path("data/input")
    output_dir = Path("data/clips/all_people")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    padding_before = 2.0  # seconds to include before the event
    duration = 7.0        # total duration of the clip
    
    console.print("[bold blue]Starting Universal Clip Extraction (7 seconds per person)[/bold blue]")
    
    if not db_path.exists():
        console.print(f"[red]Database not found at {db_path}. Please run the pipeline first.[/red]")
        sys.exit(1)
        
    # Fetch all events
    import sqlite3
    try:
        with sqlite3.connect(db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            # Select all events
            cursor.execute("SELECT * FROM events ORDER BY timestamp_sec ASC")
            events = [dict(row) for row in cursor.fetchall()]
    except Exception as e:
        console.print(f"[red]Failed to read database: {e}[/red]")
        sys.exit(1)
        
    if not events:
        console.print("[yellow]No people found in the database![/yellow]")
        return
        
    console.print(f"[green]Found {len(events)} total people/events in the database.[/green]")
    
    clipper = VideoClipper()
    extracted_count = 0
    
    console.print("\n[bold yellow]Extracting Clips...[/bold yellow]")
    for e in events:
        video_filename = e["video_path"]
        timestamp = e["timestamp_sec"]
        track_id = e["track_id"]
        color = e["color"]
        event_id = e["id"]
        
        full_input_path = videos_dir / video_filename
        if not full_input_path.exists():
            console.print(f"[red]Warning: Source video {video_filename} not found. Skipping event {event_id}.[/red]")
            continue
            
        # Calculate start time (ensure it doesn't go below 0)
        start_sec = max(0.0, timestamp - padding_before)
        
        out_filename = f"clip_{video_filename}_track{track_id}_{color}_7sec.mp4"
        out_path = output_dir / out_filename
        
        console.print(f"[{extracted_count+1}/{len(events)}] Extracting [cyan]{out_filename}[/cyan] (Start: {start_sec:.1f}s, Dur: {duration}s)...")
        
        try:
            clipper.extract_clip(full_input_path, out_path, start_sec, duration)
            extracted_count += 1
        except Exception as err:
            console.print(f"[red]Failed to extract clip {out_filename}: {err}[/red]")
            
    console.print(f"\n[bold green]Successfully extracted {extracted_count} video clips![/bold green]")
    console.print(f"All clips are saved in: [bold]{output_dir}[/bold]")

if __name__ == "__main__":
    main()
