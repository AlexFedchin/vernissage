"""The photographic look: relights the layers for a time of day and weather. Mirrored in GLSL by the app (app/src/look.ts)."""
import os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
G = ["sun_am", "sun_noon", "sun_pm", "sky", "lamps", "art"]
# colour * weight per layer; "sky" is relative to a white dome, exposure target is the white level on the hero wall
TIME = {
    "morning": dict(wb=0.62, sun_am=(1.0, .84, .64), sky=(.80, .88, 1.0), lamps=0., art=0., out=(1.0, .93, .84), night=0., target=.92),
    "noon":    dict(wb=0.85, sun_noon=(1.0, .95, .87), sky=(.95, .98, 1.03), lamps=0., art=0., out=(1., 1., 1.), night=0., target=1.0),
    "golden":  dict(wb=0.42, sun_pm=(1.0, .66, .38), sky=(.62, .56, .55), lamps=.18, art=.0, out=(1.0, .72, .46), night=0., target=.92),
    "dusk":    dict(wb=0.8, sky=(.17, .20, .28), lamps=1., art=1., out=(.10, .14, .26), night=.35, target=.80),
    "night":   dict(wb=0.82, sky=(.006, .0075, .011), lamps=1., art=1., out=(.004, .006, .012), night=1., target=.78),
}


def read(path):
    import OpenEXR
    with OpenEXR.File(path) as f:
        ch = f.parts[0].channels if len(f.parts) == 1 else {}
        if len(f.parts) > 1:
            for p in f.parts:
                for k, v in p.channels.items(): ch[f"{p.name()}.{k}" if "." not in k else k] = v
        d = {k: v.pixels.astype(np.float32) for k, v in ch.items()}
    out = {}
    for k, v in d.items():
        n = k.split(".")[0]
        if v.ndim == 3: out[n] = v[..., :3] if v.shape[2] >= 3 else v[..., 0]
        else: out.setdefault("_" + n, {})[k.split(".")[-1]] = v
    for k in [k for k in out if k.startswith("_")]:
        c = out.pop(k); out[k[1:]] = np.stack([c["R"], c["G"], c["B"]], -1) if "R" in c else next(iter(c.values()))
    return out


def hdr(name, _c={}):
    if name not in _c:
        import OpenImageIO as oiio
        b = oiio.ImageBuf(os.path.join(HERE, "assets", "ph", "hdri", name + ".hdr")); _c[name] = b.get_pixels(oiio.FLOAT)[..., :3]
    return _c[name]


def rays(v, w, h):
    x = ((np.arange(w) + .5) / w - .5 + v["shift"][0]) * v["sensor"] / v["lens"]
    y = ((.5 - (np.arange(h) + .5) / h) * h / w + v["shift"][1]) * v["sensor"] / v["lens"]
    X, Y = np.meshgrid(x, y); d = np.stack([X, Y, -np.ones_like(X)], -1); d /= np.linalg.norm(d, axis=-1, keepdims=True)
    return d @ np.array(v["m"])[:3, :3].T


def outside(ext, v, w, h, which):
    e = ext[which]; im = hdr(e["hdri"]); H, W = im.shape[:2]; d = rays(v, w, h)
    u = (np.arctan2(d[..., 0], d[..., 1]) / (2 * np.pi) + .5 + e.get("yaw", 0) / 360) % 1; t = np.arccos(np.clip(d[..., 2], -1, 1)) / np.pi - e.get("pitch", 0) / 180
    x = u * W - .5; y = np.clip(t * H - .5, 0, H - 1.001); x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); fx = (x - x0)[..., None]; fy = (y - y0)[..., None]
    s = lambda a, b: im[np.clip(a, 0, H - 1), b % W]
    o = (s(y0, x0) * (1 - fx) + s(y0, x0 + 1) * fx) * (1 - fy) + (s(y0 + 1, x0) * (1 - fx) + s(y0 + 1, x0 + 1) * fx) * fy
    return np.minimum(o, 40.) * e.get("gain", 1.) * np.array(e.get("tint", (1, 1, 1)))


def tone(c):
    """Neutral curve: true colours up to 0.6, long soft shoulder for windows and lamps."""
    c = np.maximum(c, 0); a = .60; p = c.max(-1, keepdims=True); d = 1 - a
    np_ = np.where(p > a, 1 - d * d / (p + d - a), p); c = c * np_ / np.maximum(p, 1e-6)
    g = 1 / (.20 * (p - np_) + 1); return c * g + np_ * (1 - g)


