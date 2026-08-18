# Tiger Distance Calculator

This script detects tigers in images and calculates their distance from the camera using the focal length and known tiger dimensions.

## Requirements

- Python 3.7+
- OpenCV (`opencv-python`)
- PyTorch (`torch`, `torchvision`)
- Ultralytics YOLOv5 (`ultralytics`)
- NumPy
- Pillow

Install dependencies with:
```bash
pip install opencv-python torch torchvision ultralytics numpy pillow
```

## Usage

```bash
python tiger_distance_calculator.py <input_path> [options]
```

### Arguments

- `input_path`: Path to an image file or directory containing images

### Options

- `--focal-length FLOAT`: Focal length in pixels (default: 800)
- `--real-height FLOAT`: Real tiger height in meters (default: 1.0)
- `--no-save`: Do not save results to disk
- `--no-show`: Do not display results in windows
- `--output-dir DIR`: Output directory for results (default: tiger_distance_results)

## How It Works

1. **Tiger Detection**:
   - Uses YOLOv5 to detect objects in the image
   - Uses a custom embedding model to verify if detected objects are tigers
   - Compares against a tiger gallery using cosine similarity

2. **Distance Calculation**:
   - Uses the pinhole camera model: `distance = (real_height * focal_length) / pixel_height`
   - Requires knowing:
     - Focal length of the camera (in pixels)
     - Real-world height of a tiger (shoulder height)
     - Measured height of the tiger in the image (in pixels)

## Camera Calibration

To get accurate distance measurements, you need to know your camera's focal length in pixels. You can calculate this if you know:

- Focal length in mm (from camera specifications)
- Sensor width in mm (from camera specifications)
- Image width in pixels

Formula:
```
focal_length_pixels = (focal_length_mm * image_width_pixels) / sensor_width_mm
```

Example:
- Focal length: 4.0 mm
- Sensor width: 6.4 mm  
- Image width: 1280 pixels
- Focal length in pixels: (4.0 * 1280) / 6.4 = 800 pixels

## Tiger Dimensions

The script uses:
- Tiger shoulder height: 1.0 meters (adjustable with `--real-height`)
- Tiger body length: 2.5 meters (used for width-based calculation)

You can adjust these values based on the specific tiger subspecies and orientation you expect to see.

## Output

For each input image:
- Saves a result image with bounding boxes and distance measurements to the output directory
- Displays the result in a window (if `--no-show` is not used)
- Prints detection information to the console

Each detection shows:
- Bounding box around the detected tiger
- Label with similarity score and calculated distance
- Multiple detections per image are supported

## Example Usage

```bash
# Process a single image
python tiger_distance_calculator.py tiger_photo.jpg

# Process all images in a directory
python tiger_distance_calculator.py ./tiger_photos/

# Specify custom focal length
python tiger_distance_calculator.py tiger_photo.jpg --focal-length 950

# Process without saving or showing (useful for batch processing)
python tiger_distance_calculator.py ./photos/ --no-save --no-show
```

## Notes

- Accuracy depends on correct camera calibration and tiger dimensions
- The script works best when tigers are positioned somewhat perpendicular to the camera
- Partial obstructions or extreme angles may reduce accuracy
- For video processing, see `tiger_realtime.py` or `five_cam_simulation.py`