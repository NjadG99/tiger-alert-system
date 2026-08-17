import os
import sys
import shutil
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F
from PIL import Image
from torchvision import transforms, models

# ============================================================
# CONFIG (Using Relative Paths for Portability)
# ============================================================

DEFAULT_MODEL = r"D:\sherr radar\best_embedding_model.pt"
DEFAULT_GALLERY_FILE = r"D:\sherr radar\tiger_gallery_embeddings.pt"
OUTPUT_DIR = r"D:\sherr radar\sample_output"

# ============================================================
# MODEL ARCHITECTURE
# ============================================================

class EmbeddingNet(nn.Module):
    def __init__(self, backbone_name="resnet18", embedding_dim=256):
        super().__init__()
        if backbone_name == "resnet18":
            backbone = models.resnet18(weights=None)
            feat_dim = backbone.fc.in_features
        elif backbone_name == "resnet50":
            backbone = models.resnet50(weights=None)
            feat_dim = backbone.fc.in_features
        else:
            raise ValueError(f"Unsupported backbone: {backbone_name}")

        backbone.fc = nn.Identity()
        self.backbone = backbone
        self.embed = nn.Linear(feat_dim, embedding_dim)

    def forward(self, x):
        feat = self.backbone(x)
        emb = self.embed(feat)
        return emb

# ============================================================
# LOAD TRAINED MODEL
# ============================================================

def load_model(model_path):
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"\nLoading model from: {model_path}")

    checkpoint = torch.load(model_path, map_location=device, weights_only=False)
    backbone = checkpoint["backbone"]
    embedding_dim = checkpoint["embedding_dim"]
    img_size = checkpoint["img_size"]

    print(f"Backbone      : {backbone}")
    print(f"Embedding dim : {embedding_dim}")
    print(f"Image size    : {img_size}")

    model = EmbeddingNet(backbone_name=backbone, embedding_dim=embedding_dim)
    model.load_state_dict(checkpoint["model_state"])
    model = model.to(device)
    model.eval()

    return model, device, img_size

# ============================================================
# IMAGE PREPROCESSING
# ============================================================

def create_transform(img_size):
    return transforms.Compose([
        transforms.Resize((img_size, img_size)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])

# ============================================================
# CREATE EMBEDDING
# ============================================================

def get_embedding(model, image_path, transform, device):
    image = Image.open(image_path).convert("RGB")
    image = transform(image)
    image = image.unsqueeze(0).to(device)

    with torch.no_grad():
        embedding = model(image)
        embedding = F.normalize(embedding, p=2, dim=1)

    return embedding.squeeze(0).cpu()

# ============================================================
# PREDICT TIGER
# ============================================================

def predict_tiger(model, image_path, gallery_embeddings, gallery_labels, transform, device):
    query_embedding = get_embedding(model, image_path, transform, device)

    # Cosine similarity
    similarities = torch.matmul(gallery_embeddings, query_embedding)

    best_index = torch.argmax(similarities).item()
    best_similarity = similarities[best_index].item()
    predicted_tiger = gallery_labels[best_index]

    tiger_scores = {}
    for label, score in zip(gallery_labels, similarities.tolist()):
        if label not in tiger_scores or score > tiger_scores[label]:
            tiger_scores[label] = score

    ranked = sorted(tiger_scores.items(), key=lambda x: x[1], reverse=True)
    return predicted_tiger, best_similarity, ranked

# ============================================================
# MAIN
# ============================================================

def main():
    print("=" * 60)
    print("           SHER RADAR - TIGER RE-ID (DEPLOYMENT BUILD)")
    print("=" * 60)

    if len(sys.argv) >= 2:
        image_path = sys.argv[1]
    else:
        image_path = input("\nEnter path of input image:\n> ").strip().strip('"')

    image_path = os.path.abspath(image_path)

    if not os.path.isfile(image_path):
        print(f"\nERROR: Input image does not exist: {image_path}")
        return
    if not os.path.isfile(DEFAULT_MODEL):
        print(f"\nERROR: Model missing. Please ensure '{DEFAULT_MODEL}' is in this folder.")
        return
    if not os.path.isfile(DEFAULT_GALLERY_FILE):
        print(f"\nERROR: Gallery missing. Please ensure '{DEFAULT_GALLERY_FILE}' is in this folder.")
        return

    # Load Model
    model, device, img_size = load_model(DEFAULT_MODEL)
    print(f"Device        : {device}")
    transform = create_transform(img_size)

    # Load Pre-computed Gallery
    print("\nLoading pre-computed tiger gallery...")
    gallery_data = torch.load(DEFAULT_GALLERY_FILE, map_location="cpu", weights_only=False)
    gallery_embeddings = gallery_data["embeddings"]
    gallery_labels = gallery_data["labels"]
    print("Gallery loaded instantly!")

    # Prediction
    print("\nAnalyzing input image...")
    tiger_id, similarity, ranked = predict_tiger(
        model, image_path, gallery_embeddings, gallery_labels, transform, device
    )

    # Result Output
    print("\n" + "=" * 60)
    print("RESULT")
    print("=" * 60)
    print(f"Input image   : {Path(image_path).name}")
    print(f"Predicted     : {tiger_id}")
    print(f"Similarity    : {similarity:.4f}")
    print(f"Similarity %  : {similarity * 100:.2f}%")

    print("\nTop matches:")
    for i, (label, score) in enumerate(ranked[:5], start=1):
        print(f"{i}. {label:<20} {score:.4f}")

    # Save Output
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    similarity_percent = max(0, min(100, similarity * 100))
    output_name = f"TIGER_{tiger_id}_SIM_{similarity_percent:.1f}{Path(image_path).suffix}"
    output_path = Path(OUTPUT_DIR) / output_name
    shutil.copy2(Path(image_path), output_path)

    print("\nOutput saved:")
    print(output_path)
    print("\nDone.")

if __name__ == "__main__":
    main()