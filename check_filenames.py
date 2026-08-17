import os
import re
test_dir = 'D:/sherr radar/test'
files = [f for f in os.listdir(test_dir) if f.lower().endswith('.jpg')]
nums = []
for f in files[:20]:
    m = re.search(r'(\d+)', f)
    if m:
        nums.append(int(m.group(1)))
print('First 20 numbers:', nums)
# compute differences
diffs = [nums[i+1]-nums[i] for i in range(len(nums)-1)]
print('Differences:', diffs)
# check if any pattern like modulo
mods = [n % 95 for n in nums[:20]]
print('Mod 95:', mods)