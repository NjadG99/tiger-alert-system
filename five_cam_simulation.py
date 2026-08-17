#!/usr/bin/env python
# five_cam_simulation.py
# Simulates 5 cameras, runs tiger detection on each stream,
# fuses the detections with a DetectionFuser, and shows the results.
#
# Requirements: same as combined_tiger_detection.py
#   pip install torch torchvision opencv-python ultralytics numpy pillow
#
# Model files expected in the same directory:
#   best.pt                     # YOLO tiger detector
#   best_embedding_model.pt    # Embedding model (ResNet50 + projection)
#   tiger_gallery_embeddings.pt# Optional but recommended
#
# ----------------------------------------------------------------------
# -------------------------- IMPORTS & GLOBALS -------------------------
# ----------------------------------------------------------------------
import os, sys, time, threading, cv2, numpy as np
from pathlib import Path
from collections import deque

from ultralytics import YOLO
from torchvision.models import resnet50
import torchvision.transforms as T
from PIL import Image
import torch

# Make sure the project folder is on the path so we can import our own modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# ----------------------------------------------------------------------
# -------------------------- USER SETTINGS -----------------------------
# ----------------------------------------------------------------------
# ---- Video sources ---------------------------------------------------
# You can mix webcam indices (0,1,2,...) and video file paths.
# For a simulation with one file and time‑offsets, use the same path
# for all entries and set START_OFFSET_SECONDS accordingly.
VIDEO_SOURCES = [
    "sample_tiger.mp4",   # camera 0
    "sample_tiger.mp4",   # camera 1 (starts 2 s later)
    "sample_tiger.mp4",   # camera 2 (starts 4 s later)
    "sample_tiger.mp4",   # camera 3 (starts 6 s later)
    "sample_tiger.mp4",   # camera 4 (starts 8 s later)
]

# If you prefer to use different files, just replace the entries above,
# e.g. ["cam0.mp4","cam1.mp4","cam2.mp4","cam3.mp4","cam4.mp4"]

# If you want to use webcams instead of files, use integers:
# VIDEO_SOURCES = [0, 1, 2, 3, 4]

# Time offset (seconds) for each source when the source is a video file.
# Ignored for webcam indices.
START_OFFSET_SECONDS = [0, 2, 4, 6, 8]   # must be same length as VIDEO_SOURCES

# ---- Detection / verification thresholds -----------------------------
YOLO_CONFIDENCE_THRESHOLD = 0.25      # lower = more detections (more false positives)
SIMILARITY_THRESHOLD      = 0.35      # tiger if max cosine similarity >= this

# ---- Fusion parameters -----------------------------------------------
# These are the same arguments you would pass to DetectionFuser.
FUSER_HISTORY_LENGTH   = 15          # how many frames to keep for temporal filtering
FUSER_MIN_CONSECUTIVE  = 3           # need this many consecutive detections to be "confirmed"
FUSER_CONF_THRESH      = 0.6         # average confidence needed for confirmation
FUSER_POS_THRESH_M     = 1.0         # max position change (meters) to associate detections across frames
FUSER_VEL_THRESH_MPS   = 2.0         # max velocity (m/s) to consider a track plausible

# ---- Display options -------------------------------------------------
SHOW_INDIVIDUAL_VIEWS = True   # show each camera's raw feed with boxes
SHOW_FUSED_VIEW       = True   # show a single window with fused detections (2‑D boxes)
SAVE_SCREENSHOTS      = False  # set True to write a PNG when a tiger is confirmed
SAVE_DIR              = Path("five_cam_screenshots")
# ----------------------------------------------------------------------
# -------------------------- LOAD MODELS -------------------------------
# ----------------------------------------------------------------------
if torch.cuda.is_available():
    DEVICE = torch.device('cuda')
    print(f"[Main] Using device: {DEVICE} (GPU: {torch.cuda.get_device_name(0)})")
    # Optional: speed up cuDNN
    torch.backends.cudnn.benchmark = True
else:
    sys.exit("ERROR: CUDA-enabled PyTorch not detected. Please install torch with CUDA support "
             "(e.g., pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118) "
             "and ensure your NVIDIA drivers are up to date.")

# YOLO
if not os.path.exists("best.pt"):
    sys.exit("ERROR: best.pt not found – put your YOLO tiger detector here.")
yolo_model = YOLO("best.pt")
print("[Main] YOLO model loaded.")

# Embedding model
if not os.path.exists("best_embedding_model.pt"):
    sys.exit("ERROR: best_embedding_model.pt not found.")
