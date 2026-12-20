"""Generate the launcher artwork and full-bleed orbital wallpaper.

The launcher uses transparent 88 px icons with a restrained orbital glow.
Complex texture stays in these static assets while live pages draw only small
status accents and text with LVGL.
"""
from pathlib import Path
import math

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
SIZE, SCALE = 88, 4
OUT = ROOT / ".cache/ui-preview"
OUT.mkdir(parents=True, exist_ok=True)
COLORS = {
    "settings": ((119, 243, 224), (173, 135, 255)),
    "clock": ((111, 217, 255), (91, 142, 255)),
    "network": ((255, 205, 112), (255, 120, 151)),
    "about": ((206, 177, 255), (119, 243, 224)),
    "codex": ((119, 243, 224), (92, 169, 255)),
    "fitness": ((255, 220, 130), (255, 126, 113)),
    "assistant": ((204, 155, 255), (108, 205, 255)),
    "music": ((255, 165, 138), (204, 128, 255)),
}

def write_changed(path: Path, source: str) -> None:
    if not path.exists() or path.read_text(encoding="utf-8-sig") != source:
        path.write_text(source, encoding="utf-8")

def emit_image(name: str, image: Image.Image, alpha: bool) -> str:
    rgb, mask = [], []
    for r, g, b, a in image.convert("RGBA").getdata():
        value = ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)
        rgb.extend((value & 255, value >> 8))
        mask.append(a)
    data = rgb + mask if alpha else rgb
    width, height = image.size
    rows = ["    " + ",".join(map(str, data[i : i + 32])) + "," for i in range(0, len(data), 32)]
    color_format = "RGB565A8" if alpha else "RGB565"
    return "\n".join([
        f"static const uint8_t {name}_pixels[] = {{", *rows, "};",
        f"const lv_image_dsc_t {name} = {{ .header = {{.magic = LV_IMAGE_HEADER_MAGIC, .cf = LV_COLOR_FORMAT_{color_format}, .w = {width}, .h = {height}, .stride = {width * 2}}}, .data_size = sizeof({name}_pixels), .data = {name}_pixels }};",
    ])

def _point(cx: float, cy: float, radius: float, degrees: float) -> tuple[float, float]:
    angle = math.radians(degrees)
    return cx + math.cos(angle) * radius, cy + math.sin(angle) * radius

