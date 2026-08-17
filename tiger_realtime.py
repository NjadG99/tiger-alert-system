#!/usr/bin/env python
# tiger_realtime.py
# Real‑time tiger detection using a webcam, YOLOv5 (via ultralytics), and your embedding model.
# Uses similarity to a tiger gallery (nearest neighbor) to decide tiger vs other.

import cv2
import torch
import numpy as np
import time
import os
from pathlib import Path
from torchvision.models import resnet50
import torchvision.transforms as T
from PIL import Image

# ----------------------------------------------------------------------
# -------------------------- USER SETTINGS -----------------------------
# ----------------------------------------------------------------------
WEBCAM_INDEX = 0                     # 0 = default webcam; change if you have multiple
DEVICE = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
SIMILARITY_THRESHOLD = 0.35          # Max cosine similarity to any tiger in gallery => tiger detected
# NOTE: Adjusted based on analysis of test set; tune as needed for your conditions.
SAVE_DIR = Path('D:/sherr radar/tiger_screenshots')
SAVE_DIR.mkdir(parents=True, exist_ok=True)

# Paths to your model files (adjust if you placed them elsewhere)
EMBEDDING_CKPT   = 'best_embedding_model.pt'          # in the script's working dir
PROTOTYPE_NPY    = 'tiger_prototype.npy'              # generated earlier (optional)
GALLERY_FILE     = 'tiger_gallery_embeddings.pt'      # precomputed tiger gallery embeddings
YOLOV5_MODEL     = 'yolov5s.pt'                       # local YOLOv5 weights file
# ----------------------------------------------------------------------


# ----------------------------------------------------------------------
# ------------------------ LOAD EMBEDDING MODEL ------------------------
# ----------------------------------------------------------------------
print(f'Loading embedding model from {EMBEDDING_CKPT} ...')
ckpt = torch.load(EMBEDDING_CKPT, map_location=DEVICE)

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
print(f'Loading tiger gallery from {GALLERY_FILE} ...')
gallery_data = torch.load(GALLERY_FILE, map_location='cpu')
gallery_embeddings = gallery_data['embeddings']          # tensor [N,256]
gallery_labels = gallery_data['labels']                  # list of strings
# Normalize gallery embeddings
gallery_embeddings_norm = gallery_embeddings / (gallery_embeddings.norm(dim=1, keepdim=True) + 1e-10)
gallery_embeddings_norm = gallery_embeddings_norm.cpu().numpy()
print(f'Gallery loaded: {gallery_embeddings_norm.shape[0]} tiger embeddings')

# ----------------------------------------------------------------------
# ------------------------ LOAD YOLOv5 DETECTOR (ultralytics) -------------
# ----------------------------------------------------------------------
print(f'Loading YOLOv5 model from {YOLOV5_MODEL} ...')
from ultralytics import YOLO
yolo = YOLO(YOLOV5_MODEL)   # loads the model
yolo.conf = 0.25          # confidence threshold
yolo.iou  = 0.45          # NMS IoU threshold
# The model will automatically be on the best device (CUDA if available)
# ----------------------------------------------------------------------

# ----------------------------------------------------------------------
# -------------------------- WEBCAM LOOP -------------------------------
# ----------------------------------------------------------------------
cap = cv2.VideoCapture(WEBCAM_INDEX)
if not cap.isOpened():
    raise RuntimeError(f'Cannot open webcam index {WEBCAM_INDEX}')

print(f'Webcam opened (index {WEBCAM_INDEX}), starting capture loop...')
print('=== Press "q" to quit ===')
frame_count = 0
while True:
    ret, frame = cap.read()
    if not ret:
        print('Warning: empty frame received')
        break

    frame_count += 1
    # Run YOLOv5 on the frame (returns a Results object)
    results = yolo(frame, imgsz=640)   # resize internal to 640 for speed
    # results is a list of Results objects (one per image); we have one image
    result = results[0]
    # Boxes: tensor of shape (n, 6) -> x1, y1, x2, y2, confidence, class
    boxes = result.boxes.data.cpu().numpy() if len(result.boxes) else np.empty((0, 6))

    tiger_found_this_frame = False

    for box in boxes:
        x1, y1, x2, y2, conf, cls = box
        x1, y1, x2, y2 = map(int, (x1, y1, x2, y2))
        # Guard against out‑of‑bounds (should already be within image)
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
            tiger_found_this_frame = True
            label = f'Tiger {similarity:.2f}'
            color = (0, 255, 0)   # green
        else:
            label = f'Object {similarity:.2f}'
            color = (0, 0, 255)   # blue

        # Draw box and label
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        cv2.putText(frame, label, (x1, y1 - 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

    # If we detected a tiger in this frame, save a screenshot
    if tiger_found_this_frame:
        timestamp = time.strftime('%Y%m%d_%H%M%S')
        filename = SAVE_DIR / f'tiger_{timestamp}_{frame_count:06d}.jpg'
        cv2.imwrite(str(filename), frame)
        print(f'[{timestamp}] Tiger detected → saved {filename.name}')

    # Show the frame
    cv2.imshow('Tiger Detector (press q to quit)', frame)

    # Exit on 'q'
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# ----------------------------------------------------------------------
# -------------------------- CLEANUP -----------------------------------
# ----------------------------------------------------------------------
cap.release()
cv2.destroyAllWindows()
print('Done.')