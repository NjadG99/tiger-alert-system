import torch
data = torch.load('best_embedding_model.pt', map_location='cpu')
state = data['model_state']
for k, v in state.items():
    print(f'{k}: {tuple(v.shape)}')