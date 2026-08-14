"""
Person Detection wrapper for YOLO models.
"""
import structlog
from pathlib import Path
import cv2

import numpy as np

try:
    from ultralytics import YOLO
except ImportError as e:
    raise ImportError("ultralytics package is required but not installed.") from e

from ai_web_camera.config import config
from ai_web_camera.constants import YOLO_PERSON_CLASS_ID
from ai_web_camera.exceptions import InferenceError
from ai_web_camera.models import BoundingBox

logger = structlog.get_logger(__name__)


class PersonDetector:
    """
    Wrapper around YOLO for detecting people in images using GPU (CUDA) if available.
    """

    def __init__(self, model_path: str | Path | None = None) -> None:
        self.model_path = str(model_path or config.yolo_model_path)
        self.device = config.device
        
        # Check if the requested device is CUDA but the GPU is too old for modern PyTorch wheels
        if self.device == "cuda":
            try:
                import torch
                if torch.cuda.is_available():
                    cap = torch.cuda.get_device_capability()
                    # PyTorch 2.13+ wheels usually require compute capability >= 7.5
                    if cap[0] < 7 or (cap[0] == 7 and cap[1] < 5):
                        logger.warning(
                            f"GPU compute capability sm_{cap[0]}{cap[1]} is too old for modern PyTorch. "
                            "Falling back to CPU."
                        )
                        self.device = "cpu"
            except Exception:
                pass
                
        logger.info("loading_yolo_model", path=self.model_path, device=self.device)
        try:
            # Ultralytics will automatically download 'yolo11n.pt' if it doesn't exist locally
            self.model = YOLO(self.model_path)
        except Exception as e:
            raise InferenceError(f"Failed to load YOLO model: {e}") from e

    def detect(self, frame: np.ndarray) -> list[BoundingBox]:
        """
        Runs inference on a single frame and returns bounding boxes of detected objects.
        """
        try:
            results = self.model(
                frame,
                device=self.device,
                conf=config.detection_confidence,
                imgsz=config.imgsz,
                verbose=False
            )
        except Exception as e:
            raise InferenceError(f"Inference failed during detection: {e}") from e

        bboxes: list[BoundingBox] = []
        if not results:
            return bboxes

        boxes = results[0].boxes
        if boxes is None:
            return bboxes

        for box in boxes:
            coords = box.xyxy[0].cpu().numpy()
            conf = float(box.conf[0].cpu().item())
            class_id = int(box.cls[0].cpu().item())
            object_type = self.model.names[class_id]
            
            bbox = BoundingBox(
                x1=float(coords[0]),
                y1=float(coords[1]),
                x2=float(coords[2]),
                y2=float(coords[3]),
                confidence=conf,
                track_id=None,
                object_type=object_type
            )
            bboxes.append(bbox)
            
        return bboxes

    def track(self, frame: np.ndarray) -> list[BoundingBox]:
        """
        Runs object tracking on a sequence of frames, assigning consistent track_ids.
        Should be called consecutively on sequential frames.
        """
        try:
            # 1. Convert to LAB color space for luminance manipulation
            lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
            l_channel, a_channel, b_channel = cv2.split(lab)
            
            # 2. Apply CLAHE (Contrast Limited Adaptive Histogram Equalization) 
            # to the L-channel (Lightness) to recover details in shadows/highlights
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            cl = clahe.apply(l_channel)
            
            # 3. Merge back and convert to BGR for YOLO
            merged = cv2.merge((cl, a_channel, b_channel))
            enhanced_frame = cv2.cvtColor(merged, cv2.COLOR_LAB2BGR)

            results = self.model.track(
                enhanced_frame,
                device=self.device,
                conf=config.detection_confidence,
                iou=0.45,  # Stricter NMS to suppress overlapping duplicates
                imgsz=config.imgsz,
                persist=True,
                tracker="bytetrack.yaml",
                verbose=False
            )
        except Exception as e:
            raise InferenceError(f"Inference failed during tracking: {e}") from e

        bboxes: list[BoundingBox] = []
        if not results:
            return bboxes

        boxes = results[0].boxes
        if boxes is None:
            return bboxes

        for box in boxes:
            coords = box.xyxy[0].cpu().numpy()
            
            # Filter out tiny objects (usually false positives / noise)
            width = float(coords[2]) - float(coords[0])
            height = float(coords[3]) - float(coords[1])
            if width * height < 2500:
                continue
                
            conf = float(box.conf[0].cpu().item())
            class_id = int(box.cls[0].cpu().item())
            object_type = self.model.names[class_id]
            
            track_id = None
            if box.id is not None:
                track_id = int(box.id[0].cpu().item())
                
            bbox = BoundingBox(
                x1=float(coords[0]),
                y1=float(coords[1]),
                x2=float(coords[2]),
                y2=float(coords[3]),
                confidence=conf,
                track_id=track_id,
                object_type=object_type
            )
            bboxes.append(bbox)
            
        logger.debug(f"Tracked {len(bboxes)} objects: {[b.object_type for b in bboxes]}")
        return bboxes
