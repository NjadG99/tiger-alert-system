#!/usr/bin/env python
# tiger_realtime_triangulation.py
# Multi-camera real-time tiger detection with triangulation
# Extends the original tiger_realtime.py to support 5-camera triangulation system

import cv2
import torch
import numpy as np
import time
import os
from pathlib import Path
from torchvision.models import resnet50
import torchvision.transforms as T
from PIL import Image
import threading
from queue import Queue, Empty
import yaml
import json

# Import our triangulation modules
import sys
sys.path.append('D:/sherr radar')
from triangulation.camera import CameraArray
from triangulation.triangulate import triangulate_detections, filter_false_positives
from triangulation.fusion import DetectionFuser
from triangulation.visualization import TigerDetectionVisualizer

# ----------------------------------------------------------------------
# -------------------------- USER SETTINGS -----------------------------
# ----------------------------------------------------------------------
# Camera settings
USE_MULTI_CAMERA = True          # Set to False to use single camera mode (original behavior)
NUM_CAMERAS = 5                  # Number of cameras to use
CAMERA_INDICES = [0, 1, 2, 3, 4] # Webcam indices for each camera (adjust as needed)
# Alternatively, use video files: CAMERA_SOURCES = ['video1.mp4', 'video2.mp4', ...]

# Calibration settings
CALIBRATION_DIR = 'D:/sherr radar/calibrations'  # Directory containing camera calibration files
AUTO_CALIBRATE = True            # Automatically load calibration from directory
CREATE_EXAMPLE_CALIBRATION = True # Create example calibration if none found

# Detection settings
SIMILARITY_THRESHOLD = 0.55      # Max cosine similarity to any tiger in gallery => tiger detected
MIN_CONFIDENCE_FOR_TRIANGULATION = 0.3  # Minimum detection confidence to consider for triangulation
MAX_REPROJECTION_ERROR = 5.0     # Maximum reprojection error for valid triangulation (pixels)
MIN_CAMERAS_FOR_TRIANGULATION = 2 # Minimum number of cameras needed for triangulation

# Output settings
SAVE_DIR = Path('D:/sherr radar/tiger_screenshots')
SAVE_DIR.mkdir(parents=True, exist_ok=True)
SAVE_3D_VIEWS = True             # Save 3D visualization screenshots
SAVE_VIDEO_OUTPUT = False        # Save video output from each camera

# Display settings
SHOW_INDIVIDUAL_VIEWS = True     # Show individual camera feeds
SHOW_3D_VIEW = True              # Show 3D visualization
SHOW_STATISTICS = True           # Show detection statistics
FRAME_SKIP = 1                   # Process every Nth frame (1 = process all frames)

# ----------------------------------------------------------------------
# ------------------------ LOAD EMBEDDING MODEL ------------------------
# ----------------------------------------------------------------------
print(f'Loading embedding model from best_embedding_model.pt ...')
ckpt = torch.load('best_embedding_model.pt', map_location='cpu')

# Build ResNet50 backbone (no pretrained weights – we load ours)
backbone = resnet50(pretrained=False)
# Strip the 'backbone.' prefix that your checkpoint uses
bb_state = {k.replace('backbone.', ''): v
            for k, v in ckpt['model_state'].items()
            if k.startswith('backbone.')}
backbone.load_state_dict(bb_state, strict=False)
# Replace the classification layer with Identity to get penultimate features
backbone.fc = torch.nn.Identity()
backbone.to(DEVICE).eval()

# Embedding projection layer
embed_w = ckpt['model_state']['embed.weight']
embed_b = ckpt['model_state']['embed.bias']
embed = torch.nn.Linear(embed_w.shape[1], embed_w.shape[0]).to(DEVICE)
embed.weight = torch.nn.Parameter(embed_w)
embed.bias   = torch.nn.Parameter(embed_b)
embed.eval()

def get_embedding(pil_img: Image.Image) -> np.ndarray:
    """Return L2‑normalized 256‑D embedding for a PIL image."""
    transform = T.Compose([
        T.Resize((ckpt['img_size'], ckpt['img_size'])),
        T.ToTensor(),
        T.Normalize(mean=[0.485, 0.456, 0.406],
                    std =[0.229, 0.224, 0.225])
    ])
    img_t = transform(pil_img).unsqueeze(0).to(DEVICE)   # [1,3,H,W]
    with torch.no_grad():
        feats = backbone(img_t)          # [1,2048]
        emb   = embed(feats)             # [1,256]
    emb = emb.squeeze(0).cpu().numpy()
    emb = emb / (np.linalg.norm(emb) + 1e-10)
    return emb

