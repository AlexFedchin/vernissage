// Loading, straightening and preparing the artist's image.
import UTIF from 'utif2';
export type Kind = 'painting' | 'mosaic' | 'print' | 'photo' | 'textile' | 'relief';
export const KINDS: Record<Kind, { label: string; relief: number; rough: number; tesserae: number; depth: number; edge: number; texture: number; shine: number }> = {
  painting: { label: 'Painting', relief: .0011, rough: .42, tesserae: 0, depth: 3.5, edge: 0, texture: .5, shine: .45 },
  mosaic: { label: 'Mosaic', relief: .0045, rough: .17, tesserae: 1, depth: 2, edge: 2, texture: .5, shine: .7 },
  print: { label: 'Print', relief: 0, rough: .75, tesserae: 0, depth: .4, edge: 1, texture: 0, shine: .15 },
  photo: { label: 'Photo', relief: 0, rough: .12, tesserae: 0, depth: 1, edge: 1, texture: 0, shine: .85 },
  textile: { label: 'Textile', relief: .0016, rough: .95, tesserae: 0, depth: .6, edge: 0, texture: .5, shine: 0 },
  relief: { label: 'Relief', relief: .008, rough: .45, tesserae: 0, depth: 4, edge: 1, texture: .5, shine: .4 },
};
export type Pt = [number, number];

export async function decodeImage(data: ArrayBuffer, name: string): Promise<ImageBitmap> {
  if (/\.tiff?$/i.test(name)) {
    const ifd = UTIF.decode(data); if (!ifd.length) throw new Error('empty TIFF');
    const page = ifd.reduce((a: any, b: any) => ((b.t256?.[0] ?? 0) * (b.t257?.[0] ?? 0) > (a.t256?.[0] ?? 0) * (a.t257?.[0] ?? 0) ? b : a)); (UTIF as any).decodeImage(data, page, ifd);
    return createImageBitmap(new ImageData(new Uint8ClampedArray(UTIF.toRGBA8(page)), page.width, page.height));
  }
  return createImageBitmap(new Blob([data]), { imageOrientation: 'from-image', colorSpaceConversion: 'default' });
}

export function fit(img: ImageBitmap | OffscreenCanvas, max: number): OffscreenCanvas {
  const k = Math.min(1, max / Math.max(img.width, img.height)), c = new OffscreenCanvas(Math.max(1, Math.round(img.width * k)), Math.max(1, Math.round(img.height * k))), x = c.getContext('2d', { willReadFrequently: true })!;
  x.imageSmoothingQuality = 'high'; x.drawImage(img, 0, 0, c.width, c.height); return c;
}
export function rotate90(img: OffscreenCanvas) { const c = new OffscreenCanvas(img.height, img.width), x = c.getContext('2d', { willReadFrequently: true })!; x.translate(img.height, 0); x.rotate(Math.PI / 2); x.drawImage(img, 0, 0); return c; }

