# Triangulation System for Multi-Camera Tiger Detection

## Overview
This plan describes the implementation of a triangulation system for tiger detection using 5 cameras, as mentioned in the SHER RADAR project's "physical 5-camera triangulation demo concept."

## Current System Analysis
The existing system (`tiger_realtime.py`) uses:
- YOLOv5 for object detection
- Custom embedding model (ResNet50 + projection layer) for feature extraction
- Cosine similarity to tiger gallery for tiger vs. non-tiger classification
- Single webcam input

## Proposed Triangulation System
The triangulation system will:
1. Process feeds from 5 synchronized cameras
2. Detect tigers in each camera view using the existing detection pipeline
3. Convert 2D detections to 3D rays using camera parameters
4. Intersect rays to compute 3D tiger positions
5. Fuse detections across cameras to improve accuracy
6. Provide 3D localization of tigers in the monitored area

## Implementation Approach

### Phase 1: Camera Calibration Framework
Create modules to handle:
- Intrinsic parameters (focal length, principal point, distortion)
- Extrinsic parameters (rotation, translation for each camera)
- Loading/saving calibration data (JSON/YAML format)
- Undistortion functions

### Phase 2: Triangulation Engine
Implement:
- 2D to 3D ray conversion using camera parameters
- Linear triangulation (DLT - Direct Linear Transform)
- Non-linear optimization for refinement
- Epipolar geometry constraints for validation
- Handling of multiple detections per camera

### Phase 3: Multi-Camera Detection System
Modify `tiger_realtime.py` to:
- Support multiple camera inputs (webcam indices or video files)
- Run detection pipeline on each camera feed
- Associate detections across cameras using epipolar geometry
- Pass 2D detections to triangulation engine
- Display results from all cameras plus 3D visualization

### Phase 4: Detection Fusion and Filtering
Implement:
- Probabilistic fusion of tiger detections from multiple cameras
- Confidence weighting based on triangulation quality
- Temporal filtering for stable 3D tracking
- Outlier rejection based on reprojection error

### Phase 5: Visualization and Output
Add:
- 3D plot showing camera positions and tiger locations
- Individual camera views with detection overlays
- Top-down map view of monitored area
- Logging of 3D tiger positions over time

## File Structure
```
D:\sherr radar\
├── tiger_realtime.py              # Modified main detection script
├── triangulation/
│   ├── __init__.py
│   ├── camera.py                  # Camera parameter handling
│   ├── triangulate.py             # Core triangulation algorithms
│   ├── fusion.py                  # Detection fusion logic
│   └── visualization.py           # 3D visualization utilities
├── calibrations/                  # Camera calibration files
│   ├── camera_0.json
│   ├── camera_1.json
│   ├── ... 
│   └── camera_4.json
└── tiger_screenshots/             # Existing output directory
```

## Technical Details

### Camera Model
Use pinhole camera model with radial distortion:
```
x_distorted = x_undistorted * (1 + k1*r^2 + k2*r^4 + k3*r^6)
y_distorted = y_undistorted * (1 + k1*r^2 + k2*r^4 + k3*r^6)
```
where r^2 = x_undistorted^2 + y_undistorted^2

### Triangulation Methods
1. **Linear Triangulation (DLT)**: Solve Ax=0 using SVD
2. **Iterative Optimization**: Minimize reprojection error using Levenberg-Marquardt
3. **Weighted Triangulation**: Weight by detection confidence

### Data Association
Use epipolar geometry to associate detections:
- For each detection in camera i, compute epiline in camera j
- Find detections in camera j that lie near the epiline
- Use appearance similarity (embedding distance) as secondary criteria

## Dependencies
- Existing: torch, torchvision, opencv-python, ultralytics, numpy, PIL
- New: scipy (for optimization), matplotlib (for 3D visualization), yaml (optional)

## Implementation Steps

### Step 1: Create Camera Calibration Module
- Define Camera class with intrinsics/extrinsics
- Implement undistortion methods
- Add projection and unprojection functions
- Create calibration file format (JSON)

### Step 2: Implement Triangulation Algorithms
- Linear triangulation using DLT
- Iterative refinement
- Reprojection error calculation
- Quality metrics (triangulation angle, uncertainty)

### Step 3: Modify Detection Pipeline
- Update tiger_realtime.py for multi-camera support
- Maintain detection state per camera
- Extract 2D bounding boxes and embeddings
- Compute detection confidence scores

### Step 4: Implement Detection Fusion
- Associate detections across cameras using epipolar constraints
- Triangulate associated detections
- Fuse confidence scores from multiple views
- Apply temporal smoothing

### Step 5: Add Visualization
- Create 3D visualization of camera setup and tiger positions
- Individual camera feed displays
- Combined view with 3D overlay
- Output logging of 3D trajectories

## Configuration
The system will be configurable via:
- Number of cameras (default: 5)
- Camera indices or video file paths
- Calibration file directory
- Detection similarity threshold
- Triangulation quality thresholds
- Output directories

## Validation Approach
1. Test with synthetic data (known 3D positions)
2. Validate with static tiger images from multiple known viewpoints
3. Compare 3D positions with ground truth when available
4. Measure improvement in detection precision/recall vs. single-camera system

## Safety Considerations
- Ensure proper handling of missing camera feeds
- Graceful degradation when fewer than 3 cameras available
- Clear indication of triangulation confidence
- Resource management for multiple video streams