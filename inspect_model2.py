import torch
import os
model_path = 'best_embedding_model.pt'
data = torch.load(model_path, map_location='cpu')
print('model_state type:', type(data['model_state']))
print('Number of items in model_state:', len(data['model_state']))
# print first few keys
for k, v in list(data['model_state'].items())[:5]:
    print(f'  {k}: shape {getattr(v, "shape", "N/A")}')
print('class_names:', data['class_names'])
print('embedding_dim:', data['embedding_dim'])
print('backbone:', data['backbone'])
print('img_size:', data['img_size'])
# Try to reconstruct model? Not needed.