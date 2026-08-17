#!/usr/bin/env python
# combined_tiger_detection.py
# Combined script for live tiger detection using YOLO and embedding model
# Steps:
#   1. Capture live video (webcam or file)
#   2. Use YOLO to detect objects (hopefully tigers)
#   3. For each detection, crop the image
#   4. Pass cropped image through embedding model to get feature vector
#   5. Compare embedding to tiger gallery to verify if it's a tiger
#   6. Display results with bounding boxes and labels

import cv2
import torch
import numpy as np
from pathlib import Path
from torchvision.models import resnet50
import torchvision.transforms as T
from PIL import Image
import time
import sys
import os

# ----------------------------------------------------------------------
# -------------------------- CONFIGURATION -----------------------------
# ----------------------------------------------------------------------
# YOLO model for detection (tiger-specific YOLO model from test_yolo (1).py)
YOLO_MODEL_PATH = "best.pt"  # Change as needed

# Embedding model for feature extraction
EMBEDDING_MODEL_PATH = "best_embedding_model.pt"  # From SHER RADAR project

# Tiger gallery for verification (optional but recommended)
GALLERY_PATH = "tiger_gallery_embeddings.pt"  # From SHER RADAR project

# Similarity threshold for tiger verification (from tiger_realtime.py)
# NOTE: Based on analysis of test set, a threshold of ~0.30-0.40 may be more appropriate
# for this embedding/gallery pair. Adjust as needed based on your results.
SIMILARITY_THRESHOLD = 0.35

# Video source: 0 for default webcam, or path to video file
VIDEO_SOURCE = 0

# Confidence threshold for YOLO detections
YOLO_CONFIDENCE_THRESHOLD = 0.25

# Whether to display the video stream
DISPLAY_VIDEO = True

# ----------------------------------------------------------------------
# -------------------------- LOAD MODELS -------------------------------
# ----------------------------------------------------------------------
print("Loading models...")

# Check if CUDA is available
DEVICE = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
print(f"Using device: {DEVICE}")

# Load YOLO model
if not os.path.exists(YOLO_MODEL_PATH):
    print(f"ERROR: YOLO model not found at {YOLO_MODEL_PATH}")
    print("Please check the path or provide a valid YOLO model.")
    sys.exit(1)

try:
    yolo_model = torch.hub.load('ultralytics/yolov5', 'custom', path=YOLO_MODEL_PATH, force_reload=False)
    # Alternatively, using the newer ultralytics YOLO class (if using ultralytics>=8.0)
    # from ultralytics import YOLO
    # yolo_model = YOLO(YOLO_MODEL_PATH)
    # We'll use the hubload method for compatibility with the existing YOLOv5 structure
    # But note: the test_yolo (1).py uses ultralytics YOLO class, so let's use that for consistency.
except Exception as e:
    print(f"Error loading YOLO model via torch.hub: {e}")
    print("Trying to load with ultralytics YOLO class...")
    try:
        from ultralytics import YOLO
        yolo_model = YOLO(YOLO_MODEL_PATH)
    except Exception as e2:
        print(f"Error loading YOLO model: {e2}")
        sys.exit(1)

print(f"YOLO model loaded from {YOLO_MODEL_PATH}")

# Load embedding model
if not os.path.exists(EMBEDDING_MODEL_PATH):
    print(f"ERROR: Embedding model not found at {EMBEDDING_MODEL_PATH}")
    print("Please check the path or provide a valid embedding model.")
    sys.exit(1)

try:
    embedding_ckpt = torch.load(EMBEDDING_MODEL_PATH, map_location=DEVICE)

    # Build ResNet50 backbone
    backbone = resnet50(pretrained=False)
    # Strip the 'backbone.' prefix
    bb_state = {k.replace('backbone.', ''): v
                for k, v in embedding_ckpt['model_state'].items()
                if k.startswith('backbone.')}
    backbone.load_state_dict(bb_state, strict=False)
    # Replace fc with Identity to get penultimate features
    backbone.fc = torch.nn.Identity()
    backbone.to(DEVICE).eval()

    # Embedding projection layer
    embed_w = embedding_ckpt['model_state']['embed.weight']
    embed_b = embedding_ckpt['model_state']['embed.bias']
    embed = torch.nn.Linear(embed_w.shape[1], embed_w.shape[0]).to(DEVICE)
    embed.weight = torch.nn.Parameter(embed_w)
    embed.bias = torch.nn.Parameter(embed_b)
    embed.eval()

    # Get expected image size from checkpoint
    IMG_SIZE = embedding_ckpt['img_size']
    print(f"Embedding model loaded. Expected image size: {IMG_SIZE}x{IMG_SIZE}")