emb_ckpt = torch.load("best_embedding_model.pt", map_location=DEVICE)
backbone = resnet50(pretrained=False)
bb_state = {k.replace('backbone.', ''): v
            for k, v in emb_ckpt['model_state'].items()
            if k.startswith('backbone.')}
backbone.load_state_dict(bb_state, strict=False)
backbone.fc = torch.nn.Identity()
backbone.to(DEVICE).eval()
embed_w = emb_ckpt['model_state']['embed.weight']
embed_b = emb_ckpt['model_state']['embed.bias']
embed = torch.nn.Linear(embed_w.shape[1], embed_w.shape[0]).to(DEVICE)
embed.weight = torch.nn.Parameter(embed_w)
embed.bias   = torch.nn.Parameter(embed_b)
embed.eval()
IMG_SIZE = emb_ckpt['img_size']
embed_transform = T.Compose([
    T.Resize((IMG_SIZE, IMG_SIZE)),
    T.ToTensor(),
    T.Normalize(mean=[0.485, 0.456, 0.406],
                std =[0.229, 0.224, 0.225])
])
print(f"[Main] Embedding model loaded (expects {IMG_SIZE}x{IMG_SIZE}).")

# Tiger gallery (optional)
if os.path.exists("tiger_gallery_embeddings.pt"):
    gallery_data = torch.load("tiger_gallery_embeddings.pt", map_location='cpu')
    gallery_embs = gallery_data['embeddings']          # Tensor [N,256]
    gallery_norm = gallery_embs / (gallery_embs.norm(dim=1, keepdim=True) + 1e-10)
    gallery_norm = gallery_norm.cpu().numpy()
    print(f"[Main] Tiger gallery loaded: {gallery_norm.shape[0]} vectors")
else:
    gallery_norm = None
    print("[Main] Warning: tiger gallery not found – will show embedding norm instead of tiger/object label.")

# ----- Helper functions (same as in combined script) -----------------
def get_embedding(pil_img: Image.Image) -> np.ndarray:
    """Return L2‑normalized 256‑D embedding for a PIL image."""
    img_t = embed_transform(pil_img).unsqueeze(0).to(DEVICE)   # [1,3,H,W]
    with torch.no_grad():
        feats = backbone(img_t)          # [1,2048]
        emb   = embed(feats)             # [1,256]
    emb = emb.squeeze(0).cpu().numpy()
    emb = emb / (np.linalg.norm(emb) + 1e-10)
    return emb

def verify_tiger(embedding: np.ndarray):
    """Return (is_tiger_bool, similarity_score)."""
    if gallery_norm is None:
        # No gallery → we cannot decide tiger/object; just return norm as pseudo‑score.
        return False, np.linalg.norm(embedding)
    sims = np.dot(embedding, gallery_norm.T)
    max_sim = float(np.max(sims))
    return max_sim >= SIMILARITY_THRESHOLD, max_sim

# ----- DetectionFuser (lightweight version) --------------------------
class TigerTrack:
    def __init__(self, tiger_id, init_pos, init_ts, init_conf):
        self.tiger_id = tiger_id
        self.positions = deque([init_pos.copy()], maxlen=30)
        self.timestamps = deque([init_ts], maxlen=30)
        self.confs = deque([init_conf], maxlen=30)
        self.missed = 0
        self.consecutive = 1
        self.avg_conf = init_conf
        self.velocity = np.zeros(3)
        self.last_update = init_ts

    def add(self, pos, ts, conf):
        self.positions.append(pos.copy())
        self.timestamps.append(ts)
        self.confs.append(conf)
        self.consecutive += 1
        # running average for confidence
        alpha = 0.1
        self.avg_conf = alpha * conf + (1 - alpha) * self.avg_conf
        if len(self.positions) >= 2:
            dt = self.timestamps[-1] - self.timestamps[-2]
            if dt > 0:
                self.velocity = (self.positions[-1] - self.positions[-2]) / dt
                self.last_update = self.timestamps[-1]

    def predict(self, ts):
        if len(self.positions) < 1:
            return np.zeros(3)
        dt = ts - self.timestamps[-1]
        return self.positions[-1] + self.velocity * dt

    def is_confirmed(self, min_consecutive, conf_thresh):
        return (self.consecutive >= min_consecutive and
                self.avg_conf >= conf_thresh)

    def smoothed(self):
        if len(self.positions) == 0:
            return np.zeros(3)
        if len(self.positions) == 1:
            return self.positions[0]
        # exponential weighting, more weight on recent
        w = np.exp(np.linspace(-1, 0, len(self.positions)))
        w = w / w.sum()
        pos_arr = np.array(list(self.positions))
        return np.average(pos_arr, axis=0, weights=w)

