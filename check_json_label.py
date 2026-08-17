import json
json_path = 'D:/sherr radar/reid_keypoints_test.json'
with open(json_path, 'r') as f:
    data = json.load(f)
print(f'Number of entries: {len(data)}')
# Get first 10 entries
first_items = list(data.items())[:10]
for fname, lst in first_items:
    print(f'{fname}: first 5 elements: {lst[:5]}')
    print(f'  First element: {lst[0]}')
# Collect first elements
first_elems = [lst[0] for lst in data.values()]
print(f'Unique first elements: {set(first_elems)}')
print(f'Count of unique first elements: {len(set(first_elems))}')
# Maybe first element is visibility flag? Let's check second element
second_elems = [lst[1] for lst in data.values()]
print(f'Unique second elements: {set(second_elems)}')
print(f'Count of unique second elements: {len(set(second_elems))}')