except Exception as e:
    print(f"Error loading embedding model: {e}")
    sys.exit(1)

# Load tiger gallery (for verification)
gallery_embeddings = None
gallery_labels = None
if os.path.exists(GALLERY_PATH):
    try:
        gallery_data = torch.load(GALLERY_PATH, map_location='cpu')
        gallery_embeddings = gallery_data['embeddings']  # tensor [N,256]
        gallery_labels = gallery_data['labels']          # list of strings
        # Normalize gallery embeddings
        gallery_embeddings_norm = gallery_embeddings / (gallery_embeddings.norm(dim=1, keepdim=True) + 1e-10)
        gallery_embeddings_norm = gallery_embeddings_norm.cpu().numpy()
        print(f"Tiger gallery loaded: {gallery_embeddings_norm.shape[0]} tiger embeddings")
    except Exception as e:
        print(f"Warning: Could not load tiger gallery: {e}")
        print("Proceeding without gallery verification (will show raw embedding norm)")
else:
    print(f"Warning: Tiger gallery not found at {GALLERY_PATH}")
    print("Proceeding without gallery verification (will show raw embedding norm)")

# Preprocessing transform for embedding model
embedding_transform = T.Compose([
    T.Resize((IMG_SIZE, IMG_SIZE)),
    T.ToTensor(),
    T.Normalize(mean=[0.485, 0.456, 0.406],
                std =[0.229, 0.224, 0.225])
])

# ----------------------------------------------------------------------
# -------------------------- HELPER FUNCTIONS --------------------------
# ----------------------------------------------------------------------
def get_embedding(pil_img: Image.Image) -> np.ndarray:
    """Return L2‑normalized 256‑D embedding for a PIL image."""
    img_t = embedding_transform(pil_img).unsqueeze(0).to(DEVICE)   # [1,3,H,W]
    with torch.no_grad():
        feats = backbone(img_t)          # [1,2048]
        emb   = embed(feats)             # [1,256]
    emb = emb.squeeze(0).cpu().numpy()
    emb = emb / (np.linalg.norm(emb) + 1e-10)
    return emb

def verify_tiger(embedding: np.ndarray) -> tuple[bool, float]:
    """
    Verify if an embedding corresponds to a tiger by comparing to tiger gallery.

    Returns:
        (is_tiger: bool, max_similarity: float)
    """
    if gallery_embeddings_norm is None:
        # If no gallery, we can't verify - return False and norm as pseudo-score
        return False, np.linalg.norm(embedding)

    # Compute cosine similarity to all gallery embeddings
    similarities = np.dot(embedding, gallery_embeddings_norm.T)
    max_similarity = float(np.max(similarities))
    is_tiger = max_similarity >= SIMILARITY_THRESHOLD
    return is_tiger, max_similarity

# ----------------------------------------------------------------------
# -------------------------- MAIN LOOP ---------------------------------
# ----------------------------------------------------------------------
print("\nStarting combined tiger detection...")
print("Press 'q' to quit, 's' to save screenshot")

# Open video capture
cap = cv2.VideoCapture(VIDEO_SOURCE)
if not cap.isOpened():
    print(f"ERROR: Could not open video source {VIDEO_SOURCE}")
    sys.exit(1)

# Get video properties for display
frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
fps = cap.get(cv2.CAP_PROP_FPS)
print(f"Video source: {VIDEO_SOURCE} ({frame_width}x{frame_height} @ {fps:.1f} FPS)")

frame_count = 0
start_time = time.time()

