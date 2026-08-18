#!/usr/bin/env python
# tiger_distance_calculator.py
# Detect tigers in images and calculate their distance from camera using focal length

import cv2
import torch
import numpy as np
import time
import os
from pathlib import Path
from torchvision.models import resnet50
import torchvision.transforms as T
from PIL import Image
import argparse

# ----------------------------------------------------------------------
# -------------------------- USER SETTINGS -----------------------------
# ----------------------------------------------------------------------

# Camera parameters (adjust these for your specific camera)
FOCAL_LENGTH_PIXELS = 800  # Focal length in pixels (adjust based on your camera)
# Alternative: if you know focal length in mm and sensor size:
# FOCAL_LENGTH_MM = 4.0   # Focal length in mm
# SENSOR_WIDTH_MM = 6.4   # Sensor width in mm
# IMAGE_WIDTH_PIXELS = 1280 # Image width in pixels
# Then: FOCAL_LENGTH_PIXELS = (FOCAL_LENGTH_MM * IMAGE_WIDTH_PIXELS) / SENSOR_WIDTH_MM

# Real-world tiger dimensions (adjust based on subspecies and orientation)
REAL_TIGER_HEIGHT_M = 1.0   # Average shoulder height of tiger in meters
REAL_TIGER_LENGTH_M = 2.5   # Average body length (head to tail base) in meters

# Detection thresholds
YOLO_CONFIDENCE_THRESHOLD = 0.25
SIMILARITY_THRESHOLD = 0.35  # Tiger if max cosine similarity >= this

# Paths to model files
EMBEDDING_CKPT = 'best_embedding_model.pt'
GALLERY_FILE = 'tiger_gallery_embeddings.pt'
YOLOV5_MODEL = 'yolov5s.pt'

# Input/Output
INPUT_PATH = None  # Will be set via command line argument
OUTPUT_DIR = Path('tiger_distance_results')
SAVE_RESULTS = True
SHOW_RESULTS = True

# ----------------------------------------------------------------------
# -------------------------- LOAD MODELS -------------------------------
# ----------------------------------------------------------------------

def load_models():
    print('Loading models...')

    # Set device
    global DEVICE
    if torch.cuda.is_available():
        DEVICE = torch.device('cuda')
        print(f'Using device: {DEVICE} (GPU: {torch.cuda.get_device_name(0)})')
    else:
        DEVICE = torch.device('cpu')
        print('WARNING: CUDA not available, using CPU (this will be slow)')

    # Load YOLO model
    if not os.path.exists(YOLOV5_MODEL):
        raise FileNotFoundError(f'ERROR: {YOLOV5_MODEL} not found.')
    yolo_model = YOLO(YOLOV5_MODEL)
    yolo_model.conf = YOLO_CONFIDENCE_THRESHOLD
    print('YOLO model loaded.')

    # Load embedding model
    if not os.path.exists(EMBEDDING_CKPT):
        raise FileNotFoundError(f'ERROR: {EMBEDDING_CKPT} not found.')
    emb_ckpt = torch.load(EMBEDDING_CKPT, map_location=DEVICE)
    backbone = resnet50(pretrained=False)
    bb_state = {k.replace('backbone.', ''): v
                for k, v in emb_ckpt['model_state'].items()
                if k.startswith('backbone.')}
    backbone.load_state_dict(bb_state, strict=False)
    backbone.fc = torch.nn.Identity()
    backbone.to(DEVICE).eval()
    embed_w = emb_ckpt['model_state']['embed.weight']
    embed_b = emb_ckpt['model_state']['embed.bias']
    embed = torch.nn.Linear(embed_w.shape[1], embed_w.shape[0]).to(DEVICE)
    embed.weight = torch.nn.Parameter(embed_w)
    embed.bias = torch.nn.Parameter(embed_b)
    embed.eval()
    IMG_SIZE = emb_ckpt['img_size']
    embed_transform = T.Compose([
        T.Resize((IMG_SIZE, IMG_SIZE)),
        T.ToTensor(),
        T.Normalize(mean=[0.485, 0.456, 0.406],
                    std =[0.229, 0.224, 0.225])
    ])
    print(f'Embedding model loaded (expects {IMG_SIZE}x{IMG_SIZE}).')

    # Load tiger gallery (optional but recommended)
    global gallery_norm, gallery_loaded
    if os.path.exists(GALLERY_FILE):
        gallery_data = torch.load(GALLERY_FILE, map_location='cpu')
        gallery_embs = gallery_data['embeddings']
        gallery_norm = gallery_embs / (gallery_embs.norm(dim=1, keepdim=True) + 1e-10)
        gallery_norm = gallery_norm.cpu().numpy()
        print(f'Tiger gallery loaded: {gallery_norm.shape[0]} vectors')
        gallery_loaded = True
    else:
        gallery_norm = None
        gallery_loaded = False
        print('Warning: tiger gallery not found – will show embedding norm instead of tiger/object label.')

    return yolo_model, backbone, embed, embed_transform

