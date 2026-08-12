"""
Script to create a mock 2-second 720p video for testing purposes.
"""
import argparse
import sys
from pathlib import Path
import cv2
import numpy as np

def create_video(output_path: Path, fps: int = 30, duration_seconds: int = 2) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    width, height = 1280, 720
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(str(output_path), fourcc, float(fps), (width, height))
    
    total_frames = fps * duration_seconds
    
    for i in range(total_frames):
        # Create a background: moving gradient
        frame = np.zeros((height, width, 3), dtype=np.uint8)
        color_val = int((i / total_frames) * 255)
        frame[:, :] = (color_val, 50, 255 - color_val)  # B, G, R
        
        # Add frame text
        cv2.putText(frame, f"Test Frame {i}/{total_frames}", (50, 360), 
                    cv2.FONT_HERSHEY_SIMPLEX, 2, (255, 255, 255), 3)
        
        out.write(frame)
        
    out.release()
    print(f"Test video created successfully at {output_path}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=str, default="data/input/test_01.mp4")
    args = parser.parse_args()
    
    create_video(Path(args.output))
