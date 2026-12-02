"""Evaluation helpers for a labeled, independently held-out face-image folder."""
from __future__ import annotations
from pathlib import Path
from typing import Any
import numpy as np
from PIL import Image
from sklearn.metrics import (accuracy_score, average_precision_score, confusion_matrix,
                             f1_score, precision_score, recall_score, roc_auc_score)
from authenticam.deepfake_model import predict_face_deepfake

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def evaluate_labeled_folders(root: str | Path, model: Any, device: Any, threshold: float = 0.5):
    """Expected layout: root/real/* and root/fake/*. Use only a leakage-controlled holdout."""
    root = Path(root)
    y_true, y_score, skipped = [], [], []
    for label_name, label in (("real", 0), ("fake", 1)):
        folder = root / label_name
        if not folder.exists():
            raise FileNotFoundError(f"Missing class folder: {folder}")
        for path in sorted(folder.rglob("*")):
            if path.suffix.lower() not in IMAGE_EXTS:
                continue
            try:
                with Image.open(path) as im:
                    result = predict_face_deepfake(im.copy(), model, device)
                if result["status"] != "ANALYZED":
                    skipped.append({"file": str(path), "reason": "no face detected"})
                    continue
                y_true.append(label)
                y_score.append(float(result["image_fake_score"]))
            except Exception as exc:
                skipped.append({"file": str(path), "reason": str(exc)})

    if len(y_true) < 2 or len(set(y_true)) < 2:
        raise ValueError("Need at least one successfully analyzed image in each class.")
    y_pred = [int(s >= threshold) for s in y_score]
    metrics = {
        "samples_evaluated": len(y_true),
        "skipped_count": len(skipped),
        "threshold": threshold,
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_true, y_score)),
        "average_precision": float(average_precision_score(y_true, y_score)),
        "confusion_matrix_tn_fp_fn_tp": confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel().tolist(),
    }
    return metrics, skipped
