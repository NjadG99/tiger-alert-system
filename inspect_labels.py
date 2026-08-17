import csv
import os
csv_path = 'D:/sherr radar/reid_list_test.csv'
with open(csv_path, 'r') as f:
    reader = csv.reader(f)
    rows = list(reader)
print(f'Number of rows: {len(rows)}')
print('First 5 rows:')
for i in range(min(5, len(rows))):
    print(f'  Row {i}: {rows[i]}')
# Check if each row has one element
single_col = all(len(r)==1 for r in rows)
print(f'All rows have single column? {single_col}')
if single_col:
    # Try to interpret as integer (maybe label)
    first_vals = [r[0] for r in rows[:10]]
    print(f'First 10 values: {first_vals}')
    # See if they look like filenames (contain .jpg)
    is_filename = all('.jpg' in v for v in first_vals)
    print(f'First 10 look like filenames? {is_filename}')
    # If not filenames, maybe they are labels
    # Try to convert to int
    try:
        int_vals = [int(v) for v in first_vals]
        print(f'First 10 as ints: {int_vals}')
    except:
        print('Cannot convert to int')
else:
    print('Multiple columns, showing first row split:')
    print(rows[0])