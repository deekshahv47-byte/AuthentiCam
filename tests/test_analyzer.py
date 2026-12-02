from io import BytesIO
from PIL import Image
import pytest

from authenticam.analyzer import analyze_image


def make_image(fmt="PNG", size=(320, 240)):
    image = Image.new("RGB", size, (120, 80, 160))
    buf = BytesIO()
    image.save(buf, format=fmt)
    return buf.getvalue()


def test_png_analysis_returns_hash_and_dimensions():
    result, preview = analyze_image(make_image(), "test.png")
    assert len(result.sha256) == 64
    assert result.width == 320
    assert result.height == 240
    assert result.image_format == "PNG"
    assert preview.size == (320, 240)
    assert result.review_priority in {"LOW", "MODERATE", "HIGH"}


def test_jpeg_analysis_includes_ela():
    result, _ = analyze_image(make_image("JPEG"), "test.jpg")
    assert "ela_mean_difference" in result.metrics
    assert any("ELA" in item["name"] for item in result.findings)


def test_rejects_empty_file():
    with pytest.raises(ValueError):
        analyze_image(b"", "empty.png")


def test_rejects_non_image():
    with pytest.raises(ValueError):
        analyze_image(b"not an image", "bad.png")


def test_rejects_oversized_file():
    with pytest.raises(ValueError):
        analyze_image(b"x" * (20 * 1024 * 1024 + 1), "large.png")
