"""
CLI Handler for the SQLite Indexing Phase.
"""
import argparse
import structlog
import sys
from pathlib import Path

from rich.console import Console
from rich.progress import track
from rich.table import Table

from ai_web_camera.core.detector import PersonDetector
from ai_web_camera.core.color_analyzer import ColorAnalyzer
from ai_web_camera.core.video_reader import VideoReader
from ai_web_camera.core.db_manager import DatabaseManager
from ai_web_camera.exceptions import AppError

logging.basicConfig(level=logging.WARNING)
logger = structlog.get_logger(__name__)
console = Console()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Test SQLite Indexing Pipeline")
    parser.add_argument("--input", type=str, required=True, help="Path to input video")
    parser.add_argument("--db", type=str, default="data/db/events.db", help="Path to sqlite DB")
    parser.add_argument("--sample-every", type=int, default=10, help="Extract every N-th frame")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    input_path = Path(args.input)
    db_path = Path(args.db)
    
    console.print("[bold blue]Starting SQLite Indexing Module[/bold blue]")
    
    try:
        console.print("[yellow]Loading Modules...[/yellow]")
        detector = PersonDetector()
        color_analyzer = ColorAnalyzer()
        
        # We use a set to keep track of which track_ids we've already logged to DB
        # This prevents spamming the DB with the same person every frame
        logged_track_ids: set[int] = set()
        
        with DatabaseManager(db_path) as db, VideoReader(input_path) as reader:
            metadata = reader.metadata
            total_iterations = max(1, metadata.frame_count // args.sample_every)
            
            for frame_idx, frame in track(
                reader.iter_frames(sample_every=args.sample_every), 
                total=total_iterations, 
                description="Indexing..."
            ):
                bboxes = detector.track(frame)
                current_time_sec = frame_idx / metadata.fps if metadata.fps > 0 else 0.0
                
                for box in bboxes:
                    if box.track_id is None:
                        continue
                        
                    # Only insert into DB if we haven't logged this person yet
                    if box.track_id not in logged_track_ids:
                        color_name, color_conf = color_analyzer.estimate_color(frame, box)
                        
                        # We only log if the color is actually known confidently
                        if color_name != "Unknown":
                            from ai_web_camera.models import DetectionEvent
                            event = DetectionEvent(
                                track_id=box.track_id,
                                bbox=box,
                                color=color_name,
                                color_confidence=color_conf,
                                timestamp_sec=current_time_sec
                            )
                            db.insert_event(str(input_path.name), event)
                            logged_track_ids.add(box.track_id)
                            
        console.print(f"[bold green]Success![/bold green] Indexed {len(logged_track_ids)} unique people.")
        
        # Verify the data was written by reading it back
        console.print("\n[bold magenta]Database Contents Summary:[/bold magenta]")
        with DatabaseManager(db_path) as db_verify:
            # Let's fetch Red colors as a test, or all events
            # For this test, we just fetch all to show it works
            cursor = db_verify._conn.cursor()
            cursor.execute("SELECT track_id, color, timestamp_sec FROM events")
            rows = cursor.fetchall()
            
            table = Table(show_header=True, header_style="bold cyan")
            table.add_column("Track ID")
            table.add_column("Color")
            table.add_column("Time (sec)")
            
            for r in rows:
                table.add_row(str(r["track_id"]), r["color"], f"{r['timestamp_sec']:.2f}s")
                
            console.print(table)

    except AppError as e:
        console.print(f"[bold red]Application Error:[/bold red] {str(e)}")
        sys.exit(1)
    except Exception as e:
        console.print(f"[bold red]Unexpected Error:[/bold red] {str(e)}")
        logger.exception("unexpected_error")
        sys.exit(1)


if __name__ == "__main__":
    main()