/** Unit square -> quad (tl, tr, br, bl) homography. */
function squareToQuad(q: Pt[]) {
  const [[x0, y0], [x1, y1], [x2, y2], [x3, y3]] = q, dx1 = x1 - x2, dx2 = x3 - x2, dy1 = y1 - y2, dy2 = y3 - y2, sx = x0 - x1 + x2 - x3, sy = y0 - y1 + y2 - y3, det = dx1 * dy2 - dx2 * dy1 || 1e-9;
  const g = (sx * dy2 - dx2 * sy) / det, h = (dx1 * sy - sx * dy1) / det; return [x1 - x0 + g * x1, x3 - x0 + h * x3, x0, y1 - y0 + g * y1, y3 - y0 + h * y3, y0, g, h];
}
/** Cut a four-cornered region out and flatten it. Corners are 0..1, clockwise from the top left. */
export function straighten(src: OffscreenCanvas, corners: Pt[]): OffscreenCanvas {
  if (corners.every((c, i) => Math.hypot(c[0] - [0, 1, 1, 0][i], c[1] - [0, 0, 1, 1][i]) < 1e-4)) return src;
  const W = src.width, H = src.height, q = corners.map(c => [c[0] * W, c[1] * H] as Pt), d = (a: Pt, b: Pt) => Math.hypot(a[0] - b[0], a[1] - b[1]);
  const w = Math.max(2, Math.round((d(q[0], q[1]) + d(q[3], q[2])) / 2)), h = Math.max(2, Math.round((d(q[0], q[3]) + d(q[1], q[2])) / 2)), m = squareToQuad(q);
  const s = src.getContext('2d', { willReadFrequently: true })!.getImageData(0, 0, W, H).data, out = new ImageData(w, h), o = out.data;
  for (let y = 0, i = 0; y < h; y++) for (let x = 0; x < w; x++, i += 4) {
    const u = (x + .5) / w, v = (y + .5) / h, k = m[6] * u + m[7] * v + 1, px = Math.min(W - 1.001, Math.max(0, (m[0] * u + m[1] * v + m[2]) / k - .5)), py = Math.min(H - 1.001, Math.max(0, (m[3] * u + m[4] * v + m[5]) / k - .5));
    const x0 = px | 0, y0 = py | 0, fx = px - x0, fy = py - y0, a = (y0 * W + x0) * 4, b = a + (W > 1 ? 4 : 0), c = a + W * 4, e = c + 4;
    for (let n = 0; n < 4; n++) o[i + n] = (s[a + n] * (1 - fx) + s[b + n] * fx) * (1 - fy) + (s[c + n] * (1 - fx) + s[e + n] * fx) * fy + .5;
  }
  const c = new OffscreenCanvas(w, h); c.getContext('2d', { willReadFrequently: true })!.putImageData(out, 0, 0); return c;
}

/** Height map from the picture itself: brush ridges and tesserae read as local contrast. */
export function reliefMap(src: OffscreenCanvas, kind: Kind): OffscreenCanvas {
  if (!KINDS[kind].relief) { const c = new OffscreenCanvas(2, 2), x = c.getContext('2d')!; x.fillStyle = '#808080'; x.fillRect(0, 0, 2, 2); return c; }
  const a = fit(src, 2400), w = a.width, h = a.height, big = Math.max(w, h), r = kind === 'mosaic' ? big / 110 : kind === 'relief' ? big / 40 : big / 170;
  const b = new OffscreenCanvas(w, h), bx = b.getContext('2d', { willReadFrequently: true })!; bx.filter = `blur(${r}px)`; bx.drawImage(a, 0, 0);
  const A = a.getContext('2d', { willReadFrequently: true })!.getImageData(0, 0, w, h), B = bx.getImageData(0, 0, w, h).data, d = A.data, gain = kind === 'mosaic' ? 2.6 : kind === 'relief' ? 1.4 : 1.5, mid = kind === 'mosaic' ? 150 : 128;
  for (let i = 0; i < d.length; i += 4) { const l = .3 * d[i] + .59 * d[i + 1] + .11 * d[i + 2], m = .3 * B[i] + .59 * B[i + 1] + .11 * B[i + 2]; let v = mid + (l - m) * gain; if (kind === 'relief') v = v * .6 + l * .4; d[i] = d[i + 1] = d[i + 2] = v; d[i + 3] = 255; }
  const c = new OffscreenCanvas(w, h), x = c.getContext('2d')!; x.putImageData(A, 0, 0); const s = new OffscreenCanvas(w, h), y = s.getContext('2d')!; y.filter = `blur(${Math.max(.6, big / 2600)}px)`; y.drawImage(c, 0, 0); return s;
}

