import numpy as np
import os

proto = np.load('tiger_prototype.npy')
print('Prototype norm:', np.linalg.norm(proto))

# Load other animal embeddings? We don't have them saved; we can compute from crops.
# Let's compute embeddings for a sample of other_animal crops using the embedding model.
import torch
from torchvision.models import resnet50
import torchvision.transforms as T
from PIL import Image

ckpt = torch.load('best_embedding_model.pt', map_location='cpu')
backbone = resnet50(pretrained=False)
bb_state = {k.replace('backbone.', ''): v
            for k, v in ckpt['model_state'].items()
            if k.startswith('backbone.')}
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
    T.Normalize(mean=[0.485, 0.456, 0.406],
                std =[0.229, 0.224, 0.225])
])

def get_embedding(pil_img):
    with torch.no_grad():
        t = transform(pil_img).unsqueeze(0)
        f = backbone(t)
        e = embed(f)
    e = e.squeeze(0).cpu().numpy()
    norm = np.linalg.norm(e) + 1e-10
    e = e / norm
    return e

# Sample some other_animal crops
other_dir = 'md_crops/other_animal'
import random
files = list(os.listdir(other_dir))
sample = random.sample(files, min(200, len(files)))
sims = []
for f in sample[:50]:  # just first 50 for speed
    img = Image.open(os.path.join(other_dir, f)).convert('RGB')
    emb = get_embedding(img)
    sim = np.dot(emb, proto)
    sims.append(sim)
sims = np.array(sims)
print('Other animal similarity stats (sample):')
print('  min:', sims.min())
print('  max:', sims.max())
print('  mean:', sims.mean())
print('  std:', sims.std())
print('  median:', np.median(sims))
print('  # >0.4:', np.sum(sims >= 0.4), f'({100*np.sum(sims>=0.4)/len(sims):.1f}%)')
print('  # >0.5:', np.sum(sims >= 0.5), f'({100*np.sum(sims>=0.5)/len(sims):.1f}%)')