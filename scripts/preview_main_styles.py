"""Render four 360x360 main-screen art directions for the round display.

The patterns are deliberately CSS-like: radial gradients, repeating diagonal
lines, dot grids and soft mesh glows. They are a review board, while the
firmware keeps the selected texture in a static LVGL image resource.
"""
from pathlib import Path
import math

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / ".cache/ui-preview"
OUT.mkdir(parents=True, exist_ok=True)
SIZE = 360

ICONS = [
    ("settings", "设置"),
    ("clock", "时钟"),
    ("network", "网络"),
]

def text(draw, xy, value, size, fill, anchor="mm"):
    # Use the default font so the board stays portable on Windows CI.
    draw.text(xy, value, fill=fill, anchor=anchor)

def circle_mask():
    mask = Image.new("L", (SIZE, SIZE), 0)
    ImageDraw.Draw(mask).ellipse((4, 4, SIZE - 5, SIZE - 5), fill=255)
    return mask

def panel_base(kind):
    image = Image.new("RGB", (SIZE, SIZE), (5, 10, 24))
    px = image.load()
    for y in range(SIZE):
        for x in range(SIZE):
            dx, dy = x - 180, y - 180
            r = math.sqrt(dx * dx + dy * dy) / 255.0
            if kind == "orbital":
                glow = max(0.0, 1.0 - r) ** 2
                px[x, y] = (5 + int(7 * glow), 11 + int(18 * glow), 27 + int(34 * glow))
            elif kind == "blueprint":
                px[x, y] = (4 + int(4 * max(0, 1 - r)), 13 + int(12 * max(0, 1 - r)), 29 + int(34 * max(0, 1 - r)))
            elif kind == "prism":
                px[x, y] = (12 + int(13 * max(0, 1 - r)), 8 + int(8 * max(0, 1 - r)), 27 + int(29 * max(0, 1 - r)))
            else:
                cyan = math.exp(-((x - 275) ** 2 + (y - 70) ** 2) / 32000)
                violet = math.exp(-((x - 72) ** 2 + (y - 286) ** 2) / 33000)
                px[x, y] = (7 + int(12 * violet), 8 + int(20 * cyan), 23 + int(37 * cyan + 26 * violet))
    return image

def add_pattern(image, kind):
    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay, "RGBA")
    if kind == "orbital":
        for radius, alpha in ((144, 42), (118, 34), (92, 28)):
            d.arc((180 - radius, 180 - radius, 180 + radius, 180 + radius), 208, 330, fill=(99, 242, 222, alpha), width=1)
            d.arc((180 - radius, 180 - radius, 180 + radius, 180 + radius), 28, 148, fill=(179, 126, 255, alpha), width=1)
    elif kind == "blueprint":
        for y in range(18, SIZE, 18):
            for x in range(18, SIZE, 18):
                alpha = max(18, 95 - int(math.hypot(x - 180, y - 180) * 0.3))
                d.ellipse((x - 1, y - 1, x + 1, y + 1), fill=(119, 243, 224, alpha))
        for offset in range(-SIZE, SIZE + 1, 36):
            d.line((offset, 0, offset + SIZE, SIZE), fill=(116, 168, 255, 22), width=1)
        for radius in (64, 108, 142):
            d.arc((180 - radius, 180 - radius, 180 + radius, 180 + radius), 208, 325, fill=(119, 243, 224, 85), width=1)
    elif kind == "prism":
        for offset in range(-SIZE, SIZE * 2, 52):
            d.polygon([(offset, 0), (offset + 18, 0), (offset - 170, SIZE), (offset - 188, SIZE)], fill=(173, 135, 255, 18))
        for offset in range(-SIZE, SIZE * 2, 74):
            d.line((offset, 0, offset - 220, SIZE), fill=(119, 243, 224, 35), width=2)
    else:
        glow = Image.new("RGBA", image.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow, "RGBA")
        gd.ellipse((190, -20, 385, 170), fill=(119, 243, 224, 85))
        gd.ellipse((-70, 190, 160, 410), fill=(173, 135, 255, 82))
        glow = glow.filter(ImageFilter.GaussianBlur(32))
        overlay = Image.alpha_composite(overlay, glow)
        d = ImageDraw.Draw(overlay, "RGBA")
        for radius in (82, 126):
            d.ellipse((180 - radius, 180 - radius, 180 + radius, 180 + radius), outline=(174, 220, 255, 45), width=1)
    return Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")

def add_ui(image, title, accent, translucent=False):
    d = ImageDraw.Draw(image, "RGBA")
    mask = circle_mask()
    # status strip
    d.text((180, 28), "18:58", fill=(239, 248, 255, 230), anchor="mm")
    d.text((180, 53), title, fill=accent + (220,), anchor="mm")
    for index, (kind, name) in enumerate(ICONS):
        x = 92 + (index % 2) * 176
        y = 128 + (index // 2) * 102
        if translucent:
            d.rounded_rectangle((x - 48, y - 42, x + 48, y + 42), 20, fill=(20, 26, 52, 125), outline=accent + (120,), width=1)
        else:
            d.rounded_rectangle((x - 48, y - 42, x + 48, y + 42), 20, fill=(10, 23, 42, 150), outline=accent + (95,), width=1)
        d.ellipse((x - 19, y - 17, x + 19, y + 21), outline=accent + (220,), width=2)
        d.ellipse((x - 3, y - 1, x + 3, y + 5), fill=accent + (235,))
        d.text((x, y + 29), name, fill=(239, 248, 255, 235), anchor="mm")
    d.rounded_rectangle((112, 319, 248, 325), 3, fill=(95, 124, 150, 150))
    d.rounded_rectangle((112, 319, 159, 325), 3, fill=accent + (235,))
    # Crop outside the physical circular display.
    outside = Image.new("RGB", image.size, (2, 4, 10))
    outside.paste(image, mask=mask)
    return outside

styles = [
    ("orbital", "ORBITAL", (119, 243, 224), False),
    ("blueprint", "BLUEPRINT", (119, 243, 224), False),
    ("prism", "PRISM GLASS", (173, 135, 255), True),
    ("aurora", "AURORA MESH", (111, 217, 255), True),
]
panels = []
for kind, title, accent, translucent in styles:
    panel = add_ui(add_pattern(panel_base(kind), kind), title, accent, translucent)
    panel.save(OUT / f"main-style-{kind}.png")
    panels.append(panel)

board = Image.new("RGB", (SIZE * 2, SIZE * 2), (1, 3, 8))
for index, panel in enumerate(panels):
    board.paste(panel, ((index % 2) * SIZE, (index // 2) * SIZE))
board.save(OUT / "main-style-board.png")
print("Generated four main-screen style panels and a comparison board")