# ----------------------------------------------------------------------
# -------------------------- HELPER FUNCTIONS --------------------------
# ----------------------------------------------------------------------

def get_embedding(pil_img: Image.Image, backbone, embed, embed_transform) -> np.ndarray:
    """Return L2-normalized 256-D embedding for a PIL image."""
    img_t = embed_transform(pil_img).unsqueeze(0).to(DEVICE)   # [1,3,H,W]
    with torch.no_grad():
        feats = backbone(img_t)          # [1,2048]
        emb   = embed(feats)             # [1,256]
    emb = emb.squeeze(0).cpu().numpy()
    emb = emb / (np.linalg.norm(emb) + 1e-10)
    return emb

def verify_tiger(embedding: np.ndarray) -> tuple:
    """Return (is_tiger_bool, similarity_score)."""
    if gallery_norm is None:
        # No gallery → we cannot decide tiger/object; just return norm as pseudo‑score.
        return False, np.linalg.norm(embedding)
    sims = np.dot(embedding, gallery_norm.T)
    max_sim = float(np.max(sims))
    return max_sim >= SIMILARITY_THRESHOLD, max_sim

def calculate_distance(pixel_height: float, real_height: float, focal_length: float) -> float:
    """
    Calculate distance to object using pinhole camera model.

    Args:
        pixel_height: Height of object in pixels
        real_height: Real height of object in same units as desired distance
        focal_length: Focal length in pixels

    Returns:
        Distance to object in same units as real_height
    """
    if pixel_height <= 0:
        return float('inf')
    return (real_height * focal_length) / pixel_height

def process_image(image_path: str, yolo_model, backbone, embed, embed_transform):
    """Process a single image for tiger detection and distance calculation."""
    # Read image
    frame = cv2.imread(image_path)
    if frame is None:
        print(f"Error: Could not read image {image_path}")
        return None

    # Run YOLO detection
    results = yolo_model(frame, imgsz=640)
    result = results[0]
    boxes = result.boxes.data.cpu().numpy() if len(result.boxes) else np.empty((0, 6))

    detections = []

    for box in boxes:
        x1, y1, x2, y2, conf, cls = box
        x1, y1, x2, y2 = map(int, (x1, y1, x2, y2))
        h, w = frame.shape[:2]
        x1, y1 = max(0, x1), max(0, y1)
        x2, y2 = min(w, x2), min(h, y2)
        if x2 <= x1 or y2 <= y1:
            continue

        # Crop and convert to PIL
        crop = frame[y1:y2, x1:x2]
        if crop.size == 0:
            continue
        try:
            pil_crop = Image.fromarray(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB))
        except Exception:
            continue

        # Get embedding
        emb = get_embedding(pil_crop, backbone, embed, embed_transform)
        # Compute max cosine similarity to any tiger in gallery
        is_tiger, similarity = verify_tiger(emb)

        if is_tiger:
            # Calculate distance using height of bounding box
            pixel_height = y2 - y1
            distance_meters = calculate_distance(
                pixel_height=pixel_height,
                real_height=REAL_TIGER_HEIGHT_M,
                focal_length=FOCAL_LENGTH_PIXELS
            )

            # Also calculate using width if preferred
            pixel_width = x2 - x1
            distance_meters_width = calculate_distance(
                pixel_width=pixel_width,
                real_height=REAL_TIGER_LENGTH_M,  # Using length for width calculation
                focal_length=FOCAL_LENGTH_PIXELS
            )

            detections.append({
                'bbox': (x1, y1, x2, y2),
                'confidence': float(conf),
                'similarity': float(similarity),
                'distance_meters': distance_meters,
                'distance_meters_width': distance_meters_width,
                'pixel_height': pixel_height,
                'pixel_width': pixel_width
            })

    return frame, detections

