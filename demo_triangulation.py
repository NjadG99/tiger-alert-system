#!/usr/bin/env python
# demo_triangulation.py
# Demonstration of how the triangulation system works with tiger detection

import numpy as np
import sys
import os

# Add the project directory to path
sys.path.append('D:/sherr radar')

from triangulation.camera import CameraArray, Camera
from triangulation.triangulate import triangulate_detections, filter_false_positives
import cv2

def demo_triangulation_concept():
    """Demonstrate the triangulation concept for tiger detection."""
    print("=== Tiger Detection Triangulation Demo ===\n")

    print("This demo shows how 5-camera triangulation would work for tiger detection:")
    print("1. Each camera detects tigers using YOLOv5 + embedding model")
    print("2. Detection centers are triangulated to compute 3D positions")
    print("3. Multiple views are fused to improve accuracy\n")

    # Create a 5-camera setup simulating a pentagon around a watering hole
    print("Setting up 5-camera array...")
    camera_array = CameraArray()

    # Camera parameters
    fx = fy = 800.0  # Focal length in pixels
    cx = 320.0       # Principal point X
    cy = 240.0       # Principal point Y
    width, height = 640, 480

    # Position cameras in a pentagon (5-sided polygon) around the origin
    radius = 10.0  # 10 meters from center
    height = 3.0   # 3 meters high

    for i in range(5):
        # Calculate camera position on pentagon
        angle = 2 * np.pi * i / 5
        x = radius * np.cos(angle)
        y = radius * np.sin(angle)
        z = height

        # Point camera toward center (0, 0, 1.5) - looking at typical tiger height
        look_at = np.array([0.0, 0.0, 1.5])
        camera_pos = np.array([x, y, z])

        # Calculate orientation
        forward = look_at - camera_pos
        forward = forward / np.linalg.norm(forward)

        # Up vector
        up = np.array([0, 0, 1])
        # Handle gimbal lock
        if abs(np.dot(forward, up)) > 0.9:
            up = np.array([0, 1, 0])

        right = np.cross(forward, up)
        right = right / np.linalg.norm(right)
        up = np.cross(right, forward)

        # Create camera
        camera = Camera(i)
        camera.set_intrinsics(fx, fy, cx, cy, width, height)
        camera.set_distortion(0.0, 0.0, 0.0, 0.0, 0.0)

        # Set extrinsics
        R = np.column_stack([right, up, -forward])
        rvec, _ = cv2.Rodrigues(R)
        tvec = camera_pos
        camera.set_extrinsics(rvec, tvec)

        camera_array.add_camera(camera)
        print(f"  Camera {i}: position ({x:.1f}, {y:.1f}, {z:.1f}) looking at {look_at}")

    print(f"\nCamera array calibrated: {camera_array.is_calibrated}")

    # Simulate a tiger at the drinking point
    print("\nSimulating tiger detection...")
    tiger_3d = np.array([0.0, 0.0, 1.5])  # Tiger at center, 1.5m high
    print(f"Tiger actual position: [{tiger_3d[0]:.1f}, {tiger_3d[1]:.1f}, {tiger_3d[2]:.1f}] meters")

    # Simulate detections from each camera
    detections = []
    print("\nSimulated detections from each camera:")

    for i, camera in enumerate(camera_array.get_cameras()):
        # Project tiger position to image plane
        point_2d = camera.project_point(tiger_3d)

        # Add realistic noise (1-2 pixels)
        noise = np.random.normal(0, 1.5, 2)
        point_2d_noisy = point_2d + noise

        # Simulate detection confidence based on angle and obstruction
        # Cameras with better view get higher confidence
        # Calculate angle between camera forward vector and vector to tiger
        to_tiger = tiger_3d - np.array([camera.tvec[0], camera.tvec[1], camera.tvec[2]])
        to_tiger = to_tiger / np.linalg.norm(to_tiger)
        forward_vec = -camera.R[:, 2]  # Forward vector is -third column of R
        angle = np.arccos(np.clip(np.dot(to_tiger, forward_vec), -1.0, 1.0))
        # Confidence decreases with angle (head-on view is best)
        angle_confidence = max(0.3, 1.0 - (angle / np.pi))
        base_confidence = 0.85
        confidence = min(0.98, base_confidence * angle_confidence + 0.1 * np.random.random())

        detections.append((i, point_2d_noisy, confidence))

        print(f"  Camera {i}: [{point_2d_noisy[0]:.1f}, {point_2d_noisy[1]:.1f}] "
              f"(confidence: {confidence:.2f})")

    # Triangulate the position
    print("\nTriangulating 3D position from multi-camera detections...")
    try:
        triangulated_positions = triangulate_detections(
            camera_array, detections,
            min_cameras=3,  # Require at least 3 cameras for good triangulation
            max_reprojection_error=4.0
        )

        if triangulated_positions:
            pos = triangulated_positions[0]
            print(f"+ Triangulation successful!")
            print(f"  Estimated 3D position: [{pos['point_3d'][0]:.3f}, {pos['point_3d'][1]:.3f}, {pos['point_3d'][2]:.3f}] meters")
            print(f"  Confidence: {pos['confidence']:.3f}")
            print(f"  Reprojection error: {pos['reprojection_error']:.2f} pixels")
            print(f"  Cameras used: {pos['num_cameras']}/5")
            print(f"  Geometric quality: {pos['triangulation_quality']}")

            # Calculate accuracy
            error = np.linalg.norm(pos['point_3d'] - tiger_3d)
            print(f"\n  Position error: {error:.3f} meters")

            if error < 0.5:
                print("  >> Excellent accuracy (< 0.5m error)")
            elif error < 1.0:
                print("  > Good accuracy (< 1.0m error)")
            else:
                print("  ! Fair accuracy (> 1.0m error)")

            # Show how this improves over single camera
            print("\nComparison with single camera detection:")
            single_cam_errors = []
            for i, (cam_id, point_2d, conf) in enumerate(detections):
                # Back-project the 2D point to get a ray, then find closest point to true tiger position
                camera = camera_array.get_camera(cam_id)
                origin, direction = camera.unproject_point(point_2d)
                # Find point on ray closest to tiger_3d
                # Solve for t: || (origin + t*direction) - tiger_3d ||^2 is minimized
                # This happens when t = (tiger_3d - origin) · direction
                t = np.dot(tiger_3d - origin, direction)
                closest_point = origin + t * direction
                error = np.linalg.norm(closest_point - tiger_3d)
                single_cam_errors.append(error)
                print(f"  Camera {i} single-view estimate: error = {error:.3f}m")

            avg_single_error = np.mean(single_cam_errors)
            improvement = avg_single_error / error if error > 0 else float('inf')
            print(f"  Average single-camera error: {avg_single_error:.3f}m")
            print(f"  Accuracy improvement: {improvement:.1f}x better with triangulation")

        else:
            print("x Triangulation failed - not enough valid detections")

    except Exception as e:
        print(f"x Triangulation error: {e}")
        import traceback
        traceback.print_exc()

    print("\n=== Demo Complete ===")
    print("\nKey benefits of 5-camera triangulation for tiger detection:")
    print("* Improved accuracy through multi-view consensus")
    print("* Reduced false positives (requires consistent detections)")
    print("* 3D positioning enables occupancy mapping and deviation alerts")
    print("* Better handling of occlusions and partial views")
    print("* Enables calculation of tiger movement trajectories")

if __name__ == "__main__":
    demo_triangulation_concept()