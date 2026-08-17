import numpy as np
import os

# Load prototype
proto = np.load('tiger_prototype.npy')
print('Prototype shape:', proto.shape, 'norm:', np.linalg.norm(proto))

# Load embeddings from cropped test set
data = np.load('cropped_test_embeddings.npz')
embeds = data['embeddings']  # (N,256)
fnames = data['filenames']
print('Number of embeddings:', embeds.shape[0])

# Normalize embeddings (they should already be normalized from test_model_cropped.py)
embeds_norm = embeds / (np.linalg.norm(embeds, axis=1, keepdims=True) + 1e-10)
# Compute similarity to proto
sims = np.dot(embeds_norm, proto)
print('Similarity stats:')
print('  min:', sims.min())
print('  max:', sims.max())
print('  mean:', sims.mean())
print('  std:', sims.std())
print('  median:', np.median(sims))

# Count above various thresholds
for th in [0.3,0.4,0.5,0.6,0.7,0.8]:
    cnt = np.sum(sims >= th)
    print(f'  >= {th}: {cnt} / {len(sims)} ({100*cnt/len(sims):.1f}%)')