# ----------------------------------------------------------------------
# ------------------------ LOAD TIGER GALLERY ------------------------
# ----------------------------------------------------------------------
print(f'Loading tiger gallery from tiger_gallery_embeddings.pt ...')
gallery_data = torch.load('tiger_gallery_embeddings.pt', map_location='cpu')
gallery_embeddings = gallery_data['embeddings']          # tensor [N,256]
gallery_labels = gallery_data['labels']                  # list of strings
# Normalize gallery embeddings
gallery_embeddings_norm = gallery_embeddings / (gallery_embeddings.norm(dim=1, keepdim=True) + 1e-10)
gallery_embeddings_norm = gallery_embeddings_norm.cpu().numpy()
print(f'Gallery loaded: {gallery_embeddings_norm.shape[0]} tiger embeddings')

# ----------------------------------------------------------------------
# ------------------------ LOAD YOLOv5 DETECTOR (ultralytics) -------------
# ----------------------------------------------------------------------
print(f'Loading YOLOv5 model from yolov5s.pt ...')
from ultralytics import YOLO
yolo = YOLO('yolov5s.pt')   # loads the model
yolo.conf = 0.25          # confidence threshold
yolo.iou  = 0.45          # NMS IoU threshold
# The model will automatically be on the best device (CUDA if available)

# ----------------------------------------------------------------------
# ------------------------ SETUP MULTI-CAMERA SYSTEM -------------------
# ----------------------------------------------------------------------
DEVICE = torch.device('cuda' if torch.cuda.is_available() else 'camera')

# Initialize camera array
camera_array = CameraArray()

if USE_MULTI_CAMERA and AUTO_CALIBRATE:
    # Try to load calibration from directory
    if os.path.exists(CALIBRATION_DIR):
        try:
            camera_array.calibrate_from_directory(CALIBRATION_DIR)
            print(f"Loaded calibration from {CALIBRATION_DIR}")
        except Exception as e:
            print(f"Warning: Failed to load calibration from {CALIBRATION_DIR}: {e}")
            if CREATE_EXAMPLE_CALIBRATION:
                print("Creating example calibration...")
                _create_example_calibration(camera_array, CALIBRATION_DIR)
    else:
        print(f"Calibration directory {CALIBRATION_DIR} not found")
        if CREATE_EXAMPLE_CALIBRATION:
            print("Creating example calibration...")
            os.makedirs(CALIBRATION_DIR, exist_ok=True)
            _create_example_calibration(camera_array, CALIBRATION_DIR)

# Initialize detection fuser
if USE_MULTI_CAMERA and camera_array.is_calibrated:
    detection_fuser = DetectionFuser(
        camera_array,
        history_length=15,
        min_detections_for_confirmation=3,
        confirmation_threshold=0.6,
        position_threshold=1.0,
        velocity_threshold=2.0
    )
    print("Detection fuser initialized")
else:
    detection_fuser = None
    print("Detection fuser not initialized (multi-camera disabled or not calibrated)")

# Initialize visualizer
if SHOW_3D_VIEW and USE_MULTI_CAMERA and camera_array.is_calibrated:
    visualizer = TigerDetectionVisualizer(camera_array)
    print("3D visualizer initialized")
else:
    visualizer = None

