"""Create clearly synthetic demo images for testing the UI. Not real forensic evidence."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

out = Path("sample_media")
out.mkdir(exist_ok=True)

img = Image.new("RGB", (900, 600), "#dbeafe")
draw = ImageDraw.Draw(img)
draw.rectangle((0, 390, 900, 600), fill="#86a789")
draw.ellipse((620, 70, 790, 240), fill="#fbbf24")
draw.rectangle((250, 250, 570, 470), fill="#64748b")
draw.polygon([(220, 260), (410, 110), (600, 260)], fill="#334155")
draw.rectangle((370, 330, 450, 470), fill="#f8fafc")
draw.text((35, 30), "SYNTHETIC DEMO IMAGE — NOT A PHOTOGRAPH", fill="#111827")
img.save(out / "synthetic_scene.png")

# A second synthetic file is intentionally re-saved as JPEG to demonstrate the ELA tab.
img.save(out / "synthetic_scene.jpg", quality=82)
print("Created sample_media/synthetic_scene.png and synthetic_scene.jpg")
