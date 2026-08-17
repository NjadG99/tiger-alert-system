# Combined Tiger Detection Script - Usage Example

## Overview
This script combines live video capture, YOLO-based object detection, and embedding-based verification to detect and verify tigers in real-time video streams.

## Files Created
- `combined_tiger_detection.py`: Main combined script
- `USAGE_EXAMPLE.md`: This file

## Prerequisites
1. Install required packages:
   ```bash
   pip install torch torchvision opencv-python ultralytics numpy pillow
   ```

2. Ensure you have the model files:
   - `best.pt` (YOLO tiger detection model - from your test_yolo (1).py)
   - `best_embedding_model.pt` (SHER RADAR embedding model)
   - `tiger_gallery_embeddings.pt` (SHER RADAR tiger gallery - optional but recommended)

## Usage

### Basic Usage (Webcam)
```bash
python combined_tiger_detection.py
```

### Using a Video File
Edit the script and change:
```python
VIDEO_SOURCE = "path/to/your/video.mp4"
```
Or modify the source directly in the script.

### Using Specific Models
Edit the configuration section at the top of the script:
```python
YOLO_MODEL_PATH = "path/to/your/yolo_model.pt"
EMBEDDING_MODEL_PATH = "path/to/your/embedding_model.pt"  
GALLERY_PATH = "path/to/your/tiger_gallery.pt"
```

### Controls During Execution
- `q`: Quit the application
- `s`: Save a screenshot of the current frame
- The console will show real-time FPS, frame count, and detection statistics

## Expected Output

### Console Output:
```
Starting combined tiger detection...
Press 'q' to quit, 's' to save screenshot
Video source: 0 (640x480 @ 30.0 FPS)
...
Processed 1500 frames in 45.2 seconds (avg FPS: 33.2)
```

### Video Window:
- **Green Boxes**: Verified tigers (embedding similarity ≥ threshold, suggested 0.35)
- **Red Boxes**: Objects (embedding similarity < threshold, suggested 0.35)  
- **Yellow Boxes**: When tiger gallery unavailable (shows embedding norm)
- **Labels**: Show verification score (e.g., "Tiger 0.78" or "Object 0.32")
- **Info Panel**: Top-left shows FPS, frame count, tiger/object totals

### Screenshots:
When 's' is pressed, saves files like:
`tiger_detection_screenshot_20260817_143022_001234.jpg`

## Performance Notes
- **GPU Acceleration**: Automatically uses CUDA if available (much faster)
- **Typical Speeds** (RTX 4050):
  - YOLO detection: 10-20ms per frame
  - Embedding extraction: 5-15ms per detection
  - Total pipeline: 30-60ms per frame (15-30 FPS)
- **CPU Fallback**: Will work on CPU but at reduced speed (2-5 FPS typical)

## Troubleshooting

### "Could not open video source"
- Check your webcam is connected and not used by another application
- For video files, verify the path is correct and file is readable
- Try `VIDEO_SOURCE = 1` if you have multiple cameras

### Model Loading Errors
- Verify file paths are correct
- Ensure you have the correct file formats (.pt files)
- Check that you have read permissions for the files

### No Detections Shown
- Increase `YOLO_CONFIDENCE_THRESHOLD` to reduce false positives
- Decrease it to detect fainter objects (may increase false positives)
- Ensure your YOLO model is appropriate for tiger detection
- Check lighting and contrast in your video source

### Gallery Not Available Warning
- The script will still run but show embedding norms instead of tiger/object labels
- For proper tiger verification, ensure `tiger_gallery_embeddings.pt` is present
- This file is generated from the SHER RADAR project's test set

## Integration with SHER RADAR System
This script represents the first three stages of the SHER RADAR tiger detection pipeline:
1. **Live Video Capture** → Video frames from camera/file
2. **YOLO Detection** → Object localization and cropping  
3. **Embedding Verification** → Feature extraction and tiger/no-tiger classification

The output can be fed into further stages like:
- 3D triangulation (with multiple cameras)
- Occupancy mapping
- Deviation alerts
- Behavior analysis

## Customization
The script is designed to be easily modified:
- Change drawing colors, label formats, or add additional metadata
- Save detections to file/database instead of just displaying
- Integrate with alert systems or logging frameworks
- Add performance profiling or benchmarking features