def icon(kind: str, colors: tuple[tuple[int, int, int], tuple[int, int, int]]) -> Image.Image:
    n = SIZE * SCALE
    cx = cy = SIZE * SCALE / 2
    accent, secondary = colors
    base = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    glow = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for radius, alpha, width in ((34, 95, 3.4), (27, 56, 2.2)):
        box = tuple(int(v * SCALE) for v in (44 - radius, 44 - radius, 44 + radius, 44 + radius))
        gd.arc(box, 212, 332, fill=accent + (alpha,), width=max(1, int(width * SCALE)))
        gd.arc(box, 32, 142, fill=secondary + (alpha,), width=max(1, int(width * SCALE)))
    base = Image.alpha_composite(base, glow.filter(ImageFilter.GaussianBlur(4.2 * SCALE)))
    ring = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring)
    outer = (44 - 34, 44 - 34, 44 + 34, 44 + 34)
    inner = (44 - 27, 44 - 27, 44 + 27, 44 + 27)
    rd.arc(tuple(int(v * SCALE) for v in outer), 210, 300, fill=accent + (218,), width=2 * SCALE)
    rd.arc(tuple(int(v * SCALE) for v in outer), 26, 118, fill=secondary + (205,), width=2 * SCALE)
    rd.arc(tuple(int(v * SCALE) for v in inner), 118, 218, fill=accent + (150,), width=1 * SCALE)
    rd.arc(tuple(int(v * SCALE) for v in inner), 300, 30, fill=secondary + (150,), width=1 * SCALE)
    for degrees, color in ((226, accent), (42, secondary), (144, accent)):
        x, y = _point(44, 44, 34, degrees)
        radius = 2.0 * SCALE
        rd.ellipse((x * SCALE - radius, y * SCALE - radius, x * SCALE + radius, y * SCALE + radius), fill=color + (235,))
    base = Image.alpha_composite(base, ring)
    glyph = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    g = ImageDraw.Draw(glyph)
    ink = (238, 250, 255, 244)
    def line(points, width=2.4, fill=ink):
        scaled = [(int(x * SCALE), int(y * SCALE)) for x, y in points]
        g.line(scaled, fill=fill, width=max(1, int(width * SCALE)), joint="curve")
        radius = width * SCALE / 2
        for x, y in (scaled[0], scaled[-1]):
            g.ellipse((x - radius, y - radius, x + radius, y + radius), fill=fill)
    def ellipse(box, width=2.2, fill=None, outline=ink):
        scaled = tuple(int(v * SCALE) for v in box)
        g.ellipse(scaled, fill=fill, outline=None if fill else outline, width=max(1, int(width * SCALE)))
    def rounded(box, radius=7, width=2.2, outline=ink):
        g.rounded_rectangle(tuple(int(v * SCALE) for v in box), radius * SCALE, outline=outline, width=max(1, int(width * SCALE)))
    if kind == "settings":
        points = []
        for index in range(24):
            angle = index * math.pi / 12
            radius = 22 if index % 3 == 0 else 18
            points.append((44 + math.cos(angle) * radius, 44 + math.sin(angle) * radius))
        g.line([(int(x * SCALE), int(y * SCALE)) for x, y in points + [points[0]]], fill=ink, width=2 * SCALE, joint="curve")
        ellipse((35, 35, 53, 53), width=2.6)
        ellipse((41.5, 41.5, 46.5, 46.5), fill=accent + (245,))
    elif kind == "clock":
        ellipse((20, 20, 68, 68), width=2.2)
        ellipse((24, 24, 64, 64), width=1.0, outline=secondary + (190,))
        line([(44, 28), (44, 44), (56, 51)], 2.6)
        ellipse((40.5, 40.5, 47.5, 47.5), fill=accent + (250,))
    elif kind == "network":
        for radius, start, end, color in ((12, 210, 330, ink), (22, 214, 326, accent + (225,)), (32, 218, 322, secondary + (210,))):
            box = tuple(int(v * SCALE) for v in (44 - radius, 57 - radius, 44 + radius, 57 + radius))
            g.arc(box, start, end, fill=color, width=2 * SCALE)
        ellipse((40, 54, 48, 62), fill=ink)
        line([(44, 62), (44, 69)], 2.0, accent + (230,))
    elif kind == "about":
        rounded((22, 22, 66, 66), 10, 2.2)
        for x in (28, 60):
            line([(x, 30), (x, 24)], 1.7, secondary + (220,))
            line([(x, 58), (x, 64)], 1.7, secondary + (220,))
        ellipse((40, 29, 48, 37), fill=accent + (245,))
        line([(44, 41), (44, 55)], 2.5)
        line([(39, 57), (49, 57)], 2.1)
    elif kind == "assistant":
        rounded((20, 26, 68, 62), 10, 2.3)
        line([(44, 16), (44, 26)], 2.2, secondary + (230,))
        ellipse((40, 10, 48, 18), fill=accent + (245,))
        ellipse((29, 38, 36, 45), fill=ink)
        ellipse((52, 38, 59, 45), fill=ink)
        line([(31, 53), (57, 53)], 2.3, accent + (235,))
    elif kind == "music":
        line([(34, 54), (34, 25), (59, 20), (59, 46)], 2.7)
        line([(34, 31), (59, 26)], 2.4, secondary + (235,))
        ellipse((24, 49, 36, 61), fill=ink)
        ellipse((49, 43, 61, 55), fill=accent + (245,))
    elif kind == "fitness":
        line([(24, 44), (64, 44)], 3.2)
        for x in (24, 64):
            g.rounded_rectangle(((x - 5) * SCALE, 29 * SCALE, (x + 5) * SCALE, 59 * SCALE), 3 * SCALE, outline=ink, width=2 * SCALE)
        line([(17, 34), (17, 54)], 2.7, secondary + (235,))
        line([(71, 34), (71, 54)], 2.7, accent + (235,))
    else:
        rounded((19, 23, 69, 65), 10, 2.3)
        line([(31, 35), (39, 44), (31, 53)], 2.4)
        line([(49, 53), (59, 53)], 2.4, accent + (235,))
    return Image.alpha_composite(base, glyph).resize((SIZE, SIZE), Image.Resampling.LANCZOS)

source = ["#include \"lvgl.h\"", "// Generated by scripts/generate_icons.py; RGB565 + separate A8 alpha plane."]
for kind, colors in COLORS.items():
    image = icon(kind, colors)
    image.save(OUT / f"{kind}.png")
    source.append(emit_image(f"icon_{kind}", image, True))
