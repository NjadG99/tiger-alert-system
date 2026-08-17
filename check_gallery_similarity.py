import numpy as np
import torch

# Load gallery
gallery_data = np.load('D:/sherr radar/tiger_gallery_embeddings.pt', allow_pickle=True)
# Actually it's a .pt file, use torch
import torch
gallery = torch.load('D:/sherr radar/tiger_gallery_embeddings.pt', map_location='cpu')
embeddings = gallery['embeddings']  # tensor
labels = gallery['labels']
print('Gallery shape:', embeddings.shape)
# Normalize gallery embeddings
embeddings_norm = embeddings / (embeddings.norm(dim=1, keepdim=True) + 1e-10)
embeddings_norm = embeddings_norm.numpy()

# Load cropped test embeddings
data = np.load('cropped_test_embeddings.npz')
embeds = data['embeddings']
fnames = data['filenames']
embeds_norm = embeds / (np.linalg.norm(embeds, axis=1, keepdims=True) + 1e-10)

# Compute similarity matrix
sims = embeds_norm @ embeddings_norm.T  # (N_crops, N_gallery)
max_sims = sims.max(axis=1)
argmax = sims.argmax(axis=1)
pred_labels = [labels[i] for i in argmax]

print('Max similarity stats:')
print('  min:', max_sims.min())
print('  max:', max_sims.max())
print('  mean:', max_sims.mean())
print('  std:', max_sims.std())
print('  median:', np.median(max_sims))

for th in [0.3,0.4,0.5,0.6,0.7]:
    cnt = np.sum(max_sims >= th)
    print(f'  >= {th}: {cnt} / {len(max_sims)} ({100*cnt/len(max_sims):.1f}%)')