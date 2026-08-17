import torch
import torchvision.transforms as T
from torchvision.models import resnet50
from PIL import Image
import os

print('Loading model...')
ckpt = torch.load('best_embedding_model.pt', map_location='cpu')
backbone = resnet50(pretrained=False)
backbone_state = {k.replace('backbone.', ''): v for k, v in ckpt['model_state'].items() if k.startswith('backbone.')}
backbone.load_state_dict(backbone_state, strict=False)
backbone.fc = torch.nn.Identity()
embed_weight = ckpt['model_state']['embed.weight']
embed_bias = ckpt['model_state']['embed.bias']
embed = torch.nn.Linear(embed_weight.shape[1], embed_weight.shape[0])
embed.weight = torch.nn.Parameter(embed_weight)
embed.bias = torch.nn.Parameter(embed_bias)

class Model(torch.nn.Module):
    def __init__(self, backbone, embed):
        super().__init__()
        self.backbone = backbone
        self.embed = embed
    def forward(self, x):
        feats = self.backbone(x)
        return self.embed(feats)

model = Model(backbone, embed)
model.eval()
print('Model loaded.')

# Test on a single image from test folder
test_dir = 'test'
img_files = [f for f in os.listdir(test_dir) if f.lower().endswith('.jpg')]
if not img_files:
    raise RuntimeError('No images found in test folder')
img_path = os.path.join(test_dir, img_files[0])
img = Image.open(img_path).convert('RGB')
img_size = ckpt['img_size']
transform = T.Compose([
    T.Resize((img_size, img_size)),
    T.ToTensor(),
    T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
])
img_t = transform(img).unsqueeze(0)
print(f'Running inference on {img_path}...')
with torch.no_grad():
    embedding = model(img_t)
print(f'Embedding shape: {embedding.shape}')
print(f'Embedding norm: {embedding.norm().item():.4f}')
print('Test completed successfully.')