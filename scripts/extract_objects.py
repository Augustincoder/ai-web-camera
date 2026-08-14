#!/usr/bin/env python3
import os
import sys
import argparse
import concurrent.futures
from pathlib import Path
from rich.console import Console

# Adjust python path to import from src
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from ai_web_camera.core.db_manager import DatabaseManager
from ai_web_camera.core.clipper import VideoClipper
from ai_web_camera.core.logger import setup_logging

console = Console()

def main():
    parser = argparse.ArgumentParser(description="Extract clips for a specific object type from the database without reprocessing videos.")
    parser.add_argument("object_type", type=str, help="The object type to extract (e.g. guitar, person, car)")
    parser.add_argument("--duration", type=float, default=2.0, help="Duration of each clip in seconds (default: 2.0)")
    parser.add_argument("--out", type=str, default="data/clips/extracted", help="Output directory for the clips")
    
    args = parser.parse_args()
    
    setup_logging()
    
    db_path = Path("data/db/events.db")
    input_dir = Path("data/input")
    out_dir = Path(args.out) / args.object_type.lower()
    out_dir.mkdir(parents=True, exist_ok=True)
    
    console.print(f"\n[bold magenta]=== OBJECT EXTRACTION ===[/bold magenta]")
    console.print(f"Object Type: [bold cyan]{args.object_type}[/bold cyan]")
    console.print(f"Duration: [yellow]{args.duration}s[/yellow]")
    console.print(f"Output Dir: [green]{out_dir}[/green]\n")
    
    with DatabaseManager(db_path) as db:
        cursor = db._conn.cursor()
        cursor.execute("SELECT * FROM events WHERE LOWER(object_type) = LOWER(?) ORDER BY timestamp_sec ASC", (args.object_type,))
        events = [dict(row) for row in cursor.fetchall()]
        
    if not events:
        console.print(f"[bold red]No events found in the database for object: '{args.object_type}'[/bold red]")
        sys.exit(0)
        
    console.print(f"Found [bold green]{len(events)}[/bold green] occurrences of '{args.object_type}'. Extracting...")
    
    clipper = VideoClipper()
    
    def process_event(e: dict) -> bool:
        video_filename = e["video_path"]
        timestamp = e["timestamp_sec"]
        track_id = e["track_id"]
        event_id = e["id"]
        
        full_input_path = input_dir / video_filename
        if not full_input_path.exists():
            return False
            
        # Naming convention: {video_name}_{object_type}_track{id}_ev{ev_id}.mp4
        out_filename = f"{Path(video_filename).stem}_{args.object_type}_track{track_id}_ev{event_id}.mp4"
        out_filepath = out_dir / out_filename
        
        try:
            clipper.extract_clip(
                input_path=full_input_path,
                output_path=out_filepath,
                start_sec=max(0.0, timestamp - (args.duration / 2)),
                duration_sec=args.duration
            )
            return True
        except Exception as err:
            console.print(f"[red]Error extracting {out_filename}: {err}[/red]")
            return False

    success_count = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        results = list(executor.map(process_event, events))
        success_count = sum(bool(r) for r in results)
        
    console.print(f"\n[bold green]Successfully extracted {success_count}/{len(events)} clips to {out_dir}![/bold green]")

if __name__ == "__main__":
    main()
