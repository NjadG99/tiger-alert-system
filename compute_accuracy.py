import torch
import torchvision.transforms as T
from torchvision.models import resnet50
from PIL import Image
import os
import numpy as np
import json

# Load checkpoint
ckpt_path = 'best_embedding_model.pt'
ckpt = torch.load(ckpt_path, map_location='cpu')
backbone = resnet50(pretrained=False)
backbone_state = {k.replace('backbone.', ''): v for k, v in ckpt['model_state'].items() if k.startswith('backbone.')}
backbone.load_state_dict(backbone_state, strict=False)
backbone.fc = torch.nn.Identity()
embed_weight = ckpt['model_state']['embed.weight']
embed_bias = ckpt['model_state']['embed.bias']
embed = torch.nn.Linear(embed_weight.shape[1], embed_weight.shape[0])
embed.weight = torch.nn.Parameter(embed_weight)
embed.bias = torch.nn.Parameter(embed_bias)

class TigerEmbeddingModel(torch.nn.Module):
    def __init__(self, backbone, embed):
        super().__init__()
        self.backbone = backbone
        self.embed = embed
    def forward(self, x):
        feats = self.backbone(x)
        emb = self.embed(feats)
        return emb

model = TigerEmbeddingModel(backbone, embed)
model.eval()

img_size = ckpt['img_size']
transform = T.Compose([
    T.Resize((img_size, img_size)),
    T.ToTensor(),
    T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
])

test_dir = 'D:/sherr radar/test'
# Load JSON labels
json_path = 'D:/sherr radar/reid_keypoints_test.json'
with open(json_path, 'r') as f:
    label_data = json.load(f)
# Map filename to label (first element)
filename_to_label = {}
for fname, lst in label_data.items():
    filename_to_label[fname] = int(lst[0])  # first element as label

# Get list of image files in test dir
image_files = [f for f in os.listdir(test_dir) if f.lower().endswith('.jpg')]
print(f'Found {len(image_files)} images in test dir')
print(f'Label mapping has {len(filename_to_label)} entries')

# Ensure all images have label
missing = [f for f in image_files if f not in filename_to_label]
if missing:
    print(f'Warning: {len(missing)} images missing label; first few: {missing[:5]}')
    # We'll skip those
    image_files = [f for f in image_files if f in filename_to_label]

print(f'Using {len(image_files)} images with labels')

# Compute embeddings
embeddings = []
labels = []
for fname in image_files:
    path = os.path.join(test_dir, fname)
    img = Image.open(path).convert('RGB')
    img_t = transform(img).unsqueeze(0)
    with torch.no_grad():
        emb = model(img_t)  # [1,256]
        emb_np = emb.squeeze(0).cpu().numpy()
    embeddings.append(emb_np)
    labels.append(filename_to_label[fname])

embeddings = np.stack(embeddings)  # [N,256]
labels = np.array(labels)
print(f'Embeddings shape: {embeddings.shape}')
print(f'Labels shape: {labels.shape}')
print(f'Number of unique labels: {len(np.unique(labels))}')

# Compute centroids per label
unique_labels = np.unique(labels)
centroids = []
for lbl in unique_labels:
    mask = (labels == lbl)
    centroid = embeddings[mask].mean(axis=0)
    centroids.append(centroid)
centroids = np.stack(centroids)  # [num_labels, 256]
print(f'Centroids shape: {centroids.shape}')

# Predict label by nearest centroid (Euclidean distance)
# Compute distance matrix [N, num_labels]
dist = np.linalg.norm(embeddings[:, np.newaxis, :] - centroids[np.newaxis, :, :], axis=2)
pred_idx = np.argmin(dist, axis=1)
pred_labels = unique_labels[pred_idx]

# Accuracy
accuracy = (pred_labels == labels).mean()
print(f'Accuracy: {accuracy:.4f} ({accuracy*100:.2f}%)')

# Also compute top-1 accuracy using cosine similarity maybe
# Normalize embeddings and centroids
emb_norm = embeddings / np.linalg.norm(embeddings, axis=1, keepdims=True)
cent_norm = centroids / np.linalg.norm(centroids, axis=1, keepdims=True)
cos_sim = np.dot(emb_norm, cent_norm.T)  # [N, num_labels]
pred_idx_cos = np.argmax(cos_sim, axis=1)
pred_labels_cos = unique_labels[pred_idx_cos]
accuracy_cos = (pred_labels_cos == labels).mean()
print(f'Cosine similarity accuracy: {accuracy_cos:.4f} ({accuracy_cos*100:.2f}%)')

# Save results
np.savez('test_pred_results.npz', embeddings=embeddings, true_labels=labels,
         pred_labels=pred_labels, pred_labels_cos=pred_labels_cos,
         centroids=centroids, unique_labels=unique_labels)
print('Saved results to test_pred_results.npz')