csv_path = 'D:/sherr radar/reid_list_test.csv'
with open(csv_path, 'r') as f:
    lines = f.readlines()
print(f'Total lines: {len(lines)}')
print('First 3 lines raw:')
for i in range(3):
    print(repr(lines[i]))
# Check if line contains a comma
has_comma = [',' in line for line in lines[:10]]
print('Contains comma in first 10:', has_comma)
# Split by comma
split_first = [line.strip().split(',') for line in lines[:5]]
print('Split by comma first 5:', split_first)
# If no comma, maybe tab
has_tab = ['\t' in line for line in lines[:10]]
print('Contains tab in first 10:', has_tab)
split_tab = [line.strip().split('\t') for line in lines[:5]]
print('Split by tab first 5:', split_tab)