write_changed(ROOT / "firmware/main/app_icons.c", "\n".join(source) + "\n")

bg = Image.new("RGB", (360, 360))
pixels = bg.load()
for y in range(360):
    for x in range(360):
        t = y / 359
        cyan = math.exp(-((x - 278) ** 2 + (y - 74) ** 2) / 43000)
        violet = math.exp(-((x - 82) ** 2 + (y - 275) ** 2) / 39000)
        wave = 1.0 * math.sin(x / 37 + y / 61)
        pixels[x, y] = (int(5 + 5 * t + 5 * cyan + 4 * violet + wave), int(10 + 10 * t + 23 * cyan + 8 * violet + wave), int(20 + 19 * t + 34 * cyan + 25 * violet + wave))
draw = ImageDraw.Draw(bg, "RGBA")
for radius, alpha, width in ((142, 42, 1), (118, 34, 1), (92, 28, 1)):
    draw.arc((180 - radius, 180 - radius, 180 + radius, 180 + radius), 208, 330, fill=(99, 242, 222, alpha), width=width)
    draw.arc((180 - radius, 180 - radius, 180 + radius, 180 + radius), 28, 148, fill=(179, 126, 255, alpha), width=width)
for x, y, color in ((68, 98, (119, 243, 224, 105)), (288, 250, (173, 135, 255, 90)), (178, 292, (255, 205, 112, 75))):
    draw.ellipse((x - 2, y - 2, x + 2, y + 2), fill=color)
bg.save(OUT / "wallpaper.png")
write_changed(ROOT / "firmware/main/dark/scr_bg.c", "#include \"lvgl.h\"\n// Full-bleed orbital wallpaper generated by scripts/generate_icons.py.\n" + emit_image("scr_bg", bg, False) + "\n")

# CSS-inspired technical boot texture. The source idea is the same as a
# layered CSS background made from radial-gradient, repeating-linear-gradient
# and a conic grid. It is rasterized once so the ESP32 only composites a
# static image while the boot animation remains a small LVGL overlay.
boot = Image.new("RGB", (360, 360))
bp = boot.load()
for y in range(360):
    for x in range(360):
        dx, dy = x - 180, y - 180
        radius = math.sqrt(dx * dx + dy * dy) / 255.0
        glow = max(0.0, 1.0 - radius) ** 2
        pulse = 0.5 + 0.5 * math.sin((x + y) / 42.0)
        bp[x, y] = (
            int(3 + 8 * glow + 2 * pulse),
            int(8 + 19 * glow + 4 * pulse),
            int(20 + 39 * glow + 12 * pulse),
        )
overlay = Image.new("RGBA", (360, 360), (0, 0, 0, 0))
od = ImageDraw.Draw(overlay, "RGBA")
for y in range(18, 360, 18):
    for x in range(18, 360, 18):
        distance = math.hypot(x - 180, y - 180)
        alpha = int(max(0, 105 - distance * 0.32))
        od.ellipse((x - 1, y - 1, x + 1, y + 1), fill=(119, 243, 224, alpha))
for offset in range(-360, 361, 36):
    od.line((offset, 0, offset + 360, 360), fill=(116, 168, 255, 20), width=1)
for radius, start, end, color in (
    (62, 210, 325, (119, 243, 224, 145)),
    (98, 24, 145, (173, 135, 255, 125)),
    (136, 198, 286, (111, 217, 255, 90)),
):
    od.arc((180 - radius, 180 - radius, 180 + radius, 180 + radius), start, end, fill=color, width=2)
nodes = ((86, 102, (119, 243, 224, 210)), (276, 88, (173, 135, 255, 220)), (286, 264, (111, 217, 255, 190)), (74, 270, (255, 205, 112, 170)))
for x, y, color in nodes:
    od.line((180, 180, x, y), fill=color[:3] + (50,), width=1)
    od.ellipse((x - 3, y - 3, x + 3, y + 3), outline=color, width=1)
    od.ellipse((x - 1, y - 1, x + 1, y + 1), fill=color)
boot = Image.alpha_composite(boot.convert("RGBA"), overlay).convert("RGB")
boot.save(OUT / "boot-pattern.png")
write_changed(ROOT / "firmware/main/dark/boot_pattern.c", "#include \"lvgl.h\"\n// CSS-inspired technical boot pattern generated by scripts/generate_icons.py.\n" + emit_image("boot_pattern", boot, False) + "\n")
print(f"Generated {len(COLORS)} orbital 88px icons and 360px wallpaper")