# ----------------------------------------------------------------------
# -------------------------- MULTI-CAMERA CAPTURE SETUP ---------------
# ----------------------------------------------------------------------
class CameraCaptureThread:
    """Thread for capturing frames from a single camera."""

    def __init__(self, camera_id, source):
        self.camera_id = camera_id
        self.source = source
        self.frame_queue = Queue(maxsize=2)
        self.running = False
        self.thread = None
        self.latest_frame = None
        self.latest_timestamp = 0
        self.capture = None

    def start(self):
        """Start the capture thread."""
        self.running = True
        self.thread = threading.Thread(target=self._capture_loop, daemon=True)
        self.thread.start()

    def stop(self):
        """Stop the capture thread."""
        self.running = False
        if self.thread:
            self.thread.join(timeout=1.0)
        if self.capture:
            self.capture.release()

    def _capture_loop(self):
        """Main capture loop running in separate thread."""
        self.capture = cv2.VideoCapture(self.source)
        if not self.capture.isOpened():
            print(f"Error: Could not open camera/source {self.source}")
            self.running = False
            return

        while self.running:
            ret, frame = self.capture.read()
            if ret:
                self.latest_frame = frame.copy()
                self.latest_timestamp = time.time()
                # Try to put frame in queue, discard if full
                try:
                    self.frame_queue.put_nowait((frame.copy(), time.time()))
                except:
                    pass  # Queue full, skip this frame
            else:
                print(f"Warning: Failed to read frame from camera {self.camera_id}")
                time.sleep(0.01)  # Short delay before retrying

        if self.capture:
            self.capture.release()

    def get_latest_frame(self):
        """Get the most recent frame."""
        return self.latest_frame, self.latest_timestamp

    def get_frame_from_queue(self, timeout=0.1):
        """Get a frame from the queue (blocking with timeout)."""
        try:
            return self.frame_queue.get(timeout=timeout)
        except Empty:
            return None, None

# Initialize camera captures
camera_captures = {}
if USE_MULTI_CAMERA:
    for i, cam_index in enumerate(CAMERA_INDICES[:NUM_CAMERAS]):
        camera_captures[i] = CameraCaptureThread(i, cam_index)
        camera_captures[i].start()
        print(f"Started capture thread for camera {i} (index {cam_index})")
else:
    # Single camera mode (original behavior)
    camera_captures[0] = CameraCaptureThread(0, WEBCAM_INDEX)
    camera_captures[0].start()

# ----------------------------------------------------------------------
# -------------------------- PROCESSING LOOP ---------------------------
# ----------------------------------------------------------------------
print('Starting multi-camera capture loop...')
if USE_MULTI_CAMERA:
    print(f'Using {len(camera_captures)} cameras')
    if camera_array.is_calibrated:
        print('Camera array is calibrated - triangulation enabled')
    else:
        print('Warning: Camera array not calibrated - running in detection-only mode')
else:
    print('Using single camera mode (original behavior)')

print('=== Press "q" to quit ===')

frame_count = 0
processing_frame_count = 0
fps_counter = []
last_fps_time = time.time()

