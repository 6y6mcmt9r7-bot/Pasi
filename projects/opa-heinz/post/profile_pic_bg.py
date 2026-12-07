"""Composite the Blender render of Opa (assets/profile/opa_raw.png, transparent) onto a sunburst background.
Writes assets/profile/opa_profil.png (with 'OPA HEINZ' banner) and opa_profil_clean.png (no text), 1080x1080."""
import math
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "..", "assets", "profile")
FONT = os.path.join(HERE, "..", "assets", "fonts", "LuckiestGuy-Regular.ttf")
S = 1080
NAVY = (25, 30, 60)
YELLOW = (255, 212, 0)


def background():
    img = Image.new("RGB", (S, S), (255, 196, 40))
    d = ImageDraw.Draw(img)
    c = (S / 2, S * 0.42)
    n = 18
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 0.5) / n
        pts = [c, (c[0] + math.cos(a0) * 2 * S, c[1] + math.sin(a0) * 2 * S),
               (c[0] + math.cos(a1) * 2 * S, c[1] + math.sin(a1) * 2 * S)]
        d.polygon(pts, fill=(255, 120, 170) if i % 2 else (255, 150, 60))
    glow = Image.new("L", (S, S), 0)
    ImageDraw.Draw(glow).ellipse((c[0] - 330, c[1] - 330, c[0] + 330, c[1] + 330), fill=255)
    glow = glow.filter(ImageFilter.GaussianBlur(120))
    img.paste(Image.new("RGB", (S, S), (255, 235, 150)), (0, 0), glow)
    return img.convert("RGBA")


def compose(banner):
    img = background()
    opa = Image.open(os.path.join(D, "opa_raw.png")).convert("RGBA").resize((1000, 1000), Image.LANCZOS)
    sh = Image.new("RGBA", opa.size, (0, 0, 0, 0))
    sh.putalpha(opa.getchannel("A").point(lambda v: int(v * 0.35)))
    sh = sh.filter(ImageFilter.GaussianBlur(14))
    img.alpha_composite(sh, (52, 62))
    img.alpha_composite(opa, (40, 40 if banner else 80))
    if banner:
        d = ImageDraw.Draw(img)
        bw, by = 640, 830
        d.rounded_rectangle(((S - bw) // 2, by, (S + bw) // 2, by + 130), 34, fill=YELLOW, outline=(0, 0, 0), width=8)
        d.text((S // 2, by + 70), "OPA HEINZ", font=ImageFont.truetype(FONT, 104), fill=NAVY, anchor="mm")
    return img.convert("RGB")


compose(True).save(os.path.join(D, "opa_profil.png"))
compose(False).save(os.path.join(D, "opa_profil_clean.png"))
# preview with TikTok's circle crop
for nm in ("opa_profil",):
    im = Image.open(os.path.join(D, nm + ".png")).convert("RGBA")
    m = Image.new("L", (S, S), 0)
    ImageDraw.Draw(m).ellipse((0, 0, S, S), fill=255)
    out = Image.new("RGBA", (S, S), (0, 0, 0, 255))
    out.paste(im, (0, 0), m)
    out.convert("RGB").save(os.path.join(D, nm + "_kreis_vorschau.png"))
print("ok")
