import cv2
from ai_web_camera.core.detector import PersonDetector

detector = PersonDetector()

cap = cv2.VideoCapture("data/input/chained_live_20260813_115720.mp4")
ret, frame = cap.read()
if ret:
    results = detector.model(frame, device="cpu")
    boxes = results[0].boxes
    for box in boxes:
        cls_id = int(box.cls[0].cpu().item())
        print(f"Detected class {cls_id}: {detector.model.names[cls_id]}")
