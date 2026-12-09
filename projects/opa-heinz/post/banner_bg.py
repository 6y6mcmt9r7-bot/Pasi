"""TikTok profile banner (3:1): sunburst + Blender render of Opa & du (assets/banner/banner_raw.png) + title.
Writes assets/banner/opa_banner.png (3000x1000) and opa_banner_900x300.png."""
import math
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "..", "assets", "banner")
FONT = os.path.join(HERE, "..", "assets", "fonts", "LuckiestGuy-Regular.ttf")
W, H = 3000, 1000
NAVY = (25, 30, 60)
YELLOW = (255, 212, 0)
RED = (230, 40, 50)


def background():
    img = Image.new("RGB", (W, H), (255, 196, 40))
    d = ImageDraw.Draw(img)
    c = (W * 0.72, H * 0.5)
    n = 28
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 0.5) / n
        pts = [c, (c[0] + math.cos(a0) * 2 * W, c[1] + math.sin(a0) * 2 * W),
               (c[0] + math.cos(a1) * 2 * W, c[1] + math.sin(a1) * 2 * W)]
        d.polygon(pts, fill=(255, 120, 170) if i % 2 else (255, 150, 60))
    glow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glow).ellipse((c[0] - 520, c[1] - 520, c[0] + 520, c[1] + 520), fill=255)
    glow = glow.filter(ImageFilter.GaussianBlur(160))
    img.paste(Image.new("RGB", (W, H), (255, 235, 150)), (0, 0), glow)
    return img.convert("RGBA")


def outlined(d, xy, text, font, fill, stroke=12, anchor="lm"):
    d.text(xy, text, font=font, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=(0, 0, 0))


def stamp(text, size, col, angle):
    f = ImageFont.truetype(FONT, size)
    tw = int(f.getlength(text)) + 90
    th = size + 70
    s = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    sd = ImageDraw.Draw(s)
    sd.rounded_rectangle((6, 6, tw - 6, th - 6), 26, fill=(255, 255, 255, 235), outline=col, width=12)
    sd.text((tw // 2, th // 2 + 6), text, font=f, fill=col, anchor="mm")
    return s.rotate(angle, expand=True, resample=Image.BICUBIC)


img = background()
chars = Image.open(os.path.join(D, "banner_raw.png")).convert("RGBA")
chars = chars.crop(chars.getbbox())
sc = 960 / chars.height
chars = chars.resize((int(chars.width * sc), 960), Image.LANCZOS)
cx = int(W * 0.72 - chars.width / 2)
sh = Image.new("RGBA", chars.size, (0, 0, 0, 0))
sh.putalpha(chars.getchannel("A").point(lambda v: int(v * 0.35)))
img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16)), (cx + 14, 54))
img.alpha_composite(chars, (cx, 40))

d = ImageDraw.Draw(img)
x0 = 170
outlined(d, (x0, 300), "OPA HEINZ", ImageFont.truetype(FONT, 250), YELLOW, 16)
outlined(d, (x0 + 8, 530), "REGELT DAS.", ImageFont.truetype(FONT, 140), (255, 255, 255), 12)
outlined(d, (x0 + 8, 700), "NEUE FOLGE: DU STIMMST AB!", ImageFont.truetype(FONT, 70), (120, 230, 255), 8)
st = stamp("SEIT 1971", 110, RED, 8)
img.alpha_composite(st, (1180, 520))

img = img.convert("RGB")
img.save(os.path.join(D, "opa_banner.png"))
img.resize((900, 300), Image.LANCZOS).save(os.path.join(D, "opa_banner_900x300.png"))
print("ok")
