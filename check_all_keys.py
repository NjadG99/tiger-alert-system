import torch
ckpt = torch.load('best_embedding_model.pt', map_location='cpu')
state = ckpt['model_state']
keys = list(state.keys())
print(f'Total keys: {len(keys)}')
# Print keys that contain fc or classifier
for k in keys:
    if 'fc' in k.lower() or 'classifier' in k.lower() or 'linear' in k.lower():
        print(k)
# Also print shape of any 2D keys that could be weight matrices
print('\nPotential weight matrices (2D):')
for k in keys:
    v = state[k]
    if hasattr(v, 'shape') and len(v.shape) == 2:
        print(f'{k}: {tuple(v.shape)}')