import cv2
from ai_web_camera.core.video_reader import VideoReader
from ai_web_camera.core.detector import PersonDetector
from ai_web_camera.core.color_analyzer import ColorAnalyzer

video_path = "data/input/chained_live_20260813_121453.mp4"
detector = PersonDetector()
analyzer = ColorAnalyzer()

detected_boxes = 0

with VideoReader(video_path) as reader:
    for idx, frame in enumerate(reader.iter_frames(sample_every=10)):
        if isinstance(frame, tuple):
            frame_idx, frame_data = frame
        else:
            frame_idx = idx * 10
            frame_data = frame
            
        bboxes = detector.track(frame_data)
        if bboxes:
            detected_boxes += 1
            for box in bboxes:
                # crop the torso
                x1, y1, x2, y2 = int(box.x1), int(box.y1), int(box.x2), int(box.y2)
                box_h, box_w = y2 - y1, x2 - x1
                if box_h > 10 and box_w > 10:
                    torso_y1, torso_y2 = y1 + int(box_h * 0.15), y1 + int(box_h * 0.45)
                    torso_x1, torso_x2 = x1 + int(box_w * 0.25), x2 - int(box_w * 0.25)
                    torso_crop = frame_data[torso_y1:torso_y2, torso_x1:torso_x2]
                    if torso_crop.size > 0:
                        hsv = cv2.cvtColor(torso_crop, cv2.COLOR_BGR2HSV)
                        avg_h, avg_s, avg_v = hsv.mean(axis=(0,1))
                        
                        color, conf = analyzer.estimate_color(frame_data, box)
                        print(f"Frame {frame_idx} | Track {box.track_id} | H:{avg_h:.1f}, S:{avg_s:.1f}, V:{avg_v:.1f} | Res: {color} {conf:.2f}")

print(f"Total frames with detections: {detected_boxes}")
