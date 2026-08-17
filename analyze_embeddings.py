import numpy as np
import os

data = np.load('test_embeddings.npz')
embeddings = data['embeddings']
filenames = data['filenames']
print(f'Number of embeddings: {embeddings.shape[0]}')
print(f'Embedding dimension: {embeddings.shape[1]}')
# Norms
norms = np.linalg.norm(embeddings, axis=1)
print(f'L2 norm stats:')
print(f'  Mean: {norms.mean():.4f}')
print(f'  Std:  {norms.std():.4f}')
print(f'  Min:  {norms.min():.4f}')
print(f'  Max:  {norms.max():.4f}')
# Centroid
centroid = embeddings.mean(axis=0)
centroid_norm = np.linalg.norm(centroid)
print(f'Centroid norm: {centroid_norm:.4f}')
# Pairwise cosine similarity for first 5 images (to see variability)
def cosine_sim(a,b):
    return np.dot(a,b)/(np.linalg.norm(a)*np.linalg.norm(b))
print('\\nCosine similarity between first 5 images:')
for i in range(5):
    for j in range(i+1,5):
        sim = cosine_sim(embeddings[i], embeddings[j])
        print(f'  {filenames[i]} vs {filenames[j]}: {sim:.4f}')
# Save stats to a text file
with open('embedding_stats.txt', 'w') as f:
    f.write(f'Number of embeddings: {embeddings.shape[0]}\\n')
    f.write(f'Embedding dimension: {embeddings.shape[1]}\\n')
    f.write(f'L2 norm mean: {norms.mean():.6f}\\n')
    f.write(f'L2 norm std:  {norms.std():.6f}\\n')
    f.write(f'L2 norm min:  {norms.min():.6f}\\n')
    f.write(f'L2 norm max:  {norms.max():.6f}\\n')
    f.write(f'Centroid norm: {centroid_norm:.6f}\\n')
print('\\nStats saved to embedding_stats.txt')