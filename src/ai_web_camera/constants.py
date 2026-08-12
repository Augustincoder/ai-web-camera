"""
Immutable constants for the application.
"""
from enum import Enum

class ColorLabel(str, Enum):
    RED = "red"
    ORANGE = "orange"
    YELLOW = "yellow"
    GREEN = "green"
    BLUE = "blue"
    PURPLE = "purple"
    BLACK = "black"
    WHITE = "white"
    GRAY = "gray"
    UNKNOWN = "unknown"

# Person class ID in COCO dataset
YOLO_PERSON_CLASS_ID = 0
