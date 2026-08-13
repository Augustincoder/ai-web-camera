"""
Color analysis module to determine the dominant color of the upper body of detected persons.
"""
import logging
from dataclasses import dataclass

import cv2
import numpy as np

from ai_web_camera.exceptions import AppError
from ai_web_camera.models import BoundingBox

logger = logging.getLogger(__name__)


@dataclass
class HSVRange:
    name: str
    lower: np.ndarray
    upper: np.ndarray


class ColorAnalyzer:
    """
    Analyzes image crops (specifically upper bodies) to determine their dominant color.
    Uses HSV color space for robustness against lighting variations.
    """

    def __init__(self) -> None:
        # Define basic color ranges in HSV space
        # OpenCV uses H: 0-179, S: 0-255, V: 0-255
        self.color_ranges = [
            # Black, White, Gray (Achromatic)
            HSVRange("Black", np.array([0, 0, 0]), np.array([179, 255, 50])),
            HSVRange("White", np.array([0, 0, 200]), np.array([179, 30, 255])),
            HSVRange("Gray", np.array([0, 0, 50]), np.array([179, 40, 200])),
            
            # Chromatic colors
            # Red wraps around the hue axis, so we'll handle it below as two ranges, 
            # but for simplicity we define two red ranges and combine later or just evaluate both.
            HSVRange("Red", np.array([0, 70, 50]), np.array([10, 255, 255])),
            HSVRange("Red", np.array([160, 70, 50]), np.array([179, 255, 255])),
            HSVRange("Orange", np.array([11, 70, 50]), np.array([25, 255, 255])),
            HSVRange("Yellow", np.array([26, 70, 50]), np.array([34, 255, 255])),
            HSVRange("Green", np.array([35, 70, 50]), np.array([85, 255, 255])),
            HSVRange("Blue", np.array([100, 70, 50]), np.array([140, 255, 255])),
            HSVRange("Purple", np.array([141, 70, 50]), np.array([159, 255, 255])),
        ]

    def estimate_color(self, frame: np.ndarray, bbox: BoundingBox) -> tuple[str, float]:
        """
        Estimates the dominant color of the upper body given a full frame and bounding box.
        
        Returns:
            Tuple of (color_name: str, confidence: float 0.0-1.0)
        """
        try:
            h, w = frame.shape[:2]
            
            # Ensure coordinates are within image boundaries
            x1 = max(0, int(bbox.x1))
            y1 = max(0, int(bbox.y1))
            x2 = min(w, int(bbox.x2))
            y2 = min(h, int(bbox.y2))
            
            # Width and height of the bounding box
            box_h = y2 - y1
            box_w = x2 - x1
            
            if box_h <= 10 or box_w <= 10:
                return "Unknown", 0.0

            # Crop the torso region:
            # Skip the top 15% (head) and take up to 50% of the height
            torso_y1 = y1 + int(box_h * 0.15)
            torso_y2 = y1 + int(box_h * 0.50)
            
            # Crop slightly from sides to avoid background inclusion
            torso_x1 = x1 + int(box_w * 0.15)
            torso_x2 = x2 - int(box_w * 0.15)
            
            # Ensure valid dimensions after shrinking
            if torso_x2 <= torso_x1 or torso_y2 <= torso_y1:
                return "Unknown", 0.0

            torso_crop = frame[torso_y1:torso_y2, torso_x1:torso_x2]
            if torso_crop.size == 0:
                return "Unknown", 0.0

            # Convert to HSV
            hsv_crop = cv2.cvtColor(torso_crop, cv2.COLOR_BGR2HSV)
            
            # Calculate pixel counts for each color
            color_counts: dict[str, int] = {}
            total_pixels = hsv_crop.shape[0] * hsv_crop.shape[1]
            
            for crange in self.color_ranges:
                mask = cv2.inRange(hsv_crop, crange.lower, crange.upper)
                count = cv2.countNonZero(mask)
                
                # Combine multiple ranges for the same color (e.g. Red)
                if crange.name in color_counts:
                    color_counts[crange.name] += count
                else:
                    color_counts[crange.name] = count
                    
            if not color_counts:
                return "Unknown", 0.0
                
            # Find the dominant color
            dominant_color = max(color_counts.items(), key=lambda item: item[1])
            name, count = dominant_color
            
            confidence = float(count / total_pixels) if total_pixels > 0 else 0.0
            
            # If the confidence is too low, we might not be sure
            if confidence < 0.10:
                return "Unknown", confidence
                
            return name, confidence

        except Exception as e:
            logger.warning(f"Failed to estimate color: {e}")
            return "Unknown", 0.0
