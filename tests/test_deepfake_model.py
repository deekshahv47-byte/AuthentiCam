import numpy as np
import torch
from PIL import Image
import authenticam.deepfake_model as dm


class FakeModel:
    def __call__(self, batch):
        # Fixed logits, enough to verify the integration contract.
        return torch.tensor([[0.0, 2.0]] * batch.shape[0])


def test_no_face_returns_no_face_status(monkeypatch):
    monkeypatch.setattr(dm, "_face_crops", lambda image, max_faces=10: [])
    result = dm.predict_face_deepfake(Image.new("RGB", (300, 300)), FakeModel(), torch.device("cpu"))
    assert result["status"] == "NO_FACE_DETECTED"
    assert result["face_count"] == 0


def test_detected_face_returns_fake_score(monkeypatch):
    crop = Image.new("RGB", (120, 120), "white")
    monkeypatch.setattr(dm, "_face_crops", lambda image, max_faces=10: [(crop, [20, 30, 100, 100])])
    result = dm.predict_face_deepfake(Image.new("RGB", (300, 300)), FakeModel(), torch.device("cpu"))
    assert result["status"] == "ANALYZED"
    assert result["face_count"] == 1
    assert result["prediction"] == "FAKE-LIKE"
    assert result["image_fake_score"] > 0.5
