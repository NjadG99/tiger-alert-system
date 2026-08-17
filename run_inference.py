import torch
import torchvision.transforms as T
from torchvision.models import resnet50
from PIL import Image
import os
import numpy as np

# Load checkpoint
ckpt_path = 'best_embedding_model.pt'
ckpt = torch.load(ckpt_path, map_location='cpu')
backbone = resnet50(pretrained=False)  # we will load weights from checkpoint
# The checkpoint's backbone weights are under keys starting with 'backbone.'
# We need to strip 'backbone.' prefix when loading into resnet50 model
backbone_state = {k.replace('backbone.', ''): v for k, v in ckpt['model_state'].items() if k.startswith('backbone.')}
# Load with strict=False because checkpoint does not contain fc layer
backbone.load_state_dict(backbone_state, strict=False)
# Remove the fc layer to get features before classification
backbone.fc = torch.nn.Identity()
# Embedding layer
embed_dim = ckpt['embedding_dim']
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
        # resnet50 returns a list of features? Actually returns a tensor after avgpool and before fc.
        # The default resnet50 forward returns x after avgpool (shape [B, 2048]).
        # We'll use the model's forward but we need to get the pre-fc features.
        # Let's just call the backbone and then apply avgpool manually? Actually resnet50 includes avgpool and fc.
        # We'll create a feature extractor by removing the fc layer.
        # Simpler: we can use the backbone as is and call .forward until before fc.
        # We'll reuse the resnet50 but replace fc with identity.
        pass

# Actually easier: we can load the whole model as defined in training script, but we don't have it.
# Instead, we can manually compute features using the backbone up to avgpool.
# Let's define a feature extractor using the backbone's layers.

# We'll create a Sequential module containing the backbone layers except the final fc.
# However, we already have backbone as a resnet50 model with fc layer present.
# We'll temporarily set backbone.fc to Identity.

backbone.fc = torch.nn.Identity()  # now forward returns 2048-d features
model = TigerEmbeddingModel(backbone, embed)
model.eval()

# Image preprocessing
img_size = ckpt['img_size']
transform = T.Compose([
    T.Resize((img_size, img_size)),
    T.ToTensor(),
    T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
])

test_dir = 'test'
image_files = [f for f in os.listdir(test_dir) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
print(f'Found {len(image_files)} images in {test_dir}')

embeddings = []
names = []
for fname in image_files:
    path = os.path.join(test_dir, fname)
    try:
        img = Image.open(path).convert('RGB')
        img_t = transform(img).unsqueeze(0)  # [1,3,H,W]
        with torch.no_grad():
            feats = model.backbone(img_t)  # [1,2048]
            emb = model.embed(feats)       # [1,256]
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
    print(f'Average L2 norm: {norms.mean():.4f} ± {norms.std():.4f}')
    # Save embeddings
    np.savez('test_embeddings.npz', embeddings=embeddings, filenames=names)
    print('Saved embeddings to test_embeddings.npz')
else:
    print('No images processed successfully.')