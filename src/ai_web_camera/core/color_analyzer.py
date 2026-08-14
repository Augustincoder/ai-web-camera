"""
Color analysis module to determine the dominant color of the upper body of detected persons.
"""
import structlog
from dataclasses import dataclass

import cv2
import numpy as np

from ai_web_camera.exceptions import AppError
from ai_web_camera.models import BoundingBox

logger = structlog.get_logger(__name__)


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
        # Reference colors defined in BGR format
        self.reference_colors_bgr = {
            "Black": np.array([30, 30, 30], dtype=np.uint8),
            "White": np.array([240, 240, 240], dtype=np.uint8),
            "Gray": np.array([128, 128, 128], dtype=np.uint8),
            "Red": np.array([0, 0, 200], dtype=np.uint8),
            "Orange": np.array([0, 100, 255], dtype=np.uint8),
            "Yellow": np.array([0, 200, 255], dtype=np.uint8),
            "Green": np.array([0, 200, 0], dtype=np.uint8),
            "Blue": np.array([200, 0, 0], dtype=np.uint8),
            "Purple": np.array([200, 0, 150], dtype=np.uint8)
        }
        
        # Pre-compute LAB values for reference colors
        self.reference_colors_lab = {}
        for name, bgr in self.reference_colors_bgr.items():
            # cv2.cvtColor requires a 2D or 3D image, so we wrap the single pixel
            bgr_img = np.array([[bgr]], dtype=np.uint8)
            lab_img = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2LAB)
            self.reference_colors_lab[name] = lab_img[0][0].astype(np.float32)

    def estimate_color(self, frame: np.ndarray, bbox: BoundingBox) -> tuple[str, float]:
        """
        Estimates the dominant color of the upper body given a full frame and bounding box.
        Uses K-Means clustering and perceptually uniform CIE LAB color space.
        """
        try:
            h, w = frame.shape[:2]
            
            x1, y1 = max(0, int(bbox.x1)), max(0, int(bbox.y1))
            x2, y2 = min(w, int(bbox.x2)), min(h, int(bbox.y2))
            
            box_h, box_w = y2 - y1, x2 - x1
            
            if box_h <= 10 or box_w <= 10:
                return "Unknown", 0.0

            if getattr(bbox, 'object_type', 'person') == 'person':
                # Torso crop
                crop_y1, crop_y2 = y1 + int(box_h * 0.15), y1 + int(box_h * 0.45)
                crop_x1, crop_x2 = x1 + int(box_w * 0.25), x2 - int(box_w * 0.25)
            else:
                # Center 80% crop
                crop_y1, crop_y2 = y1 + int(box_h * 0.1), y1 + int(box_h * 0.9)
                crop_x1, crop_x2 = x1 + int(box_w * 0.1), x2 - int(box_w * 0.1)
                
            crop_y1, crop_y2 = max(0, crop_y1), min(h, max(crop_y1 + 1, crop_y2))
            crop_x1, crop_x2 = max(0, crop_x1), min(w, max(crop_x1 + 1, crop_x2))

            bgr_crop = frame[crop_y1:crop_y2, crop_x1:crop_x2]
            ch, cw = bgr_crop.shape[:2]
            
            # Create a 2D Gaussian mask centered in the crop
            sigma_x, sigma_y = max(1.0, cw / 5.0), max(1.0, ch / 5.0)
            x_kernel = cv2.getGaussianKernel(cw, sigma_x)
            y_kernel = cv2.getGaussianKernel(ch, sigma_y)
            gaussian_mask = y_kernel * x_kernel.T
            
            if gaussian_mask.max() > 0:
                gaussian_mask /= gaussian_mask.max()
                
            # Filter pixels that are near the center (weight > 0.3)
            mask_bool = gaussian_mask > 0.3
            pixels = bgr_crop[mask_bool].reshape((-1, 3)).astype(np.float32)
            
            if len(pixels) < 5:
                return "Unknown", 0.0
                
            # K-Means clustering (K=4) to find the dominant color
            criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0)
            K = min(4, len(pixels))
            _, labels, centers = cv2.kmeans(pixels, K, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS)
            
            # Find the most frequent cluster
            counts = np.bincount(labels.flatten())
            dominant_cluster_idx = int(np.argmax(counts))
            dominant_bgr = centers[dominant_cluster_idx]
            
            # Convert dominant centroid to LAB
            dominant_bgr_img = np.array([[dominant_bgr]], dtype=np.uint8)
            dominant_lab = cv2.cvtColor(dominant_bgr_img, cv2.COLOR_BGR2LAB)[0][0].astype(np.float32)
            
            # Find the closest reference color in LAB space
            best_color_name = "Unknown"
            min_dist = float('inf')
            
            for name, ref_lab in self.reference_colors_lab.items():
                # Euclidean distance in CIE LAB space corresponds well to human perception
                dist = float(np.linalg.norm(dominant_lab - ref_lab))
                
                # Slight penalty for achromatic colors to favor chromatic ones if close
                if name in ["Black", "White", "Gray"]:
                    dist *= 1.1
                    
                if dist < min_dist:
                    min_dist = dist
                    best_color_name = name
                    
            # Normalize distance to a 0.0 - 1.0 confidence score. 
            # Max possible distance in 8-bit LAB space is around 255.
            confidence = max(0.0, 1.0 - (min_dist / 150.0))
            
            import structlog
            logger = structlog.get_logger(__name__)
            
            if confidence < 0.2:
                logger.debug(f"Color dropped for {getattr(bbox, 'object_type', 'unknown')}: distance={min_dist:.2f}, conf={confidence:.2f} (closest was {best_color_name})")
                return "Unknown", 0.0
                
            logger.debug(f"Color matched for {getattr(bbox, 'object_type', 'unknown')}: {best_color_name} with dist={min_dist:.2f}, conf={confidence:.2f}")
            return best_color_name, float(confidence)

        except Exception as e:
            logger.warning(f"Failed to estimate color: {e}")
            return "Unknown", 0.0