class DetectionFuser:
    def __init__(self, history_length=15,
                 min_consecutive=3,
                 conf_thresh=0.6,
                 pos_thresh_m=1.0,
                 vel_thresh_mps=2.0):
        self.history_length = history_length
        self.min_consecutive = min_consecutive
        self.conf_thresh = conf_thresh
        self.pos_thresh_m = pos_thresh_m
        self.vel_thresh_mps = vel_thresh_mps

        self.tracks = {}          # tiger_id -> TigerTrack
        self.next_id = 0
        self.frame_count = 0
        self.total_det = 0
        self.conf_det = 0

    def update(self, detections, timestamp):
        """
        detections: list of (camera_id, point_2d_np, confidence)
        Returns list of confirmed tiger dicts:
            {'tiger_id': int, 'point_2d': np.ndarray, 'confidence': float}
        """
        self.frame_count += 1
        self.total_det += len(detections)

        # 1) Associate detections with existing tracks (simple nearest‑neighbor in 2‑D)
        used_tracks = set()
        assigned = []   # list of (tiger_id, detection)

        for det in detections:
            cam_id, pt2d, conf = det
            best_id = None
            best_dist = 1e9
            for tid, track in self.tracks.items():
                if track.missed > 0:
                    continue
                pred = track.predict(timestamp)[:2]   # we only have 2‑D here
                d = np.linalg.norm(pred - pt2d)
                if d < best_dist:
                    best_dist = d
                    best_id = tid
            if best_id is not None and best_dist < self.pos_thresh_m:
                assigned.append((best_id, det))
                used_tracks.add(best_id)

        # 2) Update matched tracks, create new ones for unmatched detections
        new_tracks = {}
        for tid, track in self.tracks.items():
            if tid in used_tracks:
                # will be updated below
                continue
            track.missed += 1
            if track.missed > self.history_length // 2:
                # drop stale track
                continue
            new_tracks[tid] = track   # keep it alive

        # Process assignments
        for tid, det in assigned:
            cam_id, pt2d, conf = det
            track = self.tracks[tid]
            # Convert 2‑D detection to a dummy 3‑D point (z=0) – the fuser only
            # needs a placeholder for its internal kinematics; the real 3‑D
            # position will come from triangulation later if you have it.
            dummy_3d = np.array([pt2d[0], pt2d[1], 0.0])
            track.add(dummy_3d, timestamp, conf)
            # keep track in the dictionary (already there)
        # 3) Create tracks for all detections (simple approach)
        for det in detections:
            cam_id, pt2d, conf = det
            # new track
            tid = self.next_id
            self.next_id += 1
            dummy_3d = np.array([pt2d[0], pt2d[1], 0.0])
            new_tracks[tid] = TigerTrack(tid, dummy_3d, timestamp, conf)

        self.tracks = new_tracks

        # 4) Build list of confirmed tigers to return
        confirmed = []
        for tid, track in self.tracks.items():
            if track.is_confirmed(self.min_consecutive, self.conf_thresh):
                # Use the smoothed 2‑D position as the best estimate
                smoothed_2d = track.smoothed()[:2]
                confirmed.append({
                    'tiger_id': tid,
                    'point_2d': smoothed_2d,
                    'confidence': track.avg_conf
                })
                self.conf_det += 1
        return confirmed

    def stats(self):
        return {
            'frames': self.frame_count,
            'total_detections': self.total_det,
            'confirmed_detections': self.conf_det,
            'active_tracks': sum(1 for t in self.tracks.values() if t.missed == 0),
            'total_tracks': len(self.tracks)
        }

# ----- Thread‑safe queue for passing frames from capture to processing ----
from queue import Queue, Empty

class VideoCaptureThread:
    """Grabs frames from a source and puts them into a thread‑safe queue."""
    def __init__(self, src_id, source, start_offset_sec=0.0):
        self.src_id = src_id
        self.source = source
        self.start_offset = start_offset_sec
        self.frame_q = Queue(maxsize=2)
        self.running = False
        self.thread = None
        self.cap = None
        self.latest_frame = None
        self.latest_ts = 0.0

    def start(self):
        self.running = True
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join(timeout=1.0)
        if self.cap:
            self.cap.release()

    def _loop(self):
        self.cap = cv2.VideoCapture(self.source)
        if not self.cap.isOpened():
            print(f"[Cam{self.src_id}] ERROR: cannot open {self.source}")
            self.running = False
            return

        # Apply start offset if the source is a file
        if isinstance(self.source, str) and os.path.isfile(self.source):
            fps = self.cap.get(cv2.CAP_PROP_FPS) or 30.0
            start_frame = int(self.start_offset * fps)
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame)
            print(f"[Cam{self.src_id}] Starting at offset {self.start_offset}s "
                  f"(≈ frame {start_frame})")

        while self.running:
            ret, frame = self.cap.read()
            if not ret:
                # End of file → loop back to beginning (useful for demo)
                if isinstance(self.source, str) and os.path.isfile(self.source):
                    self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    continue
                else:
                    print(f"[Cam{self.src_id}] Warning: empty frame")
                    time.sleep(0.01)
                    continue
            self.latest_frame = frame.copy()
            self.latest_ts = time.time()
            try:
                self.frame_q.put_nowait((frame.copy(), time.time()))
            except:
                pass   # drop frame if queue full

        if self.cap:
            self.cap.release()

    def get_latest(self, timeout=0.1):
        try:
            return self.frame_q.get(timeout=timeout)
        except Empty:
            return None, None

