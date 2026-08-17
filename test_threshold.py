#!/usr/bin/env python
# Quick test to verify tiger detection with adjusted threshold
import cv2
import torch
import numpy as np
from pathlib import Path
from ultralytics import YOLO
from torchvision.models import resnet50
import torchvision.transforms as T
from PIL import Image
import os

# Load YOLO model
yolo = YOLO('best.pt')
# Load embedding model
ckpt = torch.load('best_embedding_model.pt', map_location='cpu')
backbone = resnet50(pretrained=False)
bb_state = {k.replace('backbone.', ''): v for k, v in ckpt['model_state'].items() if k.startswith('backbone.')}
backbone.load_state_dict(bb_state, strict=False)
backbone.fc = torch.nn.Identity()
backbone.eval()
embed_w = ckpt['model_state']['embed.weight']
embed_b = ckpt['model_state']['embed.bias']
embed = torch.nn.Linear(embed_w.shape[1], embed_w.shape[0])
embed.weight = torch.nn.Parameter(embed_w)
embed.bias = torch.nn.Parameter(embed_b)
embed.eval()
IMG_SIZE = ckpt['img_size']
transform = T.Compose([
    T.Resize((IMG_SIZE, IMG_SIZE)),
    T.ToTensor(),
    T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
])
def get_embedding(pil_img):
    img_t = transform(pil_img).unsqueeze(0)
    with torch.no_grad():
        feats = backbone(img_t)
        emb = embed(feats)
    emb = emb.squeeze(0).cpu().numpy()
    emb = emb / (np.linalg.norm(emb) + 1e-10)
    return emb
# Load gallery
gallery_data = torch.load('tiger_gallery_embeddings.pt', map_location='cpu')
gallery_embs = gallery_data['embeddings']
gallery_norm = gallery_embs / (gallery_embs.norm(dim=1, keepdim=True) + 1e-10)
gallery_norm = gallery_norm.numpy()
SIMILARITY_THRESHOLD = 0.40  # adjusted threshold
# Test on an image known to have tiger
img_path = 'test/000005.jpg'
img = cv2.imread(img_path)
results = yolo(img, conf=0.25)[0]
boxes = results.boxes.data.cpu().numpy() if len(results.boxes) else np.empty((0,6))
print(f'Found {len(boxes)} detections')
for box in boxes:
    x1,y1,x2,y2,conf,cls = box
    x1,y1,x2,y2 = map(int, (x1,y1,x2,y2))
    h,w = img.shape[:2]
    x1,y1 = max(0,x1), max(0,y1)
    x2,y2 = min(w,x2), min(h,y2)
    if x2<=x1 or y2<=y1: continue
    crop = img[y1:y2, x1:x2]
    pil = Image.fromarray(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB))
    emb = get_embedding(pil)
    similarity = np.max(np.dot(emb, gallery_norm.T))
    print(f'Similarity: {similarity:.4f}, threshold: {SIMILARITY_THRESHOLD}, tiger? {similarity >= SIMILARITY_THRESHOLD}')
    # Also show raw embedding norm
    print(f'Embedding norm: {np.linalg.norm(emb):.4f}')