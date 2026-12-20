"""Compose a host preview of the firmware boot screen over boot-pattern.png."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
out = ROOT / ".cache/ui-preview"
base = Image.open(out / "boot-pattern.png").convert("RGBA")
d = ImageDraw.Draw(base, "RGBA")

def font(size):
    for path in ("C:/Windows/Fonts/seguisb.ttf", "C:/Windows/Fonts/arial.ttf"):
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()

cx = cy = 180
for start, end, color in ((218, 318, (119, 243, 224, 230)), (38, 128, (173, 135, 255, 185))):
    d.arc((61, 61, 299, 299), start, end, fill=color, width=4)
d.text((cx, 153), "WAVE", fill=(238, 250, 255, 245), font=font(42), anchor="mm")
d.text((cx, 204), "ORBITAL SYSTEM", fill=(119, 243, 224, 235), font=font(14), anchor="mm")
d.text((cx, 232), "BOOTING DESKTOP", fill=(170, 185, 203, 220), font=font(12), anchor="mm")
d.text((cx, 330), "ESP32-S3  /  360  /  01", fill=(107, 138, 166, 220), font=font(10), anchor="mm")
base.convert("RGB").save(out / "boot-screen-preview.png")
print(out / "boot-screen-preview.png")
