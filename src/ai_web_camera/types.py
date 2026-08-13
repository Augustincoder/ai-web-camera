"""
Type aliases and Data classes/Protocols.
"""
from typing import TypedDict
from pydantic import BaseModel

class BoundingBox(BaseModel):
    x1: float
    y1: float
    x2: float
    y2: float
    confidence: float
    track_id: int | None = None

class DetectionEvent(BaseModel):
    track_id: int
    bbox: BoundingBox
    color: str
    color_confidence: float
    timestamp_sec: float
