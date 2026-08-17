import numpy as np
import joblib
from sklearn.preprocessing import StandardScaler

# Load classifier
payload = joblib.load('classifier/tiger_vs_other.joblib')
scaler = payload['scaler']
clf = payload['clf']

# Load embeddings
data = np.load('cropped_test_embeddings.npz')
embeds = data['embeddings']
embeds_norm = embeds / (np.linalg.norm(embeds, axis=1, keepdims=True) + 1e-10)

# Scale
embeds_s = scaler.transform(embeds_norm)
# Decision function (distance to hyperplane)
scores = clf.decision_function(embeds_s)
print('Decision function stats:')
print('  min:', scores.min())
print('  max:', scores.max())
print('  mean:', scores.mean())
print('  std:', scores.std())
print('  median:', np.median(scores))
# Positive => tiger
print('  # >0:', np.sum(scores > 0), f'({100*np.sum(scores>0)/len(scores):.1f}%)')
print('  # <0:', np.sum(scores < 0), f'({100*np.sum(scores<0)/len(scores):.1f}%)')