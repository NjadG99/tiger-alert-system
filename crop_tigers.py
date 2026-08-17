import json
import os
from PIL import Image

json_path = 'D:/sherr radar/reid_keypoints_test.json'
test_dir = 'D:/sherr radar/test'
out_dir = 'D:/sherr radar/test_cropped'
os.makedirs(out_dir, exist_ok=True)

with open(json_path, 'r') as f:
    data = json.load(f)

print(f'Loaded {len(data)} entries from JSON')

processed = 0
skipped_no_kp = 0
skipped_missing_img = 0

for fname, kp_list in data.items():
    # Expect list length multiple of 3
    if len(kp_list) % 3 != 0:
        print(f'Skipping {fname}: length {len(kp_list)} not multiple of 3')
        skipped_no_kp += 1
        continue
    n_kp = len(kp_list) // 3
    xs = []
    ys = []
    for i in range(n_kp):
        x = kp_list[3*i]
        y = kp_list[3*i+1]
        v = kp_list[3*i+2]
        if v == 2:  # visible
            xs.append(x)
            ys.append(y)
        elif v == 1:  # labeled but not visible - could still use
            xs.append(x)
            ys.append(y)
    if not xs:
        # no labeled keypoints at all
        skipped_no_kp += 1
        continue
    # compute bbox
    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)
    # add padding
    width = x_max - x_min
    height = y_max - y_min
    pad_x = int(0.1 * width) if width > 0 else 10
    pad_y = int(0.1 * height) if height > 0 else 10
    x_min = max(0, x_min - pad_x)
    y_min = max(0, y_min - pad_y)
    # we need image size to clamp max
    img_path = os.path.join(test_dir, fname)
    if not os.path.exists(img_path):
        # try without leading zeros? but assume same
        print(f'Image not found: {img_path}')
        skipped_missing_img += 1
        continue
    try:
        with Image.open(img_path) as im:
            img_w, img_h = im.size
            x_max = min(img_w, x_max + pad_x)
            y_max = min(img_h, y_max + pad_y)
            # ensure valid box
            if x_max <= x_min or y_max <= y_min:
                print(f'Invalid box for {fname}: ({x_min},{y_min},{x_max},{y_max})')
                skipped_no_kp += 1
                continue
            cropped = im.crop((x_min, y_min, x_max, y_max))
            out_path = os.path.join(out_dir, fname)
            cropped.save(out_path)
            processed += 1
    except Exception as e:
        print(f'Error processing {fname}: {e}')
        skipped_no_kp += 1

print(f'Processed: {processed}')
print(f'Skipped (no labeled keypoints): {skipped_no_kp}')
print(f'Skipped (missing image): {skipped_missing_img}')

# Optional: create a simple dataset list for re-ID
# Write a CSV of cropped filenames and maybe dummy labels (could map from JSON first element if needed)
# but we leave that to user.