def enc(c): return np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-8) ** (1 / 2.4) - .055)


def calibrate(meta, wall):
    """Mean light on the wall where the art hangs, per layer (white-sheet radiance)."""
    x0, x1, z0, z1 = meta["wall"]; cx, cz = meta["art"]; h, w = wall["sky"].shape[:2]
    a = slice(max(0, int((z1 - cz - .5) / (z1 - z0) * h)), max(2, int((z1 - cz + .5) / (z1 - z0) * h))); b = slice(max(0, int((cx - .6 - x0) / (x1 - x0) * w)), int((cx + .6 - x0) / (x1 - x0) * w))
    return {g: (wall[g][a, b].mean((0, 1)) / .8).tolist() for g in G if g in wall}


def weights(meta, cal, time, weather="clear"):
    t = TIME[time]; lum = lambda c: float(np.dot(c, (.2126, .7152, .0722))); k = meta.get("look", {})
    w = {g: np.zeros(3) for g in G}
    sun = dict(clear=1., cloudy=0., rain=0.)[weather]
    sky = np.array(t["sky"])
    if weather != "clear":
        m = lum(sky); sky = (np.array((.97, 1., 1.03)) if weather == "cloudy" else np.array((.86, .96, 1.08))) * m * (.9 if weather == "cloudy" else .62)
    w["sky"] = sky
    for s in ("sun_am", "sun_noon", "sun_pm"):
        if s in t: w[s] = np.array(t[s]) * sun * k.get("sun", 1.)
    base = lum(cal["sky"])                       # daylight on the wall under a unit sky
    lamp = t["lamps"] + (.22 if weather == "rain" and t["night"] == 0 else 0)
    w["lamps"] = np.ones(3) * lamp * base * .30 / max(lum(cal["lamps"]), 1e-5) * k.get("lamps", 1.)
    w["art"] = np.ones(3) * t["art"] * base * .22 / max(lum(cal["art"]), 1e-5) * k.get("art", 1.)
    tot = sum(np.array(cal[g]) * w[g] for g in G if g in cal); E = lum(tot)
    # camera white balance: neutralise most of the cast, keep the mood of the hour
    wb = (E / np.maximum(tot, 1e-6)) ** t["wb"]; wb = wb / lum(wb)
    w = {g: w[g] * wb for g in G}
    ex = t["target"] * k.get("exposure", 1.) / max(E, 1e-6)
    # exposures follow a photographer: brighten dim rooms, but do not flatten the difference completely
    return {g: w[g] * ex for g in G}, ex


def compose(L, meta, view, cal, time, weather="clear"):
    w, ex = weights(meta, cal, time, weather); h, wd = L["sky"].shape[:2]
    c = sum(L[g] * w[g].astype(np.float32) for g in G if g in L)
    a = np.clip(L["alpha"], 0, 1)[..., None] if L["alpha"].ndim == 2 else L["alpha"][..., :1]
    if (a < .999).any():
        t = TIME[time]; k = meta["exterior"]; o = outside(k, view, wd, h, "day") * np.array(t["out"])
        if weather != "clear":
            g = o @ np.array((.2126, .7152, .0722)); o = o * .45 + g[..., None] * np.array((.95, 1., 1.06)) * .55; o *= .8 if weather == "cloudy" else .55
        if t["night"]: o = o * (1 - t["night"]) + outside(k, view, wd, h, "night") * t["night"] * .35
        # photographers expose windows in between inside and outside
        o = o * ex * k.get("view", .34) if t["night"] < .3 else o * k.get("nightview", 1.)
        c = c + (1 - a) * o
    return c


def finish(c): return (np.clip(enc(tone(c)), 0, 1) * 255 + .5).astype(np.uint8)


def save(path, im):
    import OpenImageIO as oiio
    o = oiio.ImageOutput.create(path); sp = oiio.ImageSpec(im.shape[1], im.shape[0], 3, "uint8"); sp.attribute("Compression", "jpeg:92"); o.open(path, sp); o.write_image(np.ascontiguousarray(im)); o.close()


def contact(exr, wall, meta, vid, out, looks):
    L = read(exr); v = next(x for x in meta["views"] if x["id"] == vid)
    cal = calibrate(meta, read(wall))
    print("CAL", vid, {g: round(float(np.mean(c)), 4) for g, c in cal.items()})
    ims = []
    for k in looks:
        t, _, wt = k.partition("/"); ims.append(finish(compose(L, meta, v, cal, t, wt or "clear")))
    save(out, np.concatenate(ims, 0 if len(ims) < 4 else 1))
