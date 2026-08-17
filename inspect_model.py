import torch
import os
model_path = 'best_embedding_model.pt'
if not os.path.exists(model_path):
    print(f"Model file not found: {model_path}")
else:
    data = torch.load(model_path, map_location='cpu')
    print('Type of loaded object:', type(data))
    if isinstance(data, dict):
        print('Keys:', list(data.keys()))
        for k, v in data.items():
            if hasattr(v, 'shape'):
                print(f'{k}: shape {v.shape}, dtype {v.dtype}')
            else:
                print(f'{k}: {type(v)}')
    elif hasattr(data, 'state_dict'):
        print('Model is a nn.Module')
        state = data.state_dict()
        print('Number of parameters:', len(state))
        for k, v in list(state.items())[:5]:
            print(f'{k}: shape {v.shape}')
    else:
        print('Unknown object:', data)