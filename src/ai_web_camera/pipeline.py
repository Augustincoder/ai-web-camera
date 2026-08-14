"""
Unified Auto-Pipeline interface to run Recording, Indexing, and Searching in a single chain.
"""
import structlog
import time
from datetime import datetime
from pathlib import Path

import cv2
from rich.console import Console
from rich.progress import track
from rich.table import Table

from ai_web_camera.core.video_writer import VideoWriter
from ai_web_camera.core.video_reader import VideoReader
from ai_web_camera.core.detector import PersonDetector
from ai_web_camera.core.color_analyzer import ColorAnalyzer
from ai_web_camera.core.db_manager import DatabaseManager
from ai_web_camera.core.clipper import VideoClipper
from ai_web_camera.exceptions import AppError
from ai_web_camera.core.logger import setup_logging

# Configure rich console and standard logging
console = Console()
root_logger = setup_logging()
logger = structlog.get_logger(__name__)

class SmartCameraPipeline:
    """
    Method-chained interface for the AI Web Camera pipeline.
    Usage:
        pipeline = SmartCameraPipeline("http://192.168.1.100:8080/video")
        pipeline.record_live(minutes=2).index_events().search_and_clip("Red")
    """

    def __init__(self, url: str | int = 0):
        self.url = int(url) if str(url).isdigit() else url
        self.recorded_files: list[Path] = []
        self.db_path = Path("data/db/events.db")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.input_dir = Path("data/input")
        self.input_dir.mkdir(parents=True, exist_ok=True)
        self.clips_dir = Path("data/clips")
        self.clips_dir.mkdir(parents=True, exist_ok=True)

    def record_live(self, minutes: float = 2.0) -> "SmartCameraPipeline":
        """Records a single chunk of video for the specified minutes."""
        console.print(f"\n[bold magenta]=== 1. RECORDING PHASE ===[/bold magenta]")
        
        # Optimization: If the input is already a local video file, bypass decoding/encoding
        if isinstance(self.url, str) and Path(self.url).is_file():
            import shutil
            console.print(f"[yellow]Input is a local file. Fast-copying instead of re-encoding...[/yellow]")
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            ext = Path(self.url).suffix or ".mp4"
            chunk_filename = self.input_dir / f"chained_file_{timestamp}{ext}"
            shutil.copy2(self.url, chunk_filename)
            self.recorded_files.append(chunk_filename)
            console.print(f"[bold green]File copied successfully![/bold green] Saved: {chunk_filename.name}")
            return self

        console.print(f"Connecting to {self.url} and recording for {minutes} minute(s)...")
        
        cap = cv2.VideoCapture(self.url)
        if not cap.isOpened():
            raise AppError(f"Failed to connect to the stream: {self.url}")
            
        fps = cap.get(cv2.CAP_PROP_FPS)
        if fps <= 0 or fps > 120:
            fps = 25.0
            
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        if width <= 0 or height <= 0:
            ret, frame = cap.read()
            if not ret:
                raise AppError("Failed to read the first frame.")
            height, width = frame.shape[:2]
            
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        chunk_filename = self.input_dir / f"chained_live_{timestamp}.mp4"
        self.recorded_files.append(chunk_filename)
        
        duration_sec = minutes * 60
        start_time = time.time()
        
        with VideoWriter(str(chunk_filename), fps, width, height) as writer:
            console.print(f"[yellow]Writing to:[/yellow] {chunk_filename.name}")
            while True:
                ret, frame = cap.read()
                if not ret:
                    if isinstance(self.url, str) and (self.url.startswith("http") or self.url.startswith("rtsp")):
                        time.sleep(0.1)
                        continue
                    else:
                        # Webcam disconnected
                        break
                
                writer.write_frame(frame)
                
                if (time.time() - start_time) >= duration_sec:
                    break
                    
        cap.release()
        console.print(f"[bold green]Recording completed![/bold green] Saved: {chunk_filename.name}")
        return self

    def index_events(self) -> "SmartCameraPipeline":
        """Indexes the newly recorded videos into the database using Temporal Smoothing."""
        from collections import defaultdict
        
        console.print(f"\n[bold magenta]=== 2. INDEXING PHASE ===[/bold magenta]")
        if not self.recorded_files:
            console.print("[yellow]No files were recorded in this session. Skipping index.[/yellow]")
            return self
            
        detector = PersonDetector()
        color_analyzer = ColorAnalyzer()
        
        with DatabaseManager(self.db_path) as db:
            for video_path in self.recorded_files:
                start_time = time.time()
                console.print(f"Indexing video: [cyan]{video_path.name}[/cyan]")
                
                # Dictionary to store all detection events. Key: (track_id, object_type, pseudo_id)
                track_history: dict[tuple, list] = defaultdict(list)
                
                with VideoReader(video_path) as reader:
                    metadata = reader.metadata
                    
                    last_untracked_time: dict[str, float] = defaultdict(float)
                    untracked_pseudo_ids: dict[str, int] = defaultdict(int)
                    
                    for frame_idx, frame in track(
                        reader.iter_frames(sample_every=10), 
                        total=metadata.frame_count // 10,
                        description="Analyzing"
                    ):
                        bboxes = detector.track(frame)
                        current_time_sec = frame_idx / metadata.fps if metadata.fps > 0 else 0.0
                        
                        for box in bboxes:
                            color_name, color_conf = color_analyzer.estimate_color(frame, box)
                            if color_name != "Unknown":
                                from ai_web_camera.models import DetectionEvent
                                
                                # Pseudo-tracking for untracked objects
                                pseudo_id = 0
                                current_track_id = box.track_id
                                if current_track_id is None or current_track_id == 0:
                                    current_track_id = 0
                                    # If the last untracked object of this type was seen >5s ago, treat it as a new event
                                    if current_time_sec - last_untracked_time[box.object_type] > 5.0:
                                        untracked_pseudo_ids[box.object_type] += 1
                                    pseudo_id = untracked_pseudo_ids[box.object_type]
                                    last_untracked_time[box.object_type] = current_time_sec
                                    
                                event = DetectionEvent(
                                    track_id=current_track_id,
                                    bbox=box,
                                    color=color_name,
                                    color_confidence=color_conf,
                                    timestamp_sec=current_time_sec,
                                    object_type=box.object_type
                                )
                                track_history[(current_track_id, box.object_type, pseudo_id)].append(event)
                                
                # Post-Processing: Find the most dominant color for each track (Temporal Smoothing)
                saved_count = 0
                obj_summary = defaultdict(int)
                
                for track_key, events in track_history.items():
                    if not events:
                        continue
                        
                    # Frequency count of colors
                    color_counts = defaultdict(float)
                    for ev in events:
                        color_counts[ev.color] += ev.color_confidence
                        
                    best_color = max(color_counts.items(), key=lambda item: item[1])[0]
                    
                    # Find the earliest event that matches this best color to represent the track
                    best_event = None
                    for ev in events:
                        if ev.color == best_color:
                            best_event = ev
                            break
                            
                    if best_event:
                        db.insert_event(video_path.name, best_event)
                        saved_count += 1
                        obj_summary[(best_event.object_type, best_event.color)] += 1
                                
                processing_time = time.time() - start_time
                avg_fps = metadata.frame_count / processing_time if processing_time > 0 else 0
                
                logger.info(
                    "video_indexed", 
                    video=video_path.name, 
                    objects_found=saved_count, 
                    processing_time_sec=round(processing_time, 2),
                    avg_fps=round(avg_fps, 2)
                )
                
                # Print Rich Summary Table
                from rich.table import Table
                
                console.print(f"\n[bold]Indexing Summary for {video_path.name}:[/bold]")
                console.print(f"Time Taken: [cyan]{processing_time:.2f}s[/cyan] | Processed Speed: [cyan]{avg_fps:.1f} FPS[/cyan]")
                
                if obj_summary:
                    table = Table(show_header=True, header_style="bold magenta")
                    table.add_column("Object Type", style="dim")
                    table.add_column("Color")
                    table.add_column("Count", justify="right")
                    
                    for (obj_type, color), count in sorted(obj_summary.items(), key=lambda x: x[1], reverse=True):
                        table.add_row(obj_type, color, str(count))
                        logger.debug("object_summary", video=video_path.name, object_type=obj_type, color=color, count=count)
                        
                    console.print(table)
                else:
                    console.print("[yellow]No objects found in this video.[/yellow]")
                    
        return self

    def search_and_clip(self, color: str, object_type: str | None = None, padding: float = 2.0, duration: float = 5.0) -> "SmartCameraPipeline":
        """Searches the database for the given color and extracts clips."""
        console.print(f"\n[bold magenta]=== 3. SEARCH & EXTRACT PHASE ===[/bold magenta]")
        search_color = color.capitalize()
        if object_type:
            console.print(f"Searching for Color: [bold yellow]{search_color}[/bold yellow] | Object: [bold yellow]{object_type}[/bold yellow]")
        else:
            console.print(f"Searching for Color: [bold yellow]{search_color}[/bold yellow]")
        
        with DatabaseManager(self.db_path) as db:
            events = db.get_events_by_color(search_color, object_type)
            
        if not events:
            console.print(f"[yellow]No events found for color '{search_color}'![/yellow]")
            return self
            
        import concurrent.futures
        
        clipper = VideoClipper()
        
        def process_event(e: dict) -> bool:
            video_filename = e["video_path"]
            timestamp = e["timestamp_sec"]
            track_id = e["track_id"]
            event_id = e["id"]
            event_color = e["color"]
            
            full_input_path = self.input_dir / video_filename
            if not full_input_path.exists():
                return False
                
            start_sec = max(0.0, timestamp - padding)
            out_filename = f"clip_{video_filename}_track{track_id}_{event_color}_ev{event_id}.mp4"
            out_path = self.clips_dir / out_filename
            
            try:
                clipper.extract_clip(full_input_path, out_path, start_sec, duration)
                return True
            except Exception as exc:
                logger.error(f"Failed to extract clip for event {event_id}: {exc}")
                return False

        console.print(f"Extracting {len(events)} clips concurrently...")
        extracted_count = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
            # We don't use 'track' from rich here because executor.map is lazy,
            # but we can wrap it in list() to consume and count
            results = list(executor.map(process_event, events))
            extracted_count = sum(results)
            
        console.print(f"[bold green]Successfully extracted {extracted_count} clips![/bold green]")
        return self

if __name__ == "__main__":
    import sys
    # Default to 0 (webcam) if no argument is provided
    url = sys.argv[1] if len(sys.argv) > 1 else 0
    
    try:
        # Example of the chained interface!
        (
            SmartCameraPipeline(url)
            .record_live(minutes=60.0)      # 1) Record up to 60 minutes
            .index_events()                 # 2) Index the recording
            .search_and_clip(color="Black") # 3) Extract all 'Black' occurrences
        )
    except KeyboardInterrupt:
        console.print("\n[bold yellow]Pipeline interrupted by user.[/bold yellow]")
    except Exception as e:
        console.print(f"\n[bold red]Pipeline Error:[/bold red] {e}")