# ----- Main simulation routine -----------------------------------------
def main():
    print("=== 5‑Camera Tiger Detection Simulation ===")
    print(f"Sources: {VIDEO_SOURCES}")
    print(f"Start offsets (s): {START_OFFSET_SECONDS}")
    print(f"YOLO conf: {YOLO_CONFIDENCE_THRESHOLD}")
    print(f"Similarity threshold: {SIMILARITY_THRESHOLD}")
    print(f"Fuser: hist={FUSER_HISTORY_LENGTH}, min_consec={FUSER_MIN_CONSECUTIVE}, "
          f"conf_thresh={FUSER_CONF_THRESH}, pos_thresh={FUSER_POS_THRESH_M}m, "
          f"vel_thresh={FUSER_VEL_THRESH_MPS}m/s")

    # Create capture threads
    caps = []
    for i, (src, off) in enumerate(zip(VIDEO_SOURCES, START_OFFSET_SECONDS)):
        cap = VideoCaptureThread(i, src, start_offset_sec=off)
        cap.start()
        caps.append(cap)
        print(f"[Main] Started capture thread {i} → {src}")

    # Create a DetectionFuser (shared across all cameras)
    fuser = DetectionFuser(
        history_length=FUSER_HISTORY_LENGTH,
        min_consecutive=FUSER_MIN_CONSECUTIVE,
        conf_thresh=FUSER_CONF_THRESH,
        pos_thresh_m=FUSER_POS_THRESH_M,
        vel_thresh_mps=FUSER_VEL_THRESH_MPS
    )

    # Prepare display windows
    if SHOW_INDIVIDUAL_VIEWS:
        for i in range(len(VIDEO_SOURCES)):
            cv2.namedWindow(f'Cam {i}', cv2.WINDOW_NORMAL)
            cv2.resizeWindow(f'Cam {i}', 320, 240)
    if SHOW_FUSED_VIEW:
        cv2.namedWindow('Fused Detections', cv2.WINDOW_NORMAL)
        cv2.resizeWindow('Fused Detections', 640, 480)

    if SAVE_SCREENSHOTS:
        SAVE_DIR.mkdir(parents=True, exist_ok=True)

    frame_counter = 0
    start_time = time.time()
    try:
        while True:
            loop_start = time.time()
            frame_counter += 1

            # Grab the latest frame from each camera
            all_frames = []          # list of (cam_id, frame, timestamp)
            all_detections = []      # list of (cam_id, point_2d, confidence)
            per_cam_boxes = {}       # cam_id -> list of ((x1,y1,x2,y2), conf, label, color)

            for cap in caps:
                frame, ts = cap.get_latest(timeout=0.01)
                if frame is None:
                    continue
                all_frames.append((cap.src_id, frame, ts))

                # ---- YOLO detection on this frame ----
                results = yolo_model(frame, conf=YOLO_CONFIDENCE_THRESHOLD)[0]
                boxes = results.boxes.data.cpu().numpy() if len(results.boxes) else np.empty((0,6))

                cam_boxes = []
                for box in boxes:
                    x1, y1, x2, y2, conf, cls = box
                    x1, y1, x2, y2 = map(int, (x1, y1, x2, y2))
                    h, w = frame.shape[:2]
                    x1, y1 = max(0, x1), max(0, y1)
                    x2, y2 = min(w, x2), min(h, y2)
                    if x2 <= x1 or y2 <= y1:
                        continue

                    # Crop & embed
                    crop = frame[y1:y2, x1:x2]
                    if crop.size == 0:
                        continue
                    try:
                        pil_crop = Image.fromarray(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB))
                    except Exception:
                        continue
                    emb = get_embedding(pil_crop)
                    is_tiger, similarity = verify_tiger(emb)

                    if gallery_norm is not None:
                        label = f'Tiger {similarity:.2f}' if is_tiger else f'Object {similarity:.2f}'
                        color = (0, 255, 0) if is_tiger else (0, 0, 255)
                    else:
                        label = f'Norm {np.linalg.norm(emb):.2f}'
                        color = (255, 255, 0)   # yellow when no gallery

                    # Store for drawing
                    cam_boxes.append(((x1, y1, x2, y2), conf, label, color))

                    # Add to detection list for the fuser (use centre point)
                    cx = (x1 + x2) / 2.0
                    cy = (y1 + y2) / 2.0
                    all_detections.append((cap.src_id, np.array([cx, cy]), float(conf)))

                per_cam_boxes[cap.src_id] = cam_boxes

            # ---- Update fuser with detections from all cameras ----
            if all_detections:
                confirmed = fuser.update(all_detections, time.time())
            else:
                confirmed = []

            # ---- Drawing ------------------------------------------------
            if SHOW_INDIVIDUAL_VIEWS:
                for cam_id, frame, _ in all_frames:
                    disp = frame.copy()
                    for (bbox, conf, label, color) in per_cam_boxes.get(cam_id, []):
                        x1, y1, x2, y2 = bbox
                        cv2.rectangle(disp, (x1, y1), (x2, y2), color, 2)
                        # label background
                        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
                        cv2.rectangle(disp,
                                      (x1, y1 - th - 10),
                                      (x1 + tw, y1),
                                      color, -1)
                        cv2.putText(disp, label, (x1, y1 - 8),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                                    (255, 255, 255), 2)
                    # overlay cam id and fps
                    cv2.putText(disp, f'Cam {cam_id}', (10, 30),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)
                    cv2.imshow(f'Cam {cam_id}', disp)

            if SHOW_FUSED_VIEW and confirmed:
                # Create a blank canvas (you could also just show the first camera's frame)
                disp = np.zeros((480, 640, 3), dtype=np.uint8)
                # Draw each confirmed tiger as a circle with its ID
                for det in confirmed:
                    cid = det['tiger_id']
                    pt = det['point_2d']
                    conf = det['confidence']
                    # scale to display size (assuming original frame width 640)
                    cx = int(pt[0])
                    cy = int(pt[1])
                    radius = int(10 + 20 * conf)   # size grows with confidence
                    color = (0, 255, 0) if conf >= 0.7 else (0, 255, 255)
                    cv2.circle(disp, (cx, cy), radius, color, 2)
                    cv2.putText(disp, f'T{cid}', (cx + radius + 2, cy + 5),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                                    (255,255,255), 2)
                cv2.putText(disp, f'Fused tracks: {len(confirmed)}',
                            (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8,
                            (255,255,255), 2)
                cv2.imshow('Fused Detections', disp)

            # ---- Save screenshot on confirmed tiger (optional) ----
            if SAVE_SCREENSHOTS and confirmed:
                ts = time.strftime('%Y%m%d_%H%M%S')
                fname = SAVE_DIR / f'fused_{ts}_{frame_counter:06d}.png'
                # save the fused view if we have it, else the first camera's frame
                img_to_save = disp if SHOW_FUSED_VIEW and confirmed else all_frames[0][1]
                cv2.imwrite(str(fname), img_to_save)
                print(f"[{ts}] Saved fused screenshot → {fname.name}")

            # ---- Keyboard handling ----
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                print("[Main] Quit requested")
                break
            elif key == ord('s'):
                # save a manual snapshot of the first camera's view
                if all_frames:
                    ts = time.strftime('%Y%m%d_%H%M%S')
                    fname = SAVE_DIR / f'manual_{ts}_{frame_counter:06d}.jpg'
                    cv2.imwrite(str(fname), all_frames[0][1])
                    print(f"[{ts}] Manual snapshot saved → {fname.name}")

            # ---- FPS throttling (optional) ----
            # Uncomment the next two lines if you want to cap the loop to ~30 FPS
            # elapsed = time.time() - loop_start
            # if elapsed < 1/30: time.sleep(1/30 - elapsed)

    except KeyboardInterrupt:
        print("\n[Main] Interrupted by user")
    finally:
        # Cleanup
        for cap in caps:
            cap.stop()
        cv2.destroyAllWindows()
        elapsed = time.time() - start_time
        print(f"[Main] Finished. Processed {frame_counter} frames in {elapsed:.2f}s "
              f"({frame_counter/elapsed if elapsed>0 else 0:.1f} FPS)")
        print(f"[Main] Fuser stats: {fuser.stats()}")

if __name__ == '__main__':
    main()