def draw_detections(frame, detections):
    """Draw bounding boxes and distance information on frame."""
    for det in detections:
        x1, y1, x2, y2 = det['bbox']
        conf = det['confidence']
        similarity = det['similarity']
        distance = det['distance_meters']

        # Choose color based on confidence
        color = (0, int(255 * conf), 0)  # Green based on confidence

        # Draw bounding box
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

        # Prepare label text
        label = f'Tiger {similarity:.2f} | {distance:.1f}m'

        # Draw label background
        (label_width, label_height), baseline = cv2.getTextSize(
            label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2
        )
        cv2.rectangle(
            frame,
            (x1, y1 - label_height - baseline - 5),
            (x1 + label_width, y1 - 5),
            color,
            -1
        )

        # Draw label text
        cv2.putText(
            frame,
            label,
            (x1, y1 - baseline - 5),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2
        )

    return frame

def main():
    parser = argparse.ArgumentParser(description='Detect tigers in images and calculate distance')
    parser.add_argument('input', help='Path to image file or directory of images')
    parser.add_argument('--focal-length', type=float, default=800,
                        help='Focal length in pixels (default: 800)')
    parser.add_argument('--real-height', type=float, default=1.0,
                        help='Real tiger height in meters (default: 1.0)')
    parser.add_argument('--no-save', action='store_true', help='Do not save results')
    parser.add_argument('--no-show', action='store_true', help='Do not show results')
    parser.add_argument('--output-dir', type=str, default='tiger_distance_results',
                        help='Output directory for results')

    args = parser.parse_args()

    # Update global settings based on arguments
    global FOCAL_LENGTH_PIXELS, REAL_TIGER_HEIGHT_M, SAVE_RESULTS, SHOW_RESULTS, OUTPUT_DIR
    FOCAL_LENGTH_PIXELS = args.focal_length
    REAL_TIGER_HEIGHT_M = args.real_height
    SAVE_RESULTS = not args.no_save
    SHOW_RESULTS = not args.no_show
    OUTPUT_DIR = Path(args.output_dir)

    if SAVE_RESULTS:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Load models
    try:
        yolo_model, backbone, embed, embed_transform = load_models()
    except Exception as e:
        print(f"Error loading models: {e}")
        return

    # Process input
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Error: Input path {input_path} does not exist")
        return

    # Get list of image files to process
    image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.webp'}
    if input_path.is_file():
        if input_path.suffix.lower() in image_extensions:
            image_files = [input_path]
        else:
            print(f"Error: {input_path} is not a supported image file")
            return
    else:
        image_files = [
            f for f in input_path.rglob('*')
            if f.suffix.lower() in image_extensions and f.is_file()
        ]
        if not image_files:
            print(f"Error: No image files found in {input_path}")
            return

    print(f"Processing {len(image_files)} image(s)...")

    # Process each image
    for img_path in image_files:
        print(f"Processing: {img_path.name}")
        frame, detections = process_image(str(img_path), yolo_model, backbone, embed, embed_transform)

        if frame is None:
            continue

        # Draw detections
        if detections:
            frame = draw_detections(frame, detections)
            print(f"  Found {len(detections)} tiger(s)")
            for i, det in enumerate(detections):
                print(f"    Tiger {i+1}: {det['distance_meters']:.2f}m away "
                      f"(confidence: {det['confidence']:.2f}, similarity: {det['similarity']:.2f})")
        else:
            print(f"  No tigers detected")

        # Save result
        if SAVE_RESULTS:
            output_path = OUTPUT_DIR / f"result_{img_path.name}"
            cv2.imwrite(str(output_path), frame)
            print(f"  Saved result to: {output_path}")

        # Show result
        if SHOW_RESULTS:
            cv2.imshow('Tiger Detection with Distance', frame)
            print("  Press any key to continue to next image...")
            cv2.waitKey(0)

    if SHOW_RESULTS:
        cv2.destroyAllWindows()

    print("Processing complete!")

if __name__ == '__main__':
    from ultralytics import YOLO  # Import here to avoid issues if not installed
    main()