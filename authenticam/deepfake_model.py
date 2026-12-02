"""Face-crop deepfake inference using the published EfficientNet-B0 FF++ C23 checkpoint.

This is a research/education integration. The upstream model card reports its own
metrics; this module does not claim those metrics have been independently reproduced.
"""
from __future__ import annotations

from pathlib import Path
from hashlib import sha256
from typing import Any

import cv2
import numpy as np
from PIL import Image

MODEL_REPO_ID = "Xicor9/efficientnet-b0-ffpp-c23"
MODEL_REVISION = "21aebf2d1c8a7ba85eb61734884c50c877c38ea3"
MODEL_FILENAME = "efficientnet_b0_ffpp_c23.pth"
MODEL_CARD_URL = f"https://huggingface.co/{MODEL_REPO_ID}"
MODEL_CACHE = Path("models") / "authenticam"

MODEL_NOTICE = (
    "Research/education model trained on FaceForensics++ C23. Its output is an "
    "uncalibrated model score, not proof or a forensic conclusion. The model card "
    "reports frame-level metrics on its evaluation setup; performance may change "
    "on other datasets, generators, compression levels and image sources."
)


def load_deepfake_model(cache_dir: str | Path = MODEL_CACHE):
    """Download a pinned checkpoint from Hugging Face and load it safely on CPU/GPU."""
    import torch
    from torch import nn
    from torchvision import models
    from huggingface_hub import hf_hub_download

    cache_path = Path(cache_dir)
    cache_path.mkdir(parents=True, exist_ok=True)
    weights_path = hf_hub_download(
        repo_id=MODEL_REPO_ID,
        filename=MODEL_FILENAME,
        revision=MODEL_REVISION,
        cache_dir=str(cache_path),
    )

    model = models.efficientnet_b0(weights=None)
    model.classifier[1] = nn.Linear(model.classifier[1].in_features, 2)
    try:
        state_dict = torch.load(weights_path, map_location="cpu", weights_only=True)
    except TypeError:  # compatibility with older torch releases
        state_dict = torch.load(weights_path, map_location="cpu")
    if isinstance(state_dict, dict) and "state_dict" in state_dict:
        state_dict = state_dict["state_dict"]
    if isinstance(state_dict, dict) and state_dict and all(k.startswith("module.") for k in state_dict):
        state_dict = {k.removeprefix("module."): v for k, v in state_dict.items()}
    model.load_state_dict(state_dict, strict=True)
    # Record the exact checkpoint bytes used for reproducibility.
    model.checkpoint_sha256 = sha256(Path(weights_path).read_bytes()).hexdigest()
    model.model_revision = MODEL_REVISION

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)
    model.eval()
    return model, device


def _face_detector():
    cascade_path = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
    detector = cv2.CascadeClassifier(str(cascade_path))
    if detector.empty():
        raise RuntimeError("OpenCV frontal-face detector could not be loaded.")
    return detector


def _face_crops(image: Image.Image, max_faces: int = 10):
    rgb = np.asarray(image.convert("RGB"))
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    detector = _face_detector()
    boxes = detector.detectMultiScale(
        gray, scaleFactor=1.1, minNeighbors=5, minSize=(64, 64)
    )
    h, w = rgb.shape[:2]
    crops = []
    for x, y, fw, fh in sorted(boxes, key=lambda b: int(b[2]) * int(b[3]), reverse=True)[:max_faces]:
        # Expand the detected face crop slightly to retain context around the face.
        mx, my = int(fw * 0.18), int(fh * 0.18)
        x1, y1 = max(0, int(x) - mx), max(0, int(y) - my)
        x2, y2 = min(w, int(x + fw) + mx), min(h, int(y + fh) + my)
        crops.append((Image.fromarray(rgb[y1:y2, x1:x2]), [int(x), int(y), int(fw), int(fh)]))
    return crops


def predict_face_deepfake(image: Image.Image, model: Any, device: Any, max_faces: int = 10) -> dict[str, Any]:
    """Classify detected face crops. Class indices follow the upstream model card: 0 real, 1 fake."""
    import torch

    faces = _face_crops(image, max_faces=max_faces)
    if not faces:
        return {
            "status": "NO_FACE_DETECTED",
            "model_id": MODEL_REPO_ID,
            "model_revision": MODEL_REVISION,
            "checkpoint_sha256": getattr(model, "checkpoint_sha256", None),
            "task": "FaceForensics++-style manipulated-face screening",
            "face_count": 0,
            "faces": [],
            "image_fake_score": None,
            "prediction": None,
            "score_interpretation": "No face crop was detected; the model was not run.",
            "notice": MODEL_NOTICE,
            "model_card_url": MODEL_CARD_URL,
        }

    batch = []
    for crop, _ in faces:
        resized = crop.convert("RGB").resize((224, 224), Image.Resampling.BILINEAR)
        arr = np.asarray(resized, dtype=np.float32) / 255.0
        batch.append(torch.from_numpy(arr).permute(2, 0, 1))
    tensor = torch.stack(batch).to(device)

    with torch.inference_mode():
        logits = model(tensor)
        probabilities = torch.softmax(logits, dim=1)[:, 1].detach().cpu().numpy().tolist()

    per_face = []
    for index, ((_, bbox), score) in enumerate(zip(faces, probabilities), start=1):
        per_face.append({
            "face_index": index,
            "bbox_xywh": bbox,
            "fake_score": round(float(score), 6),
            "prediction_at_0_5": "FAKE-LIKE" if score >= 0.5 else "REAL-LIKE",
        })

    mean_score = float(np.mean(probabilities))
    return {
        "status": "ANALYZED",
        "model_id": MODEL_REPO_ID,
        "model_revision": MODEL_REVISION,
        "checkpoint_sha256": getattr(model, "checkpoint_sha256", None),
        "task": "FaceForensics++-style manipulated-face screening",
        "face_count": len(per_face),
        "faces": per_face,
        "image_fake_score": round(mean_score, 6),
        "prediction": "FAKE-LIKE" if mean_score >= 0.5 else "REAL-LIKE",
        "score_interpretation": (
            "Mean softmax score for the model's fake class across detected faces. "
            "This score is not calibrated as a real-world probability. The 0.5 label "
            "is a demonstration threshold, not a validated operational threshold."
        ),
        "notice": MODEL_NOTICE,
        "model_card_url": MODEL_CARD_URL,
    }