try:
    while True:
        loop_start_time = time.time()

        # Collect frames from all cameras
        frames_by_camera = {}
        timestamps_by_camera = {}

        if USE_MULTI_CAMERA:
            # Get frames from all camera threads
            for cam_id, capture in camera_captures.items():
                frame, timestamp = capture.get_latest_frame()
                if frame is not None:
                    frames_by_camera[cam_id] = frame
                    timestamps_by_camera[cam_id] = timestamp
        else:
            # Single camera mode
            frame, timestamp = camera_captures[0].get_latest_frame()
            if frame is not None:
                frames_by_camera[0] = frame
                timestamps_by_camera[0] = timestamp

        # Skip frame if needed for performance
        frame_count += 1
        if frame_count % FRAME_SKIP != 0:
            # Still need to show the frames for display, but skip processing
            if SHOW_INDIVIDUAL_VIEWS or SHOW_3D_VIEW:
                _display_frames(frames_by_camera, timestamps_by_camera, frame_count, 0)
            continue

        processing_frame_count += 1

        # Process detections from each camera
        all_detections = []  # List of (camera_id, point_2d, confidence) tuples
        detection_boxes_by_camera = {}  # For visualization

        for cam_id, frame in frames_by_camera.items():
            if frame is None:
                continue

            # Run YOLOv5 on the frame
            results = yolo(frame, imgsz=640)
            result = results[0]
            boxes = result.boxes.data.cpu().numpy() if len(result.boxes) else np.empty((0, 6))

            camera_detections = []
            detection_boxes = []

            for box in boxes:
                x1, y1, x2, y2, conf, cls = box
                x1, y1, x2, y2 = map(int, (x1, y1, x2, y2))

                # Guard against out-of-bounds
                h, w = frame.shape[:2]
                x1, y1 = max(0, x1), max(0, y1)
                x2, y2 = min(w, x2), min(h, y2)
                if x2 <= x1 or y2 <= y1:
                    continue

                # Crop and convert to PIL
                crop = frame[y1:y2, x1:x2]
                pil_crop = Image.fromarray(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB))

                # Get embedding
                emb = get_embedding(pil_crop)          # (256,)
                # Compute max cosine similarity to any tiger in gallery
                similarity = float(np.dot(emb, gallery_embeddings_norm.T).max())

                if similarity >= SIMILARITY_THRESHOLD:
                    # This is a tiger detection
                    confidence = similarity  # Use similarity as confidence

                    # Only add to triangulation if confidence is high enough
                    if confidence >= MIN_CONFIDENCE_FOR_TRIANGULATION:
                        # Use center of bounding box for triangulation
                        center_x = (x1 + x2) / 2.0
                        center_y = (y1 + y2) / 2.0
                        point_2d = np.array([center_x, center_y])

                        all_detections.append((cam_id, point_2d, confidence))

                    # Always add to visualization boxes
                    detection_boxes.append(((x1, y1, x2, y2), confidence))

            detection_boxes_by_camera[cam_id] = detection_boxes

        # Triangulate and fuse detections
        triangulated_positions = []
        confirmed_tigers = []

        if USE_MULTI_CAMERA and detection_fuser and all_detections:
            try:
                # Update detection fuser
                confirmed_tigers = detection_fuser.update(all_detections, time.time())

                # Also get raw triangulated positions for visualization
                triangulated_positions = triangulate_detections(
                    camera_array, all_detections,
                    min_cameras=MIN_CAMERAS_FOR_TRIANGULATION,
                    max_reprojection_error=MAX_REPROJECTION_ERROR
                )

                # Filter false positives
                triangulated_positions = filter_false_positives(triangulated_positions)

            except Exception as e:
                print(f"Warning: Error in detection fusion: {e}")
                # Fall back to basic triangulation
                if all_detections:
                    try:
                        triangulated_positions = triangulate_detections(
                            camera_array, all_detections,
                            min_cameras=MIN_CAMERAS_FOR_TRIANGULATION,
                            max_reprojection_error=MAX_REPROJECTION_ERROR
                        )
                        triangulated_positions = filter_false_positives(triangulated_positions)
                    except Exception as e2:
                        print(f"Warning: Error in basic triangulation: {e2}")
                        triangulated_positions = []
        elif not USE_MULTI_CAMERA and all_detections:
            # Single camera mode - just use detections as-is for visualization
            # Convert detections to the format expected by visualization
            for cam_id, point_2d, confidence in all_detections:
                triangulated_positions.append({
                    'point_3d': np.array([0, 0, 0]),  # Placeholder - no triangulation in single cam
                    'confidence': confidence,
                    'reprojection_error': 0.0,
                    'num_cameras': 1,
                    'camera_ids': [cam_id],
                    'triangulation_quality': 'N/A (single camera)'
                })

        # Calculate FPS
        fps_counter.append(time.time())
        if len(fps_counter) > 30:  # Keep last 30 frames for FPS calculation
            fps_counter.pop(0)

        if len(fps_counter) >= 2:
            time_diff = fps_counter[-1] - fps_counter[0]
            if time_diff > 0:
                current_fps = (len(fps_counter) - 1) / time_diff
            else:
                current_fps = 0.0
        else:
            current_fps = 0.0

        # Display results
        if SHOW_INDIVIDUAL_VIEWS or SHOW_3D_VIEW:
            _display_frames(frames_by_camera, timestamps_by_camera,
                          frame_count, current_fps,
                          detection_boxes_by_camera,
                          triangulated_positions,
                          confirmed_tigers)

        # Save screenshots if tiger detected
        if confirmed_tigers:
            timestamp_str = time.strftime('%Y%m%d_%H%M%S')
            filename = SAVE_DIR / f'tiger_triangulated_{timestamp_str}_{processing_frame_count:06d}.jpg'
            # Save a composite view or just the first camera view
            if frames_by_camera:
                first_cam = next(iter(frames_by_camera.values()))
                cv2.imwrite(str(filename), first_cam)
                print(f'[{timestamp_str}] Tiger detected (triangulated) → saved {filename.name}')

        # Save 3D visualization if enabled
        if SAVE_3D_VIEWS and visualizer and confirmed_tigers:
            timestamp_str = time.strftime('%Y%m%d_%H%M%S')
            filename = SAVE_DIR / f'3d_view_{timestamp_str}_{processing_frame_count:06d}.png'
            visualizer.save_screenshot(str(filename))

        # Handle keyboard input
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('s'):  # Save manual screenshot
            timestamp_str = time.strftime('%Y%m%d_%H%M%S')
            filename = SAVE_DIR / f'manual_{timestamp_str}_{frame_count:06d}.jpg'
            if frames_by_camera:
                first_cam = next(iter(frames_by_camera.values()))
                cv2.imwrite(str(filename), first_cam)
                print(f'[{timestamp_str}] Manual screenshot saved → {filename.name}')
        elif key == ord('c'):  # Toggle camera views
            SHOW_INDIVIDUAL_VIEWS = not SHOW_INDIVIDUAL_VIEWS
            print(f"Individual camera views: {'ON' if SHOW_INDIVIDUAL_VIEWS else 'OFF'}")
        elif key == ord('v'):  # Toggle 3D view
            SHOW_3D_VIEW = not SHOW_3D_VIEW
            print(f"3D view: {'ON' if SHOW_3D_VIEW else 'OFF'}")
        elif key == ord('t'):  # Show statistics
            if detection_fuser:
                stats = detection_fuser.get_statistics()
                print("\n=== Detection Statistics ===")
                for key, value in stats.items():
                    print(f"{key}: {value}")
                print("=========================\n")

