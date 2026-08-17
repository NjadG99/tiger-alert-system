import numpy as np
import os

npz_path = 'cropped_test_embeddings.npz'
if not os.path.exists(npz_path):
    raise FileNotFoundError(f'{npz_path} not found. Run test_model_cropped.py first to generate embeddings.')
data = np.load(npz_path)
embeddings = data['embeddings']  # (N, 256)
# L2-normalize each embedding
norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
embeddings_norm = embeddings / (norms + 1e-10)
prototype = embeddings_norm.mean(axis=0)
prototype = prototype / (np.linalg.norm(prototype) + 1e-10)
out_path = 'tiger_prototype.npy'
np.save(out_path, prototype.astype(np.float32))
print(f'Prototype tiger embedding saved to {out_path}')
print(f'Shape: {prototype.shape}, norm: {np.linalg.norm(prototype):.6f}')