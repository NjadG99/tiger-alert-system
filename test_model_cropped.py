import torch
import torchvision.transforms as T
from torchvision.models import resnet50
from PIL import Image
import os
import numpy as np

print('Loading model...')
ckpt = torch.load('best_embedding_model.pt', map_location='cpu')
backbone = resnet50(pretrained=False)
# Strip 'backbone.' prefix and load
backbone_state = {k.replace('backbone.', ''): v for k, v in ckpt['model_state'].items() if k.startswith('backbone.')}
backbone.load_state_dict(backbone_state, strict=False)
# Replace fc with Identity to get features before classification
backbone.fc = torch.nn.Identity()
# Embedding layer
embed_weight = ckpt['model_state']['embed.weight']
embed_bias = ckpt['model_state']['embed.bias']
embed = torch.nn.Linear(embed_weight.shape[1], embed_weight.shape[0])  # in_features, out_features
embed.weight = torch.nn.Parameter(embed_weight)
embed.bias = torch.nn.Parameter(embed_bias)

class TigerEmbeddingModel(torch.nn.Module):
    def __init__(self, backbone, embed):
        super().__init__()
        self.backbone = backbone
        self.embed = embed
    def forward(self, x):
        feats = self.backbone(x)
        return self.embed(feats)

model = TigerEmbeddingModel(backbone, embed)
model.eval()
print('Model loaded.')

# Preprocessing
img_size = ckpt['img_size']
transform = T.Compose([
    T.Resize((img_size, img_size)),
    T.ToTensor(),
    T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
])

# Folder with cropped images
cropped_dir = 'D:/sherr radar/test_cropped_v2'
if not os.path.isdir(cropped_dir):
    raise RuntimeError(f'Cropped directory not found: {cropped_dir}')

img_files = [f for f in os.listdir(cropped_dir) if f.lower().endswith('.jpg')]
if not img_files:
    raise RuntimeError(f'No JPG images found in {cropped_dir}')
print(f'Found {len(img_files)} cropped images.')

embeddings = []
names = []
for fname in img_files:
    path = os.path.join(cropped_dir, fname)
    try:
        img = Image.open(path).convert('RGB')
        img_t = transform(img).unsqueeze(0)  # [1,3,H,W]
        with torch.no_grad():
            emb = model(img_t)  # [1,256]
            emb_np = emb.squeeze(0).cpu().numpy()
        embeddings.append(emb_np)
        names.append(fname)
    except Exception as e:
        print(f'Error processing {fname}: {e}')

if embeddings:
    embeddings = np.stack(embeddings)  # [N,256]
    norms = np.linalg.norm(embeddings, axis=1)
    print(f'Processed {len(embeddings)} images')
    print(f'Embedding shape: {embeddings.shape}')
    print(f'L2 norm stats: mean={norms.mean():.4f}, std={norms.std():.4f}, min={norms.min():.4f}, max={norms.max():.4f}')
    # Save embeddings
    out_npz = 'cropped_test_embeddings.npz'
    np.savez(out_npz, embeddings=embeddings, filenames=names)
    print(f'Saved embeddings to {out_npz}')
else:
    print('No images processed successfully.')