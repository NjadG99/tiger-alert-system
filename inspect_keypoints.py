import json
with open('D:/sherr radar/reid_keypoints_test.json') as f:
    data = json.load(f)
# examine first few entries
for i, (fname, lst) in enumerate(list(data.items())[:5]):
    print(f'{fname}: length {len(lst)}')
    # print first 12 values
    print('  first 12:', lst[:12])
    # if length multiple of 3?
    if len(lst) % 3 == 0:
        print('  length divisible by 3 -> possible (x,y,v)*n')
        n = len(lst)//3
        print(f'  {n} keypoints')
        # show first few triplets
        for k in range(min(3, n)):
            x,y,v = lst[3*k:3*k+3]
            print(f'    kp{k}: x={x}, y={y}, v={v}')
    else:
        print('  not divisible by 3')
print()
# check a few more random
import random
samples = random.sample(list(data.items()), 5)
for fname, lst in samples:
    print(f'{fname}: len {len(lst)}')
    if len(lst) % 3 == 0:
        n = len(lst)//3
        visible = sum(1 for i in range(n) if lst[3*i+2]==2)
        labeled = sum(1 for i in range(n) if lst[3*i+2]>=1)
        print(f'  {n} kp, visible {visible}, labeled {labeled}')
    else:
        print('  unexpected length')