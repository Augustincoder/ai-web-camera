import cv2
from ai_web_camera.core.detector import PersonDetector

detector = PersonDetector()

cap = cv2.VideoCapture("data/input/chained_live_20260813_115720.mp4")
for i in range(30):
    ret, frame = cap.read()
    if not ret: break
    
    # We use model.track like in pipeline.py
    results = detector.model.track(
        frame,
        device="cpu",
        conf=0.15,
        persist=True,
        tracker="bytetrack.yaml",
        verbose=False
    )
    
    boxes = results[0].boxes
    if boxes is not None and len(boxes) > 0:
        for box in boxes:
            cls_id = int(box.cls[0].cpu().item())
            track_id = int(box.id[0].cpu().item()) if box.id is not None else None
            print(f"Frame {i}: Class {detector.model.names[cls_id]} | Track {track_id}")
