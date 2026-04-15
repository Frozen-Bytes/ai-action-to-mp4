import argparse
import glob
import json
import os
from pathlib import Path
import sys

import cv2


def scale_point(point, width, height):
    """
    Normalizes coordinates from [0, 1000] scale to actual pixel dimensions.
    """
    if not point:
        return (0, 0)

    scaled = []
    for i in range(len(point)):
        # Determine if it's an X or Y coordinate based on index
        # Even indices (0, 2) are X (width), Odd indices (1, 3) are Y (height)
        if i % 2 == 0:
            scaled.append(int((point[i] / 1000.0) * width))
        else:
            scaled.append(int((point[i] / 1000.0) * height))
    return scaled

def generate_scenario_videos(json_dir: str, img_dir: str, output_dir: str) -> None:
    # Ensure output directory exists
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # 1. Find all .json metadata files
    json_files = glob.glob(os.path.join(json_dir, "*.json"))

    if not json_files:
        print(f"No JSON files found in {json_dir}")
        return

    for json_path in json_files:
        with open(json_path, 'r') as f:
            data = json.load(f)
        json_path_obj = Path(json_path)

        session_id = data.get("session_id")
        # Clean task name for filename safety
        task_name = data.get("task", "scenario").split(':')[0].replace(".", "_")
        video_path = os.path.join(output_dir, f"{json_path_obj.stem}.mp4")

        print(f"Processing session: {session_id}")

        processed_frames = []
        # Sort actions by step to ensure chronological video order
        actions = sorted(data.get("actions", []), key=lambda x: x.get("step", 0))

        for action in actions:
            step = action.get("step")
            action_type = action.get("action_type")

            # 2. Match image from the image directory
            img_pattern = os.path.join(img_dir, f"{session_id}_step_{step}.jpeg")
            img_files = glob.glob(img_pattern)

            if not img_files:
                continue

            img = cv2.imread(img_files[0])
            if img is None:
                continue

            # Get current image dimensions
            h, w, _ = img.shape

            # 3. Add Graphics
            if action_type == "CLICK":
                point = scale_point(action.get("point"), w, h)
                center = (int(point[0]), int(point[1]))
                cv2.circle(img, center, 40, (0, 0, 255), 5)
                cv2.circle(img, center, 5, (0, 0, 255), -1)
            elif action_type == "SLIDE":
                point_a = scale_point(action.get("point1"), w, h)
                point_b = scale_point(action.get("point2"), w, h)

                start_point = (int(point_a[0]), int(point_a[1]))
                end_point = (int(point_b[0]), int(point_b[1]))
                cv2.arrowedLine(img, start_point, end_point, (0, 0, 255), 8, tipLength=0.05)

            processed_frames.append(img)

        # 4. Generate .mp4
        if processed_frames:
            height, width, _ = processed_frames[0].shape
            out = cv2.VideoWriter(video_path, cv2.VideoWriter.fourcc(*'mp4v'), 0.5, (width, height))

            for frame in processed_frames:
                out.write(frame)

            out.release()
            print(f"Saved: {video_path}")

def main() -> int:
    parser = argparse.ArgumentParser(description="Generate scenario videos from JSON and Images.")
    parser.add_argument("--jsons", required=True, help="Directory containing .json files")
    parser.add_argument("--imgs", required=True, help="Directory containing .jpeg files")
    parser.add_argument("--out", default="./output", help="Directory to save .mp4 files")

    args = parser.parse_args()
    generate_scenario_videos(args.jsons, args.imgs, args.out)

    return 0


if __name__ == "__main__":
    sys.exit(main())
