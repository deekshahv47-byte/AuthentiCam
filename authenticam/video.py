from __future__ import annotations

from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

import cv2
import numpy as np
from PIL import Image

VIDEO_EXTENSIONS = {".mp4", ".mov", ".avi", ".mkv", ".webm"}
MAX_VIDEO_BYTES = 200 * 1024 * 1024


def analyze_video_bytes(
    file_bytes: bytes,
    filename: str,
    model: Any,
    device: Any,
    sample_count: int = 12,
    max_faces_per_frame: int = 5,
) -> dict[str, Any]:
    """Sample frames and run the face model. This is triage, not video authentication."""
    if not file_bytes:
        raise ValueError("The uploaded video is empty.")
    if len(file_bytes) > MAX_VIDEO_BYTES:
        raise ValueError("Video exceeds the 200 MB demonstration limit.")
    if Path(filename).suffix.lower() not in VIDEO_EXTENSIONS:
        raise ValueError("Supported video formats: MP4, MOV, AVI, MKV and WEBM.")

    digest = sha256(file_bytes).hexdigest()
    temp_path = None
    cap = None
    try:
        with NamedTemporaryFile(suffix=Path(filename).suffix.lower(), delete=False) as tmp:
            tmp.write(file_bytes)
            temp_path = tmp.name
        cap = cv2.VideoCapture(temp_path)
        if not cap.isOpened():
            raise ValueError("Could not decode this video. Try a standard H.264 MP4.")
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        if frame_count <= 0 or width <= 0 or height <= 0:
            raise ValueError("Video metadata is invalid or the file has no readable frames.")
        duration = frame_count / fps if fps > 0 else None
        sample_count = max(1, min(int(sample_count), 24))
        indices = sorted(set(np.linspace(0, max(frame_count - 1, 0), num=min(sample_count, frame_count), dtype=int).tolist()))
        frames = []
        for frame_index in indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(frame_index))
            ok, frame = cap.read()
            if not ok or frame is None:
                continue
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pil_frame = Image.fromarray(rgb)
            from authenticam.deepfake_model import predict_face_deepfake
            prediction = predict_face_deepfake(pil_frame, model, device, max_faces=max_faces_per_frame)
            frames.append({
                "frame_index": int(frame_index),
                "timestamp_seconds": round(frame_index / fps, 3) if fps > 0 else None,
                "status": prediction["status"],
                "face_count": prediction["face_count"],
                "fake_score": prediction["image_fake_score"],
                "prediction": prediction["prediction"],
            })
        analyzed = [f for f in frames if f["fake_score"] is not None]
        if not analyzed:
            status = "NO_FACES_DETECTED"
            mean_score = max_score = None
            prediction = None
        else:
            scores = [float(f["fake_score"]) for f in analyzed]
            mean_score = round(float(np.mean(scores)), 6)
            max_score = round(float(np.max(scores)), 6)
            status = "ANALYZED"
            prediction = "REVIEW-FLAGGED" if max_score >= 0.5 else "NO-STRONG-MODEL-SIGNAL"
        return {
            "status": status,
            "filename": Path(filename).name,
            "sha256": digest,
            "container_format": Path(filename).suffix.lower().lstrip("."),
            "duration_seconds": round(duration, 3) if duration is not None else None,
            "fps": round(fps, 3) if fps else None,
            "width": width,
            "height": height,
            "total_frames_reported": frame_count,
            "sampled_frames": len(frames),
            "frames_with_faces": len(analyzed),
            "mean_frame_fake_score": mean_score,
            "maximum_frame_fake_score": max_score,
            "screening_label": prediction,
            "frames": frames,
            "model_id": "Xicor9/efficientnet-b0-ffpp-c23",
            "model_revision": "21aebf2d1c8a7ba85eb61734884c50c877c38ea3",
            "notice": (
                "Sampled-frame face-manipulation screening only. Sparse frame sampling can miss events; "
                "the model is trained on FaceForensics++ C23 and may not generalize to all deepfake methods. "
                "Scores are uncalibrated and do not establish that a video is authentic or manipulated."
            ),
        }
    finally:
        if cap is not None:
            cap.release()
        if temp_path:
            Path(temp_path).unlink(missing_ok=True)
