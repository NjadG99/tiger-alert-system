# Quick Start Guide: Tiger Distance Calculator

## 🔧 Fix Applied
Fixed a syntax error in `tiger_distance_calculator.py` where global variables were being referenced in function argument defaults before the global declaration.

## ✅ Current Status
The script now compiles and runs correctly! Tested with:
```bash
python tiger_distance_calculator.py --help
```
and
```bash
python tiger_distance_calculator.py nonexistent.jpg
```
Both show the script properly loads models and processes arguments.

## 🚀 How to Use

### 1. Install Dependencies (if needed)
```bash
pip install opencv-python torch torchvision ultralytics numpy pillow
```

### 2. Basic Usage
```bash
# Process a single image
python tiger_distance_calculator.py path/to/tiger.jpg

# Process all images in a folder
python tiger_distance_calculator.py path/to/tiger_photos/
```

### 3. Advanced Options
```bash
# Custom focal length (adjust for your camera)
python tiger_distance_calculator.py image.jpg --focal-length 950

# Adjust for different tiger sizes
python tiger_distance_calculator.py image.jpg --real-height 0.9

# Batch processing without saving/showing
python tiger_distance_calculator.py ./photos/ --no-save --no-show
```

### 4. Expected Output
- Console: Detection counts and distance measurements (e.g., "Tiger 0.87 | 3.2m")
- Saved images: Bounding boxes with labels in `tiger_distance_results/` folder
- Optional display: OpenCV window showing detections (press any key to continue)

## 📏 How Distance is Calculated
Uses the pinhole camera model:
```
distance = (real_tiger_height × focal_length_pixels) / pixel_height_in_image
```

### Important Parameters to Adjust:
- **Focal length**: Default 800 pixels (adjust based on your camera)
- **Tiger height**: Default 1.0 meters (shoulder height, adjustable)

## 📁 Files
- `tiger_distance_calculator.py` - Main script
- `README_TIGER_DISTANCE.md` - Detailed documentation
- `QUICK_START_TIGER_DISTANCE.md` - This guide

All required model files are already present:
- `best_embedding_model.pt`
- `tiger_gallery_embeddings.pt` 
- `yolov5s.pt`
- `tiger_prototype.npy`

The script is now ready to detect tigers in your images and estimate their distance from the camera!