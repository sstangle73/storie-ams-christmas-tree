"""Render preview/parts.npz to a labelled PNG: two views, z-buffered, with a colour + glyph key
(colour-blind friendly: every colour also has a glyph and a slot/name label).

Usage: .venv\\Scripts\\python render_preview.py out.png "stats line" "stats line" ...
"""
import os
import sys

import matplotlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTDIR = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf")
F = lambda size, bold=False: ImageFont.truetype(os.path.join(FONTDIR, "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"), size)
FM = lambda size: ImageFont.truetype(os.path.join(FONTDIR, "DejaVuSansMono.ttf"), size)

COL = {1: (238, 238, 232), 2: (40, 40, 40), 3: (242, 119, 31), 4: (200, 16, 46)}
KEY = {1: ("A1", "White", "tree", "■"), 2: ("A2", "Black", "base", "▼"),
       3: ("A3", "Orange", "star, middle ring", "★"), 4: ("A4", "Red", "bottom + top rings", "●")}
GLYPH = {3: "★", 4: "●"}
NAME = {3: "A3 orange", 4: "A4 red"}

d = np.load(os.environ.get("PARTS_NPZ") or os.path.join(HERE, "preview", "parts.npz"))
names = sorted({k.rsplit("__", 1)[0] for k in d.files if "__" in k})


def render(az_deg, el_deg, W, H, scale, zc=56.0):
    az, el = np.radians(az_deg), np.radians(el_deg)
    # orthographic camera basis: fwd points from the object toward the camera
    fwd = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
    right = np.array([-np.sin(az), np.cos(az), 0.0])
    up = np.cross(fwd, right)
    L1 = fwd * 0.6 + right * -0.5 + up * 0.6; L1 /= np.linalg.norm(L1)
    img = np.zeros((H, W, 3)); img[:] = (188, 203, 218)
    zb = np.full((H, W), -1e9)
    for nm in names:
        e = int(nm.split("__")[1])
        v = d[nm + "__v"].copy(); f = d[nm + "__f"]
        v[:, 2] -= zc
        sx = W / 2 + (v @ right) * scale
        sy = H / 2 - (v @ up) * scale
        sz = v @ fwd
        tri = v[f]
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        vis = n @ fwd > 0
        shade = 0.38 + 0.62 * np.clip(n @ L1, 0, 1)
        base = np.array(COL[e], float)
        for t in np.nonzero(vis)[0]:
            i = f[t]
            xs, ys, zs = sx[i], sy[i], sz[i]
            x0, x1 = int(max(xs.min(), 0)), int(min(xs.max() + 1, W - 1))
            y0, y1 = int(max(ys.min(), 0)), int(min(ys.max() + 1, H - 1))
            if x1 < x0 or y1 < y0:
                continue
            den = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
            if abs(den) < 1e-12:
                continue
            X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            a = ((ys[1] - ys[2]) * (X - xs[2]) + (xs[2] - xs[1]) * (Y - ys[2])) / den
            b = ((ys[2] - ys[0]) * (X - xs[2]) + (xs[0] - xs[2]) * (Y - ys[2])) / den
            c = 1 - a - b
            m = (a >= -1e-6) & (b >= -1e-6) & (c >= -1e-6)
            if not m.any():
                continue
            z = a * zs[0] + b * zs[1] + c * zs[2]
            sub = zb[y0:y1 + 1, x0:x1 + 1]
            m &= z > sub
            sub[m] = z[m]
            img[y0:y1 + 1, x0:x1 + 1][m] = base * shade[t]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)), up


TOP = float(d['star_top'][0])
ZC = TOP / 2
W, H, S = 500, 900, 6.3 * 112.0 / TOP  # same picture size whatever the model scale
canvas = Image.new("RGB", (1720, 960), (188, 203, 218))
draw = ImageDraw.Draw(canvas)
for vi, (az, el) in enumerate([(-70, 8), (110, 8)]):
    im, up = render(az, el, W, H, S, zc=ZC)
    ox = 250 + vi * 480
    canvas.paste(im, (ox, 40))
    if vi == 0:
        labels = [(float(z), f"{GLYPH[int(e)]} {NAME[int(e)]} ring ×{int(k)}") for z, e, k in d["rings"]]
        labels.append((TOP - 8 * TOP / 112.0, "★ A3 orange star"))
        for z, txt in labels:
            y = 40 + H / 2 - (np.array([0, 0, z - ZC]) @ up) * S
            bb = draw.textbbox((10, y), txt, font=F(19, True), anchor="lm")
            draw.rounded_rectangle((bb[0] - 6, bb[1] - 5, bb[2] + 6, bb[3] + 5), 6, fill="white", outline="black", width=2)
            draw.text((10, y), txt, font=F(19, True), fill="black", anchor="lm")
            draw.line((bb[2] + 6, y, ox + 70, y), fill="black", width=2)

kx, y = 1250, 40
draw.text((kx, y), "Storie AMS Christmas Tree", font=F(28, True), fill="black"); y += 42
draw.text((kx, y), "one object, ornaments printed in place", font=F(17), fill="black"); y += 48
for e in (1, 2, 3, 4):
    slot, name, use, g = KEY[e]
    draw.text((kx + 18, y + 18), g, font=F(40), fill=COL[e], anchor="mm", stroke_width=2, stroke_fill="black")
    draw.text((kx + 50, y), f"{slot}  {name}", font=F(22, True), fill="black")
    draw.text((kx + 50, y + 29), use, font=F(17), fill="black")
    y += 72
y += 10
for line in sys.argv[2:]:
    draw.text((kx, y), line, font=FM(19), fill="black"); y += 31
# close-up inset: INSET=star shows the top star joint, otherwise the bottom ring's shapes
if os.environ.get("INSET") == "star":
    y = max(y + 14, 520)
    im, _ = render(-90, 4, 450, 225, 9.0 * 112.0 / TOP, zc=TOP - 12 * TOP / 112.0)
    canvas.paste(im, (kx - 10, y))
    draw.rectangle((kx - 10, y, kx + 440, y + 225), outline="black", width=2)
    draw.text((kx, y + 6), "close-up: star on the tree top", font=F(17, True), fill="black")
elif len(d["rings"]):
    z0, e0, n0 = d["rings"][0]
    tips = 14  # bottom tier branch tips (make_tree CONFIG)
    th = 360.0 * (2 * (tips // int(n0))) / tips  # 3rd ornament of the ring = star
    y = max(y + 14, 520)
    th -= 360.0 * 2 / tips  # centre on the gem so ball, gem and star are all in frame
    im, _ = render(th, 6, 450, 225, 7.5 * 112.0 / TOP, zc=float(z0) + TOP / 112.0)
    canvas.paste(im, (kx - 10, y))
    draw.rectangle((kx - 10, y, kx + 440, y + 225), outline="black", width=2)
    draw.text((kx, y + 6), "close-up: ball, gem, star", font=F(17, True), fill="black")
canvas.save(sys.argv[1])
print("saved", sys.argv[1])