try:
    while True:
        ret, frame = cap.read()
        if not ret:
            print("Warning: Empty frame received")
            break

        frame_count += 1

        # Run YOLO detection on the frame
        # Using ultralytics YOLO class (consistent with test_yolo (1).py)
        results = yolo_model(frame, conf=YOLO_CONFIDENCE_THRESHOLD)[0]

        # Process detections
        detections = results.boxes.data.cpu().numpy() if len(results.boxes) else np.empty((0, 6))

        tiger_count = 0
        object_count = 0

        for box in detections:
            x1, y1, x2, y2, conf, cls = box
            x1, y1, x2, y2 = map(int, (x1, y1, x2, y2))

            # Guard against out-of-bounds
            h, w = frame.shape[:2]
            x1, y1 = max(0, x1), max(0, y1)
            x2, y2 = min(w, x2), min(h, y2)
            if x2 <= x1 or y2 <= y1:
                continue

            # Crop the detection
            crop = frame[y1:y2, x1:x2]
            if crop.size == 0:
                continue

            # Convert crop to PIL Image for embedding model
            try:
                pil_crop = Image.fromarray(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB))
            except Exception as e:
                print(f"Error converting crop to PIL: {e}")
                continue

            # Get embedding
            embedding = get_embedding(pil_crop)

            # Verify if it's a tiger (if gallery is available)
            if gallery_embeddings_norm is not None:
                is_tiger, similarity = verify_tiger(embedding)
                tiger_count += 1 if is_tiger else 0
                object_count += 1 if not is_tiger else 0

                # Set color and label based on verification
                if is_tiger:
                    label = f'Tiger {similarity:.2f}'
                    color = (0, 255, 0)   # Green
                else:
                    label = f'Object {similarity:.2f}'
                    color = (0, 0, 255)   # Red
            else:
                # Without gallery, we can't verify - just show embedding norm
                embedding_norm = np.linalg.norm(embedding)
                label = f'EmbNorm {embedding_norm:.2f}'
                color = (255, 255, 0)   # Yellow
                object_count += 1  # Treat as object since we can't verify

            # Draw bounding box and label
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            # Label background
            label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)[0]
            cv2.rectangle(frame,
                        (x1, y1 - label_size[1] - 10),
                        (x1 + label_size[0], y1),
                        color, -1)
            cv2.putText(frame, label, (x1, y1 - 8),
                      cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        # Calculate and display FPS
        elapsed_time = time.time() - start_time
        current_fps = frame_count / elapsed_time if elapsed_time > 0 else 0

        # Info panel
        info_text = f"Frame: {frame_count} | FPS: {current_fps:.1f} | Tigers: {tiger_count} | Objects: {object_count}"
        cv2.putText(frame, info_text, (10, 30),
                  cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

        # Display the frame
        if DISPLAY_VIDEO:
            cv2.imshow('Combined Tiger Detection (YOLO + Embedding)', frame)

        # Handle keyboard input
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('s'):
            # Save screenshot
            timestamp = time.strftime('%Y%m%d_%H%M%S')
            filename = f'tiger_detection_screenshot_{timestamp}_{frame_count:06d}.jpg'
            cv2.imwrite(filename, frame)
            print(f"[{timestamp}] Screenshot saved → {filename}")

except KeyboardInterrupt:
    print("\nInterrupted by user")
finally:
    # Cleanup
    cap.release()
    cv2.destroyAllWindows()
    print('\nDone.')
    print(f"Processed {frame_count} frames in {elapsed_time:.2f} seconds (avg FPS: {frame_count/elapsed_time:.1f})")

# ----------------------------------------------------------------------
# -------------------------- USAGE INSTRUCTIONS ------------------------
# ----------------------------------------------------------------------
# To run this script:
#   python combined_tiger_detection.py
#
# To customize, edit the configuration section at the top:
#   - YOLO_MODEL_PATH: path to your YOLO model (default: best.pt)
#   - EMBEDDING_MODEL_PATH: path to embedding model (default: best_embedding_model.pt)
#   - GALLERY_PATH: path to tiger gallery (default: tiger_gallery_embeddings.pt)
#   - VIDEO_SOURCE: 0 for webcam, or path to video file
#   - YOLO_CONFIDENCE_THRESHOLD: confidence threshold for YOLO detections
#   - SIMILARITY_THRESHOLD: threshold for tiger verification (0.55 default)
#
# Dependencies:
#   - torch, torchvision, opencv-python, ultralytics, numpy, pillow
#   - The YOLO model should be compatible with ultralytics YOLO class
#   - The embedding model should be the ResNet50 + projection layer from SHER RADAR
#
# Notes:
#   - If tiger gallery is not found, the script will show embedding norms instead of tiger/object labels.
#   - For best results, use a YOLO model trained to detect tigers (like the best.pt from test_yolo (1).py).
#   - The embedding model expects images of a specific size (read from the model checkpoint).
# ----------------------------------------------------------------------