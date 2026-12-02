from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ExifTags, ImageChops, ImageEnhance, ImageStat


@dataclass
class Finding:
    name: str
    status: str
    explanation: str
    value: str


@dataclass
class AnalysisResult:
    filename: str
    sha256: str
    image_format: str
    width: int
    height: int
    mode: str
    file_size_bytes: int
    review_priority: str
    review_score: int
    disclaimer: str
    metadata: dict[str, Any]
    metrics: dict[str, Any]
    findings: list[dict[str, str]]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


DISCLAIMER = (
    "Screening result only. These heuristic signals cannot prove that an image is "
    "authentic, manipulated, or AI-generated. Preserve the original and seek expert "
    "review for consequential decisions."
)


def _safe_exif(image: Image.Image) -> dict[str, str]:
    result: dict[str, str] = {}
    try:
        raw = image.getexif()
        for key, value in raw.items():
            label = ExifTags.TAGS.get(key, str(key))
            if isinstance(value, bytes):
                value = value.decode("utf-8", errors="replace")
            result[label] = str(value)[:300]
    except Exception:
        pass
    return result


def _ela_metrics(image: Image.Image, quality: int = 90) -> tuple[float, float, Image.Image]:
    """Compute a visual recompression-difference map; interpret cautiously."""
    rgb = image.convert("RGB")
    buffer = BytesIO()
    rgb.save(buffer, format="JPEG", quality=quality)
    buffer.seek(0)
    recompressed = Image.open(buffer).convert("RGB")
    diff = ImageChops.difference(rgb, recompressed)
    stat = ImageStat.Stat(diff)
    mean = float(sum(stat.mean) / 3.0)
    extrema = diff.getextrema()
    peak = float(max(channel[1] for channel in extrema))
    preview = ImageEnhance.Contrast(diff).enhance(4.0)
    return mean, peak, preview


def _pixel_metrics(image: Image.Image) -> dict[str, float]:
    arr = np.asarray(image.convert("RGB"), dtype=np.float32)
    gray = (0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2])
    # Simple high-pass residual; not a learned manipulation detector.
    padded = np.pad(gray, ((1, 1), (1, 1)), mode="reflect")
    blur = (
        padded[:-2, 1:-1] + padded[2:, 1:-1] +
        padded[1:-1, :-2] + padded[1:-1, 2:]
    ) / 4.0
    residual = gray - blur
    gx = np.abs(np.diff(gray, axis=1))
    gy = np.abs(np.diff(gray, axis=0))
    edge_strength = (float(np.mean(gx)) + float(np.mean(gy))) / 2.0
    return {
        "mean_brightness": round(float(np.mean(gray)), 3),
        "contrast_std": round(float(np.std(gray)), 3),
        "high_pass_residual_std": round(float(np.std(residual)), 3),
        "mean_edge_strength": round(edge_strength, 3),
    }


def analyze_image(file_bytes: bytes, filename: str = "uploaded-image") -> tuple[AnalysisResult, Image.Image]:
    if not file_bytes:
        raise ValueError("The uploaded file is empty.")
    if len(file_bytes) > 20 * 1024 * 1024:
        raise ValueError("File is larger than the 20 MB demo limit.")

    digest = sha256(file_bytes).hexdigest()
    try:
        image = Image.open(BytesIO(file_bytes))
        image.verify()
        image = Image.open(BytesIO(file_bytes))
        image.load()
    except Exception as exc:
        raise ValueError("This file is not a supported or readable image.") from exc

    if image.format not in {"JPEG", "PNG", "WEBP", "BMP", "TIFF"}:
        raise ValueError("Supported formats: JPEG, PNG, WEBP, BMP and TIFF.")
    if image.width * image.height > 30_000_000:
        raise ValueError("Image dimensions exceed the 30-megapixel demo limit.")

    metadata = _safe_exif(image)
    ela_mean, ela_peak, ela_preview = _ela_metrics(image)
    metrics = _pixel_metrics(image)
    metrics.update({
        "ela_mean_difference": round(ela_mean, 3),
        "ela_peak_difference": round(ela_peak, 3),
    })

    findings: list[Finding] = []
    score = 0

    software = metadata.get("Software", "")
    if software:
        findings.append(Finding(
            "Editing software metadata", "CONTEXT",
            "The file contains a Software metadata field. Editing software metadata is not proof of manipulation.",
            software
        ))
        score += 10
    else:
        findings.append(Finding(
            "Editing software metadata", "NO SIGNAL",
            "No Software metadata field was found. Metadata can be removed or altered.",
            "Not present"
        ))

    if image.format == "JPEG":
        if ela_mean >= 10:
            status, explanation, points = "REVIEW", "The recompression difference is relatively strong; this can also occur from normal JPEG compression and image content.", 20
        elif ela_mean >= 5:
            status, explanation, points = "NOTICE", "A moderate recompression difference was measured. This is not specific to tampering.", 10
        else:
            status, explanation, points = "NO STRONG SIGNAL", "The recompression difference is relatively low under this test; this does not establish authenticity.", 0
        score += points
        findings.append(Finding("JPEG recompression difference (ELA)", status, explanation, f"Mean difference: {ela_mean:.2f}"))
    else:
        findings.append(Finding(
            "JPEG recompression difference (ELA)", "LIMITED",
            "ELA is most interpretable on JPEG images. This file was converted for visualization, so the result is not scored.",
            f"Source format: {image.format}"
        ))

    residual = metrics["high_pass_residual_std"]
    if residual < 2.0:
        findings.append(Finding(
            "High-pass residual", "NOTICE",
            "The image has low high-frequency variation. This can result from blur, denoising, resizing or image content.",
            f"Residual standard deviation: {residual:.2f}"
        ))
        score += 5
    else:
        findings.append(Finding(
            "High-pass residual", "MEASURED",
            "High-frequency variation was measured. This statistic alone does not identify a source or manipulation.",
            f"Residual standard deviation: {residual:.2f}"
        ))

    if image.width < 256 or image.height < 256:
        findings.append(Finding(
            "Image resolution", "LIMITATION",
            "Low resolution limits the reliability of visual and forensic inspection.",
            f"{image.width} × {image.height}"
        ))
        score += 5
    else:
        findings.append(Finding(
            "Image resolution", "OK",
            "Resolution is sufficient for this demo's basic screening features.",
            f"{image.width} × {image.height}"
        ))

    score = min(score, 100)
    priority = "HIGH" if score >= 30 else "MODERATE" if score >= 15 else "LOW"

    result = AnalysisResult(
        filename=Path(filename).name,
        sha256=digest,
        image_format=str(image.format),
        width=image.width,
        height=image.height,
        mode=image.mode,
        file_size_bytes=len(file_bytes),
        review_priority=priority,
        review_score=score,
        disclaimer=DISCLAIMER,
        metadata=metadata,
        metrics=metrics,
        findings=[asdict(item) for item in findings],
    )
    return result, ela_preview
