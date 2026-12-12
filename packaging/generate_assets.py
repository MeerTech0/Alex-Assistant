"""Generate Alex brand assets (requires Pillow; outputs are committed)."""
from pathlib import Path
import math
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "alex" / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)
HERE = Path(__file__).resolve().parent


def font(size: int, bold: bool = False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    path = Path("/usr/share/fonts/truetype/dejavu") / name
    return ImageFont.truetype(str(path), size) if path.exists() else ImageFont.load_default()


def make_logo(size: int = 512) -> Image.Image:
    scale = size / 512
    def p(value): return int(value * scale)
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((p(8), p(8), p(504), p(504)), radius=p(112), fill="#0e0909", outline="#5b342b", width=p(5))
    # Subtle technical grid.
    for pos in range(88, 480, 56):
        draw.line((p(pos), p(48), p(pos), p(464)), fill="#1b1110", width=p(1))
        draw.line((p(48), p(pos), p(464), p(pos)), fill="#1b1110", width=p(1))
    glow = Image.new("RGBA", image.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((p(176), p(176), p(336), p(336)), fill=(255, 92, 52, 150))
    glow = glow.filter(ImageFilter.GaussianBlur(p(36)))
    image.alpha_composite(glow)
    draw = ImageDraw.Draw(image)
    box = (p(92), p(92), p(420), p(420))
    for start in range(0, 360, 30):
        draw.arc(box, start=start, end=start + 17, fill="#4fd6ff", width=p(5))
    draw.arc((p(128), p(128), p(384), p(384)), start=205, end=355, fill="#673022", width=p(8))
    draw.arc((p(128), p(128), p(384), p(384)), start=25, end=105, fill="#ff643f", width=p(10))
    # Geometric A mark.
    draw.polygon([(p(256), p(158)), (p(348), p(356)), (p(305), p(356)), (p(256), p(245)),
                  (p(207), p(356)), (p(164), p(356))], fill="#ffe9df")
    draw.polygon([(p(256), p(196)), (p(324), p(338)), (p(306), p(338)), (p(256), p(238)),
                  (p(206), p(338)), (p(188), p(338))], fill="#ff643f")
    draw.rounded_rectangle((p(215), p(302), p(297), p(321)), radius=p(5), fill="#ffe9df")
    draw.ellipse((p(244), p(89), p(268), p(113)), fill="#4fd6ff")
    return image


logo = make_logo()
logo.save(ASSETS / "alex.png")
logo.save(ASSETS / "alex.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])

# Inno Setup modern wizard side artwork (164 x 314).
wizard = Image.new("RGB", (164, 314), "#100a09")
pix = wizard.load()
for y in range(314):
    for x in range(164):
        glow = max(0.0, 1 - math.hypot(x - 82, y - 116) / 140)
        pix[x, y] = (int(15 + 25 * glow), int(9 + 7 * glow), int(9 + 4 * glow))
wd = ImageDraw.Draw(wizard)
for y in range(24, 300, 24):
    wd.line((0, y, 164, y), fill="#211310")
small_logo = logo.resize((112, 112), Image.Resampling.LANCZOS)
wizard.paste(small_logo, (26, 48), small_logo)
wd.text((82, 180), "ALEX", font=font(26, True), fill="#ffe9df", anchor="mm")
wd.text((82, 207), "PERSONAL AI", font=font(10, True), fill="#4fd6ff", anchor="mm")
wd.line((36, 230, 128, 230), fill="#5b342b", width=1)
wd.text((82, 282), "WINDOWS 10 / 11", font=font(8), fill="#a47769", anchor="mm")
wizard.save(HERE / "wizard.bmp")

small = Image.new("RGB", (55, 58), "#100a09")
mark = logo.resize((48, 48), Image.Resampling.LANCZOS)
small.paste(mark, (3, 5), mark)
small.save(HERE / "wizard-small.bmp")
print("Generated:", ASSETS / "alex.ico", HERE / "wizard.bmp")
