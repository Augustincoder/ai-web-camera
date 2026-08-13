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
            # Black: low value (brightness). Allow a bit more brightness (V up to 130) because cameras auto-expose.
            HSVRange("Black", np.array([0, 0, 0]), np.array([179, 255, 130])),
            # White: low saturation, very high value.
            HSVRange("White", np.array([0, 0, 180]), np.array([179, 50, 255])),
            # Gray: low saturation, medium value.
            HSVRange("Gray", np.array([0, 0, 76]), np.array([179, 60, 200])),
            
            # Chromatic colors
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
            
            box_h = y2 - y1
            box_w = x2 - x1
            
            if box_h <= 10 or box_w <= 10:
                return "Unknown", 0.0

            # Crop the torso region more aggressively to avoid background and arms.
            # Take top 15% to 45% of height, and center 50% of width.
            torso_y1 = y1 + int(box_h * 0.15)
            torso_y2 = y1 + int(box_h * 0.45)
            torso_x1 = x1 + int(box_w * 0.25)
            torso_x2 = x2 - int(box_w * 0.25)
            
            if torso_x2 <= torso_x1 or torso_y2 <= torso_y1:
                return "Unknown", 0.0

            torso_crop = frame[torso_y1:torso_y2, torso_x1:torso_x2]
            if torso_crop.size == 0:
                return "Unknown", 0.0

            # Convert to HSV
            hsv_crop = cv2.cvtColor(torso_crop, cv2.COLOR_BGR2HSV)
            ch, cw = hsv_crop.shape[:2]
            
            # Create a 2D Gaussian mask centered in the crop to heavily penalize 
            # background pixels at the edges (like chairs/walls) and prioritize the chest.
            sigma_x = max(1.0, cw / 5.0)
            sigma_y = max(1.0, ch / 5.0)
            x_kernel = cv2.getGaussianKernel(cw, sigma_x)
            y_kernel = cv2.getGaussianKernel(ch, sigma_y)
            gaussian_mask = y_kernel * x_kernel.T
            
            # Normalize so the maximum weight at the center is 1.0
            if gaussian_mask.max() > 0:
                gaussian_mask /= gaussian_mask.max()
                
            # Calculate weighted pixel counts for each color
            color_counts: dict[str, float] = {}
            total_weight = float(np.sum(gaussian_mask))
            
            for crange in self.color_ranges:
                mask = cv2.inRange(hsv_crop, crange.lower, crange.upper)
                
                # Mask is 255 where color matches. Convert to boolean 1 or 0 and multiply by weights
                weighted_count = np.sum((mask > 0) * gaussian_mask)
                
                # Combine multiple ranges for the same color (e.g. Red)
                if crange.name in color_counts:
                    color_counts[crange.name] += float(weighted_count)
                else:
                    color_counts[crange.name] = float(weighted_count)
                    
            if not color_counts or total_weight <= 0:
                return "Unknown", 0.0
                
            # Find the dominant color
            dominant_color = max(color_counts.items(), key=lambda item: item[1])
            name, count = dominant_color
            
            confidence = float(count / total_weight)
            
            # If the confidence is too low, we might not be sure
            if confidence < 0.10:
                return "Unknown", confidence
                
            return name, confidence

        except Exception as e:
            logger.warning(f"Failed to estimate color: {e}")
            return "Unknown", 0.0
