import pytest
from authenticam.video import analyze_video_bytes


def test_video_rejects_empty_bytes():
    with pytest.raises(ValueError, match="empty"):
        analyze_video_bytes(b"", "clip.mp4", None, None)


def test_video_rejects_unsupported_extension():
    with pytest.raises(ValueError, match="Supported video formats"):
        analyze_video_bytes(b"x", "clip.exe", None, None)


def test_video_rejects_oversized_upload():
    with pytest.raises(ValueError, match="200 MB"):
        analyze_video_bytes(b"x" * (200 * 1024 * 1024 + 1), "clip.mp4", None, None)