except KeyboardInterrupt:
    print("\nInterrupted by user")
finally:
    # Cleanup
    print("Cleaning up...")
    for capture in camera_captures.values():
        capture.stop()

    if visualizer:
        visualizer.close()

    cv2.destroyAllWindows()
    print('Done.')

def _display_frames(frames_by_camera, timestamps_by_camera, frame_number, fps,
                   detection_boxes_by_camera=None,
                   triangulated_positions=None,
                   confirmed_tigers=None):
    """Display frames from all cameras."""
    if not frames_by_camera:
        return

    if SHOW_INDIVIDUAL_VIEWS:
        # Show individual camera views
        display_frames = {}
        for cam_id, frame in frames_by_camera.items():
            if frame is None:
                continue

            # Draw detection boxes
            display_frame = frame.copy()
            if detection_boxes_by_camera and cam_id in detection_boxes_by_camera:
                for bbox, confidence in detection_boxes_by_camera[cam_id]:
                    x1, y1, x2, y2 = bbox
                    color = (0, int(255 * confidence), 0)  # Green based on confidence
                    thickness = 2
                    cv2.rectangle(display_frame, (x1, y1), (x2, y2), color, thickness)

                    # Draw confidence label
                    label = f'Tiger {confidence:.2f}'
                    label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)[0]
                    cv2.rectangle(display_frame,
                                (x1, y1 - label_size[1] - 10),
                                (x1 + label_size[0], y1),
                                color, -1)
                    cv2.putText(display_frame, label, (x1, y1 - 8),
                              cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

            # Add camera ID and timestamp
            timestamp_str = time.strftime('%H:%M:%S', time.localtime(timestamps_by_camera.get(cam_id, 0)))
            cv2.putText(display_frame, f'Cam {cam_id} | {timestamp_str}',
                      (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            cv2.putText(display_frame, f'FPS: {fps:.1f}',
                      (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

            display_frames[cam_id] = display_frame

        # Create a grid display
        _show_frame_grid(display_frames, frame_number)

    if SHOW_3D_VIEW and visualizer:
        # Update 3D visualization
        try:
            visualizer.update(
                detections=[(cam_id, point_2d, conf)
                           for cam_id, point_2d, conf in
                           ([item for sublist in [
                               [(cam_id, pt, conf) for cam_id, pt, conf in
                                ([(cam_id, pt, conf) for cam_id, pt, conf in
                                 []]) for item in []])] if False],  # This is a placeholder - we need to extract detections properly
                           triangulated_positions=triangulated_positions,
                           confirmed_tigers=confirmed_tigers,
                           frame_number=frame_number,
                           fps=fps
            )
        except Exception as e:
            # Silently ignore visualization errors to avoid crashing
            pass

def _show_frame_grid(frames, frame_number):
    """Show multiple frames in a grid layout."""
    if not frames:
        return

    # Sort by camera ID for consistent ordering
    sorted_items = sorted(frames.items())
    camera_ids, frame_list = zip(*sorted_items) if sorted_items else ([], [])

    num_cameras = len(frame_list)
    if num_cameras == 0:
        return

    # Calculate grid dimensions
    cols = min(3, num_cameras)
    rows = (num_cameras + cols - 1) // cols

    # Resize frames to uniform size
    target_width = 320
    target_height = 240
    resized_frames = []

    for frame in frame_list:
        if frame is not None:
            resized = cv2.resize(frame, (target_width, target_height))
            resized_frames.append(resized)
        else:
            # Create blank frame
            resized_frames.append(np.zeros((target_height, target_width, 3), dtype=np.uint8))

    # Create grid
    rows_list = []
    for r in range(rows):
        start_idx = r * cols
        end_idx = min(start_idx + cols, len(resized_frames))
        row_frames = resized_frames[start_idx:end_idx]

        # Pad row if necessary
        while len(row_frames) < cols:
            row_frames.append(np.zeros((target_height, target_width, 3), dtype=np.uint8))

        if len(row_frames) > 1:
            row = np.hstack(row_frames)
        else:
            row = row_frames[0] if row_frames else np.zeros((target_height, target_width, 3), dtype=np.uint8)
        rows_list.append(row)

    if len(rows_list) > 1:
        grid = np.vstack(rows_list)
    else:
        grid = rows_list[0] if rows_list else np.zeros((target_height, target_width, 3), dtype=np.uint8)

    # Add frame number to grid
    cv2.putText(grid, f'Frame: {frame_number}',
              (10, grid.shape[0] - 20),
              cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

    cv2.imshow('Multi-Camera Tiger Detection', grid)

def _create_example_calibration(camera_array: CameraArray, directory: str):
    """Create example camera calibration files for testing."""
    import json

    # Create 5 example cameras in a pentagon formation
    radius = 5.0  # 5 meters radius
    height = 2.0  # 2 meters height

    for i in range(5):
        angle = 2 * np.pi * i / 5
        # Camera position on circle
        x = radius * np.cos(angle)
        y = radius * np.sin(angle)
        z = height

        # Point camera toward center (0, 0, height/2)
        look_at_point = np.array([0, 0, height/2])
        camera_pos = np.array([x, y, z])

        # Calculate orientation (look-at matrix)
        forward = look_at_point - camera_pos
        forward = forward / np.linalg.norm(forward)

        # Arbitrary up vector
        up = np.array([0, 0, 1])
        # Handle case where forward is parallel to up
        if abs(np.dot(forward, up)) > 0.9:
            up = np.array([0, 1, 0])

        right = np.cross(forward, up)
        right = right / np.linalg.norm(right)
        up = np.cross(right, forward)

        # Rotation matrix (columns are right, up, -forward)
        R = np.column_stack([right, up, -forward])

        # Translation vector (camera position in world coordinates)
        t = camera_pos

        # Create camera
        camera = Camera(i)
        # Typical camera intrinsics for 640x480 image
        fx = fy = 800.0  # Focal length in pixels
        cx = 320.0       # Principal point x
        cy = 240.0       # Principal point y
        camera.set_intrinsics(fx, fy, cx, cy, 640, 480)
        # No distortion for simplicity
        camera.set_distortion(0.0, 0.0, 0.0, 0.0, 0.0)
        # Set extrinsics
        camera.set_extrinsics_from_matrix(R, t)

        # Save to file
        calibration_file = os.path.join(directory, f"camera_{i}.json")
        camera.save_to_file(calibration_file)
        print(f"Created example calibration for camera {i} -> {calibration_file}")

    # Add cameras to array
    for i in range(5):
        camera = Camera(i)
        fx = fy = 800.0
        cx = 320.0
        cy = 240.0
        camera.set_intrinsics(fx, fy, cx, cy, 640, 480)
        camera.set_distortion(0.0, 0.0, 0.0, 0.0, 0.0)

        # Recalculate extrinsics (same as above)
        angle = 2 * np.pi * i / 5
        x = radius * np.cos(angle)
        y = radius * np.sin(angle)
        z = height
        camera_pos = np.array([x, y, z])
        look_at_point = np.array([0, 0, height/2])
        forward = look_at_point - camera_pos
        forward = forward / np.linalg.norm(forward)
        up = np.array([0, 0, 1])
        if abs(np.dot(forward, up)) > 0.9:
            up = np.array([0, 1, 0])
        right = np.cross(forward, up)
        right = right / np.linalg.norm(right)
        up = np.cross(right, forward)
        R = np.column_stack([right, up, -forward])
        t = camera_pos
        camera.set_extrinsics_from_matrix(R, t)

        camera_array.add_camera(camera)

    print(f"Created example calibration for {len(camera_array.get_cameras())} cameras in {directory}")

if __name__ == "__main__":
    # This allows the script to be run directly
    pass