"""Pack rendered layers for the app.  blender -b --factory-startup -P pack.py -- ROOM [view,view]
Each view becomes three 10-bit AV1 files (4K, 1080p, thumbnail) with 9 frames:
0-5 light layers (log RGB as full-range BT.709 YCbCr), 6 masks (Y wall, U outside, V sky), 7 outside by day, 8 outside at night."""
import sys, os, json, subprocess; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, look
from look import G
a = sys.argv[sys.argv.index("--") + 1:]; R = a[0]; SRC = os.path.join(look.HERE, "out", R); DST = os.path.join(look.HERE, "..", "app", "rooms", R); os.makedirs(DST, exist_ok=True)
K, TOP = 64., np.log2(1 + 64. * 32)
FF = "ffmpeg"

def log(x, s): return np.clip(np.log2(1 + np.maximum(x, 0) * K / s) / TOP, 0, 1)
def ycc(c):
    r, g, b = c[..., 0], c[..., 1], c[..., 2]; y = .2126 * r + .7152 * g + .0722 * b
    return np.stack([y, (b - y) / 1.8556 + .5, (r - y) / 1.5748 + .5])
def q10(p): return (np.clip(p, 0, 1) * 1023 + .5).astype("<u2")
def half(im, f):
    h, w = im.shape[:2]; h2, w2 = h // f * f, w // f * f; return im[:h2, :w2].reshape(h2 // f, f, w2 // f, f, *im.shape[2:]).mean((1, 3))
def encode(frames, path, crf, cpu=5):
    h, w = frames[0].shape[1:]; tl = "2x2" if w > 2000 else "1x1"
    p = subprocess.Popen([FF, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "yuv444p10le", "-color_range", "pc", "-s", f"{w}x{h}", "-r", "1", "-i", "-", "-c:v", "libaom-av1", "-crf", str(crf), "-b:v", "0", "-cpu-used", str(cpu), "-g", "1", "-row-mt", "1", "-tiles", tl, "-aom-params", "enable-chroma-deltaq=1:deltaq-mode=0", "-color_range", "pc", "-pix_fmt", "yuv444p10le", "-f", "ivf", path], stdin=subprocess.PIPE)
    for f in frames: p.stdin.write(q10(f).tobytes())
    p.stdin.close(); assert p.wait() == 0
def grow(m, r):
    c = np.cumsum(np.pad(m.astype(np.int32), ((r + 1, r), (0, 0))), 0); m = (c[2 * r + 1:] - c[:-2 * r - 1]) > 0
    c = np.cumsum(np.pad(m.astype(np.int32), ((0, 0), (r + 1, r))), 1); return (c[:, 2 * r + 1:] - c[:, :-2 * r - 1]) > 0

meta = json.load(open(os.path.join(SRC, "meta.json"))); lum = np.array((.2126, .7152, .0722))
old = os.path.join(DST, "room.json"); prev = {v["id"]: v for v in json.load(open(old))["views"]} if os.path.exists(old) else {}
wall = {n: look.read(os.path.join(SRC, f"wall_{n}.exr")) for n in ("flat", "px", "nx", "pz", "nz")}
cal = look.calibrate(meta, wall["flat"]); meta["cal"] = cal
# wall light field: colour per layer + direction of the light (tangent slopes)
fr, sc = [], []
for g in G:
    e = wall["flat"][g][..., :3] / .8; s = max(float((e @ lum).mean()), 1e-6); sc.append(s); fr.append(ycc(log(e, s)))
    k = .6; f0 = wall["flat"][g] @ lum + s * .02
    rx = ((wall["px"][g] - wall["nx"][g]) @ lum) / (2 * k) / f0; rz = ((wall["pz"][g] - wall["nz"][g]) @ lum) / (2 * k) / f0
    fr.append(np.stack([np.clip(rx / 8 + .5, 0, 1), np.clip(rz / 8 + .5, 0, 1), np.full(rx.shape, .5)]))
encode(fr, os.path.join(DST, "light.ivf"), 3, 4); meta["lightScale"] = sc
P = look.read(os.path.join(SRC, "probe.exr")); fr, sc = [], []
for g in G: e = P[g][..., :3]; s = max(float((e @ lum).mean()), 1e-6); sc.append(s); fr.append(ycc(log(e, s)))
encode(fr, os.path.join(DST, "probe.ivf"), 9, 4); meta["probeScale"] = sc
for v in meta["views"]:
    f = os.path.join(SRC, v["id"] + ".exr")
    if (len(a) > 1 and v["id"] not in a[1].split(",")) or not os.path.exists(f): v.update({k: x for k, x in prev.get(v["id"], {}).items() if k not in v}); continue
    L = look.read(f); mf = os.path.join(SRC, f"mask_{v['id']}.exr"); sc = []
    if os.path.exists(mf) and os.path.getmtime(mf) > os.path.getmtime(f): L["wall"] = look.read(mf)["wall"]
    tiers = {1: [], 2: [], 8: []}
    def add(c, plain=False):
        for t in tiers: x = c if t == 1 else half(c, t); tiers[t].append(np.moveaxis(x, -1, 0) if plain else ycc(x))
    for g in G:
        s = max(float(np.dot(cal[g], lum)), float(np.percentile(L[g][::4, ::4] @ lum, 99.5)) / 10, 1e-6); sc.append(s)
        for t in tiers: tiers[t].append(ycc(log(L[g] if t == 1 else half(L[g], t), s)))
    out = 1 - np.clip(L["alpha"] if L["alpha"].ndim == 2 else L["alpha"][..., 0], 0, 1); wm = np.clip(L["wall"] if L["wall"].ndim == 2 else L["wall"][..., 0], 0, 1); h, w = out.shape
    near = grow(out > .002, 40)[..., None]; day = look.outside(meta["exterior"], v, w, h, "day") * near; night = look.outside(meta["exterior"], v, w, h, "night") * near
    d = look.rays(v, w, h); bl = day[..., 2] / np.maximum(day @ lum, 1e-3); sky = np.clip((d[..., 2] + .02) * 12, 0, 1) * np.clip((day @ lum - .35) * 2.2, 0, 1) * np.clip((bl - .75) * 3, 0, 1) * near[..., 0]
    add(np.stack([wm, out, sky], -1), True)
    for e in (day, night):
        for t in tiers: tiers[t].append(ycc(log(e if t == 1 else half(e, t), 1.)))
    v["scale"] = sc; v["hasOutside"] = bool((out > .01).any())
    encode(tiers[1], os.path.join(DST, v["id"] + ".4k.ivf"), 9); encode(tiers[2], os.path.join(DST, v["id"] + ".hd.ivf"), 8); encode(tiers[8], os.path.join(DST, v["id"] + ".sm.ivf"), 12)
    print("PACKED", R, v["id"], [os.path.getsize(os.path.join(DST, v["id"] + x)) // 1024 for x in (".4k.ivf", ".hd.ivf", ".sm.ivf")], "KB", flush=True)
meta["log"] = [K, float(TOP)]; json.dump(meta, open(old, "w"), separators=(",", ":"))
