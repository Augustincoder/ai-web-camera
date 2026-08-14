"""
Type aliases and Data classes/Protocols.
"""
from dataclasses import dataclass

@dataclass
class BoundingBox:
    x1: float
    y1: float
    x2: float
    y2: float
    confidence: float
    track_id: int | None = None
    object_type: str = "person"

@dataclass
class DetectionEvent:
    track_id: int
    bbox: BoundingBox
    color: str
    color_confidence: float
    timestamp_sec: float
    object_type: str = "person"
