import json
import os
from PIL import Image

json_path = 'D:/sherr radar/reid_keypoints_test.json'
test_dir = 'D:/sherr radar/test'
out_dir = 'D:/sherr radar/test_cropped_v2'
os.makedirs(out_dir, exist_ok=True)

with open(json_path, 'r') as f:
    data = json.load(f)

print(f'Loaded {len(data)} entries from JSON')

processed = 0
skipped_no_kp = 0
skipped_missing_img = 0

for fname, kp_list in data.items():
    if len(kp_list) % 3 != 0:
        skipped_no_kp += 1
        continue
    n_kp = len(kp_list) // 3
    img_path = os.path.join(test_dir, fname)
    if not os.path.exists(img_path):
        skipped_missing_img += 1
        continue
    try:
        with Image.open(img_path) as im:
            img_w, img_h = im.size
    except Exception as e:
        print(f'Cannot open image {fname}: {e}')
        skipped_missing_img += 1
        continue

    xs = []
    ys = []
    for i in range(n_kp):
        x = kp_list[3*i]
        y = kp_list[3*i+1]
        v = kp_list[3*i+2]
        if v == 2 and 0 <= x < img_w and 0 <= y < img_h:
            xs.append(x)
            ys.append(y)
        elif v == 1 and 0 <= x < img_w and 0 <= y < img_h:
            xs.append(x)
            ys.append(y)
    if not xs:
        skipped_no_kp += 1
        continue
    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)
    width = x_max - x_min
    height = y_max - y_min
    # add 10% padding, but ensure at least 5 pixels
    pad_x = max(5, int(0.1 * width))
    pad_y = max(5, int(0.1 * height))
    x_min = max(0, x_min - pad_x)
    y_min = max(0, y_min - pad_y)
    x_max = min(img_w, x_max + pad_x)
    y_max = min(img_h, y_max + pad_y)
    if x_max <= x_min or y_max <= y_min:
        skipped_no_kp += 1
        continue
    try:
        with Image.open(img_path) as im:
            cropped = im.crop((x_min, y_min, x_max, y_max))
            out_path = os.path.join(out_dir, fname)
            cropped.save(out_path)
            processed += 1
    except Exception as e:
        print(f'Error cropping {fname}: {e}')
        skipped_no_kp += 1

print(f'Processed: {processed}')
print(f'Skipped (no valid keypoints): {skipped_no_kp}')
print(f'Skipped (missing/unopenable image): {skipped_missing_img}')