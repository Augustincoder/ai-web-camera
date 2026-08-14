import cv2
from ai_web_camera.core.detector import PersonDetector
from ai_web_camera.core.color_analyzer import ColorAnalyzer

detector = PersonDetector()
analyzer = ColorAnalyzer()

cap = cv2.VideoCapture("data/input/chained_live_20260813_115720.mp4")
for i in range(10):
    ret, frame = cap.read()
    if not ret: break
    
    results = detector.model.track(
        frame, device="cpu", conf=0.15, persist=True, tracker="bytetrack.yaml", verbose=False
    )
    
    boxes = results[0].boxes
    if boxes is not None:
        for box in boxes:
            cls_id = int(box.cls[0].cpu().item())
            object_type = detector.model.names[cls_id]
            track_id = int(box.id[0].cpu().item()) if box.id is not None else None
            
            from ai_web_camera.models import BoundingBox
            bbox = BoundingBox(
                x1=float(box.xyxy[0][0]), y1=float(box.xyxy[0][1]),
                x2=float(box.xyxy[0][2]), y2=float(box.xyxy[0][3]),
                confidence=float(box.conf[0]), track_id=track_id, object_type=object_type
            )
            
            color, conf = analyzer.estimate_color(frame, bbox)
            print(f"Frame {i}: {object_type} | Track {track_id} | Color {color} (Conf: {conf})")
