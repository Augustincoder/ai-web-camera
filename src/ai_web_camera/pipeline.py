"""
Unified Auto-Pipeline interface to run Recording, Indexing, and Searching in a single chain.
"""
import logging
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

logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger(__name__)
console = Console()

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
                    time.sleep(0.1)
                    continue
                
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
                console.print(f"Indexing video: [cyan]{video_path.name}[/cyan]")
                
                # Dictionary to store all detection events for a track_id over time
                # track_id -> list of DetectionEvent objects
                track_history: dict[int, list] = defaultdict(list)
                
                with VideoReader(video_path) as reader:
                    metadata = reader.metadata
                    
                    for frame_idx, frame in track(
                        reader.iter_frames(sample_every=10), 
                        total=metadata.frame_count // 10,
                        description="Analyzing"
                    ):
                        bboxes = detector.track(frame)
                        current_time_sec = frame_idx / metadata.fps if metadata.fps > 0 else 0.0
                        
                        for box in bboxes:
                            # If ByteTrack fails to assign an ID (due to low confidence or camouflage),
                            # group it into a generic Track 0 so we don't lose the detection completely.
                            current_track_id = box.track_id if box.track_id is not None else 0
                                
                            color_name, color_conf = color_analyzer.estimate_color(frame, box)
                            if color_name != "Unknown":
                                from ai_web_camera.models import DetectionEvent
                                event = DetectionEvent(
                                    track_id=current_track_id,
                                    bbox=box,
                                    color=color_name,
                                    color_confidence=color_conf,
                                    timestamp_sec=current_time_sec
                                )
                                track_history[current_track_id].append(event)
                                
                # Post-Processing: Find the most dominant color for each track_id (Temporal Smoothing)
                saved_count = 0
                for track_id, events in track_history.items():
                    if not events:
                        continue
                        
                    # Frequency count of colors
                    color_counts = defaultdict(float)
                    for ev in events:
                        # Weight by confidence to give better detections more importance
                        color_counts[ev.color] += ev.color_confidence
                        
                    # Find the best color
                    best_color = max(color_counts.items(), key=lambda item: item[1])[0]
                    
                    # Find the earliest event that matches this best color
                    best_event = None
                    for ev in events:
                        if ev.color == best_color:
                            best_event = ev
                            break
                            
                    if best_event:
                        db.insert_event(video_path.name, best_event)
                        saved_count += 1
                                
                console.print(f"Found and indexed [green]{saved_count}[/green] unique people.")
        return self

    def search_and_clip(self, color: str, padding: float = 2.0, duration: float = 5.0) -> "SmartCameraPipeline":
        """Searches the database for the given color and extracts clips."""
        console.print(f"\n[bold magenta]=== 3. SEARCH & EXTRACT PHASE ===[/bold magenta]")
        search_color = color.capitalize()
        console.print(f"Searching for Color: [bold yellow]{search_color}[/bold yellow]")
        
        with DatabaseManager(self.db_path) as db:
            events = db.get_events_by_color(search_color)
            
        if not events:
            console.print(f"[yellow]No events found for color '{search_color}'![/yellow]")
            return self
            
        clipper = VideoClipper()
        extracted_count = 0
        
        for e in events:
            # Only process events that belong to the files we just recorded (optional), 
            # but usually we want to extract everything matching the color, or we can filter.
            # Here we just extract what we find in the DB.
            video_filename = e["video_path"]
            timestamp = e["timestamp_sec"]
            track_id = e["track_id"]
            event_id = e["id"]
            
            full_input_path = self.input_dir / video_filename
            if not full_input_path.exists():
                continue
                
            start_sec = max(0.0, timestamp - padding)
            out_filename = f"clip_{video_filename}_track{track_id}_{search_color}_ev{event_id}.mp4"
            out_path = self.clips_dir / out_filename
            
            console.print(f"Extracting [cyan]{out_filename}[/cyan] (Start: {start_sec:.1f}s)...")
            clipper.extract_clip(full_input_path, out_path, start_sec, duration)
            extracted_count += 1
            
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
            .record_live(minutes=1.0)       # 1) Record for 1 minute
            .index_events()                 # 2) Index the recording
            .search_and_clip(color="Black") # 3) Extract all 'Black' occurrences
        )
    except KeyboardInterrupt:
        console.print("\n[bold yellow]Pipeline interrupted by user.[/bold yellow]")
    except Exception as e:
        console.print(f"\n[bold red]Pipeline Error:[/bold red] {e}")


