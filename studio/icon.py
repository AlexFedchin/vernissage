"""Draw the application icon: a small picture on a sunlit wall. usage: python icon.py OUT_DIR"""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFilter
N = 2048; y, x = np.mgrid[0:N, 0:N] / N
wall = np.array([232, 226, 214.]) * (1.04 - .16 * x[..., None] - .10 * y[..., None])
beam = np.clip(1 - np.abs((x + .62 * y - .78) / .30) ** 9, 0, 1)[..., None]; wall = np.clip(wall * (1 - .10 * (1 - beam)) + beam * np.array([20, 14, 2]), 0, 255)
im = Image.fromarray(wall.astype("uint8")).convert("RGBA")
a, b, c, d = 500, 430, 1548, 1590
sh = Image.new("L", (N, N), 0); ImageDraw.Draw(sh).rectangle((a + 70, b + 90, c + 95, d + 110), fill=150); im.paste((60, 44, 28, 255), mask=sh.filter(ImageFilter.GaussianBlur(46)))
g = ImageDraw.Draw(im); g.rectangle((a, b, c, d), fill="#1d1c1a"); g.rectangle((a + 62, b + 62, c - 62, d - 62), fill="#f6f3ec")
p, q, r, s = a + 190, b + 190, c - 190, d - 190; art = Image.new("RGBA", (r - p, s - q), "#f0c9a0"); t = ImageDraw.Draw(art); w, h = art.size
t.ellipse((w * .42, h * .14, w * .84, h * .14 + w * .42), fill="#e8a13a")
t.polygon([(0, h * .62), (w * .3, h * .5), (w * .62, h * .6), (w, h * .52), (w, h), (0, h)], fill="#c9573a"); t.polygon([(0, h * .8), (w * .4, h * .74), (w * .75, h * .66), (w, h * .72), (w, h), (0, h)], fill="#24576a")
im.paste(art, (p, q)); m = Image.new("L", (N, N), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, N - 1, N - 1), 440, fill=255); im.putalpha(m)
im = im.resize((1024, 1024), Image.LANCZOS); o = sys.argv[1]; im.save(o + "/icon.png"); im.save(o + "/icon.ico", sizes=[(k, k) for k in (16, 24, 32, 48, 64, 128, 256)])