const rng = (s: number) => () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
/** Built-in demo pieces, generated so nobody's work is borrowed. */
export function sample(kind: 'painting' | 'mosaic'): OffscreenCanvas {
  const r = rng(kind === 'painting' ? 21 : 5);
  // colour field: sun over layered hills
  const field = (u: number, v: number): number[] => {
    const hill = (n: number, a: number, f: number, p: number) => v > n + a * Math.sin(u * f + p) + a * .4 * Math.sin(u * f * 2.7 + p * 2);
    const sun = Math.hypot((u - .64) * 1.25, v - .33);
    if (hill(.80, .035, 7, 2)) return [34, 46, 58]; if (hill(.69, .05, 5, .4)) return [52, 84, 92]; if (hill(.59, .05, 4, 3.1)) return [178, 88, 58]; if (hill(.52, .035, 6, 1.3)) return [214, 142, 82];
    if (sun < .155) return [244, 196, 92]; if (sun < .2) return [238, 172, 104]; return v < .2 ? [226, 205, 178] : v < .36 ? [232, 190, 158] : [236, 172, 134];
  };
  if (kind === 'mosaic') {
    const W = 2400, H = 2400, c = new OffscreenCanvas(W, H), x = c.getContext('2d', { willReadFrequently: true })!; x.fillStyle = '#3b3733'; x.fillRect(0, 0, W, H); const n = 62, s = W / n;
    for (let j = -1; j <= n; j++) for (let i = -1; i <= n; i++) {
      const cx = (i + .5 + (j % 2) * .28) * s + (r() - .5) * s * .12, cy = (j + .5) * s + (r() - .5) * s * .12, f = field(Math.min(1, Math.max(0, cx / W)), Math.min(1, Math.max(0, cy / H))), k = .82 + r() * .36, t = (r() - .5) * 14, w = s * .455;
      x.fillStyle = `rgb(${f[0] * k + t},${f[1] * k},${f[2] * k - t})`; x.beginPath(); [[-1, -1], [1, -1], [1, 1], [-1, 1]].forEach(([a, b], q) => { const px = cx + a * w * (.88 + r() * .15), py = cy + b * w * (.88 + r() * .15); q ? x.lineTo(px, py) : x.moveTo(px, py); }); x.closePath(); x.fill();
      x.strokeStyle = 'rgba(255,255,255,.10)'; x.lineWidth = 3; x.stroke();
    }
    return c;
  }
  const W = 2800, H = 2100, c = new OffscreenCanvas(W, H), x = c.getContext('2d', { willReadFrequently: true })!; x.fillStyle = '#d9a37e'; x.fillRect(0, 0, W, H); x.lineCap = 'round';
  for (const [count, size, len] of [[2600, 74, 210], [5200, 40, 130], [6500, 19, 74]]) for (let i = 0; i < count; i++) {
    const u = r(), v = r(), f = field(u, v), k = .86 + r() * .28, t = (r() - .5) * 26, a = v > .5 ? Math.sin(u * 6 + v * 9) * .4 + (r() - .5) * .5 : Math.atan2(v - .33, (u - .64) * 1.3) + Math.PI / 2 + (r() - .5) * .4, L = len * (.5 + r()), px = u * W, py = v * H, s = size * (.6 + r() * .7);
    for (let b = 0; b < 7; b++) { const o = (b / 6 - .5) * s, q = k * (.93 + r() * .14), ox = -Math.sin(a) * o, oy = Math.cos(a) * o; x.strokeStyle = `rgba(${f[0] * q + t},${f[1] * q + t * .3},${f[2] * q - t * .6},.82)`; x.lineWidth = s / 5.2; x.beginPath(); x.moveTo(px + ox - Math.cos(a) * L / 2, py + oy - Math.sin(a) * L / 2); x.quadraticCurveTo(px + ox + (r() - .5) * 10, py + oy + (r() - .5) * 10, px + ox + Math.cos(a) * L / 2 * (.85 + r() * .3), py + oy + Math.sin(a) * L / 2); x.stroke(); }
  }
  return c;
}
