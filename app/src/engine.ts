// WebGL2 relighting engine: decodes the rendered light layers, mixes them and hangs the artwork with real light.
import { VS, UNPACK, PROBE, ROOM, OBJ, COMP, DOWN, BLUR, FINAL } from './shaders';
import { mix, type Scene } from './look';

export type Tier = 'sm' | 'hd' | '4k';
export interface Room { id: string; name: string; blurb: string; wall: number[]; art: number[]; views: any[]; suns: any; windows: any[]; cal: any; look?: any; exterior: any; lightScale: number[]; probeScale: number[]; log: number[] }
export interface ArtGL { color: WebGLTexture; relief: WebGLTexture; w: number; h: number }
export interface Hang {
  art: ArtGL | null; w: number; h: number; x: number; z: number; depth: number; edge: number;           // metres
  frame: { on: boolean; face: number; depth: number; gap: number; mat: number; matColor: number[]; color: number[]; metal: number; rough: number; wood: number; profile: number; recess: number; glass: number };
  relief: number; rough: number; tesserae: number;
}
interface Layers { tex: WebGLTexture; w: number; h: number; rect: number[]; bytes: number }
type Prog = { p: WebGLProgram; u: Record<string, WebGLUniformLocation | null> };

async function decode(url: string): Promise<VideoFrame[]> {
  const res = await fetch(url); if (!res.ok) throw new Error('Missing room file ' + url);
  const b = new Uint8Array(await res.arrayBuffer()), dv = new DataView(b.buffer), out: VideoFrame[] = [];
  await new Promise<void>((ok, bad) => {
    const d = new VideoDecoder({ output: f => out.push(f), error: bad });
    d.configure({ codec: 'av01.1.13H.10.0.000.01.01.01.1', hardwareAcceleration: 'prefer-software' });
    for (let o = 32, i = 0; o < b.length; i++) { const n = dv.getUint32(o, true); d.decode(new EncodedVideoChunk({ type: 'key', timestamp: i, data: b.subarray(o + 12, o + 12 + n) })); o += 12 + n; }
    d.flush().then(() => { d.close(); ok(); }, bad);
  });
  return out.sort((a, c) => a.timestamp - c.timestamp);
}

export class Engine {
  gl: WebGL2RenderingContext; canvas: OffscreenCanvas; maxTex: number;
  private pr: Record<string, Prog> = {}; private fbo: WebGLFramebuffer; private targets = new Map<string, { t: WebGLTexture; w: number; h: number }>();
  private cache = new Map<string, Layers>(); private rooms = new Map<string, Promise<{ light: Layers; probe: Layers }>>(); private pending = new Map<string, Promise<Layers>>(); private one: WebGLTexture;
  constructor() {
    this.canvas = new OffscreenCanvas(16, 16);
    const gl = this.canvas.getContext('webgl2', { antialias: false, alpha: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
    if (!gl || !gl.getExtension('EXT_color_buffer_float')) throw new Error('This computer’s graphics driver does not support WebGL 2 with float textures.');
    this.gl = gl; gl.getExtension('EXT_texture_filter_anisotropic'); this.maxTex = Math.min(gl.getParameter(gl.MAX_TEXTURE_SIZE), 8192);
    for (const [k, f] of Object.entries({ UNPACK, PROBE, ROOM, OBJ, COMP, DOWN, BLUR, FINAL })) this.pr[k] = this.program(VS, f, k);
    this.fbo = gl.createFramebuffer()!; gl.bindVertexArray(gl.createVertexArray()); this.one = this.solid();
  }
  private solid() { const gl = this.gl, t = gl.createTexture()!; gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([128, 128, 128, 255])); return t; }
  private program(v: string, f: string, name: string): Prog {
    const gl = this.gl, p = gl.createProgram()!;
    for (const [t, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]] as [number, string][]) { const sh = gl.createShader(t)!; gl.shaderSource(sh, s); gl.compileShader(sh); if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error(name + ': ' + gl.getShaderInfoLog(sh)); gl.attachShader(p, sh); }
    gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(name + ': ' + gl.getProgramInfoLog(p));
    const u: Prog['u'] = {}, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
    for (let i = 0; i < n; i++) { const nm = gl.getActiveUniform(p, i)!.name; u[nm.replace('[0]', '')] = gl.getUniformLocation(p, nm); }
    return { p, u };
  }
  private bind(unit: number, tex: WebGLTexture, target?: number) { const gl = this.gl; gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(target ?? gl.TEXTURE_2D, tex); }
  private target(key: string, w: number, h: number) {
    const gl = this.gl; let r = this.targets.get(key);
    if (!r || r.w !== w || r.h !== h) {
      if (r) gl.deleteTexture(r.t);
      const t = gl.createTexture()!; this.bind(0, t); gl.texStorage2D(gl.TEXTURE_2D, key === 'probe' ? 9 : 1, gl.RGBA16F, w, h);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, key === 'probe' ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, key === 'probe' ? gl.REPEAT : gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      r = { t, w, h }; this.targets.set(key, r);
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.fbo); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, r.t, 0); gl.viewport(0, 0, w, h); return r.t;
  }
  private draw() { this.gl.drawArrays(this.gl.TRIANGLES, 0, 3); }

  /** Upload a region of decoded frames as linear RGBA16F layers. */
  private async upload(frames: VideoFrame[], scales: number[], plain: (i: number) => boolean, lg: number[], rect?: { x: number; y: number; width: number; height: number }): Promise<Layers> {
    const gl = this.gl, W = frames[0].codedWidth, H = frames[0].codedHeight, r = rect ?? { x: 0, y: 0, width: W, height: H };
    const tex = gl.createTexture()!; this.bind(3, tex, gl.TEXTURE_2D_ARRAY); gl.texStorage3D(gl.TEXTURE_2D_ARRAY, 1, gl.RGBA16F, r.width, r.height, frames.length);
    for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D_ARRAY, k, v);
    const planes = [0, 1, 2].map(() => gl.createTexture()!), n = r.width * r.height, buf = new Uint16Array(n * 3);
    planes.forEach((t, i) => { this.bind(i, t); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.R16UI, r.width, r.height); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST); });
    const layout = [0, 1, 2].map(i => ({ offset: i * n * 2, stride: r.width * 2 }));
    for (let i = 0; i < frames.length; i++) {
      await frames[i].copyTo(buf, { rect: r, layout });
      gl.pixelStorei(gl.UNPACK_ALIGNMENT, 2);
      planes.forEach((t, k) => { this.bind(k, t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, r.width, r.height, gl.RED_INTEGER, gl.UNSIGNED_SHORT, buf, k * n); });
      const { p, u } = this.pr.UNPACK; gl.useProgram(p); gl.uniform1i(u.Y, 0); gl.uniform1i(u.U, 1); gl.uniform1i(u.V, 2);
      gl.uniform1f(u.scale, scales[i] ?? 1); gl.uniform2f(u.lg, lg[0], lg[1]); gl.uniform1i(u.plain, plain(i) ? 1 : 0);
      gl.bindFramebuffer(gl.FRAMEBUFFER, this.fbo); gl.framebufferTextureLayer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, tex, 0, i); gl.viewport(0, 0, r.width, r.height); gl.disable(gl.BLEND); this.draw();
    }
    planes.forEach(t => gl.deleteTexture(t));
    return { tex, w: r.width, h: r.height, rect: [r.x / W, r.y / H, r.width / W, r.height / H], bytes: n * 8 * frames.length };
  }
  private roomData(room: Room) {
    let p = this.rooms.get(room.id);
    if (!p) {
      p = (async () => {
        const [a, b] = await Promise.all([decode(`rooms/${room.id}/light.ivf`), decode(`rooms/${room.id}/probe.ivf`)]);
        const light = await this.upload(a, room.lightScale.flatMap(s => [s, 1]), i => i % 2 === 1, room.log), probe = await this.upload(b, room.probeScale, () => false, room.log);
        a.concat(b).forEach(f => f.close()); return { light, probe };
      })(); this.rooms.set(room.id, p); p.catch(() => this.rooms.delete(room.id));
    }
    return p;
  }
  /** Layers of one view; small ones stay resident, large ones are kept for the last few views. */
  view(room: Room, view: string, tier: 'sm' | 'hd'): Promise<Layers> {
    const key = `${room.id}/${view}.${tier}`, hit = this.cache.get(key);
    if (hit) { this.cache.delete(key); this.cache.set(key, hit); return Promise.resolve(hit); }
    let p = this.pending.get(key);
    if (!p) {
      p = (async () => {
        const f = await decode(`rooms/${key}.ivf`), v = room.views.find(x => x.id === view), l = await this.upload(f, [...v.scale, 1, 1, 1], i => i === 6, room.log);
        f.forEach(x => x.close()); this.cache.set(key, l);
        const big = [...this.cache.keys()].filter(k => k.endsWith('.hd')); while (big.length > 3) { const k = big.shift()!; this.gl.deleteTexture(this.cache.get(k)!.tex); this.cache.delete(k); }
        return l;
      })().finally(() => this.pending.delete(key)); this.pending.set(key, p);
    }
    return p;
  }
  ready(room: Room, view: string, tier: Tier) { return this.cache.has(`${room.id}/${view}.${tier}`) && this.rooms.has(room.id); }

  uploadArt(img: ImageBitmap | OffscreenCanvas, relief: OffscreenCanvas): ArtGL {
    const gl = this.gl, mk = (src: TexImageSource, srgb: boolean) => {
      const t = gl.createTexture()!; this.bind(0, t); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
      gl.texImage2D(gl.TEXTURE_2D, 0, srgb ? gl.SRGB8_ALPHA8 : gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, src); gl.generateMipmap(gl.TEXTURE_2D);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      const an = gl.getExtension('EXT_texture_filter_anisotropic'); if (an) gl.texParameterf(gl.TEXTURE_2D, an.TEXTURE_MAX_ANISOTROPY_EXT, 8); return t;
    };
    return { color: mk(img, true), relief: mk(relief, false), w: img.width, h: img.height };
  }
  freeArt(a: ArtGL) { this.gl.deleteTexture(a.color); this.gl.deleteTexture(a.relief); }

  private main(room: Room, viewId: string, L: Layers, data: { light: Layers; probe: Layers }, hang: Hang, scene: Scene, crop: number[], outW: number, outH: number, key: string, upscale: boolean) {
    const gl = this.gl, v = room.views.find(x => x.id === viewId), m = mix(room, scene), W = new Float32Array(m.w.flat());
    this.target('probe', 512, 256); { const { p, u } = this.pr.PROBE; gl.useProgram(p); this.bind(0, data.probe.tex, gl.TEXTURE_2D_ARRAY); gl.uniform1i(u.L, 0); gl.uniform3fv(u.W, W); this.draw(); }
    const probe = this.targets.get('probe')!.t; this.bind(0, probe); gl.generateMipmap(gl.TEXTURE_2D);
    const room_ = this.target(key + 'R', outW, outH); this.setup(this.pr.ROOM, room, v, L, data, hang, m, W, probe, crop, outW, outH, upscale); this.draw();
    const obj = this.target(key + 'O', outW, outH); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
    const box = hang.art && this.bounds(room, viewId, hang, crop, outW, outH);
    if (box) {
      this.setup(this.pr.OBJ, room, v, L, data, hang, m, W, probe, crop, outW, outH, upscale); const u = this.pr.OBJ.u, N = 4;
      gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); gl.enable(gl.SCISSOR_TEST); gl.scissor(box[0], box[1], box[2], box[3]); gl.uniform1f(u.weight, 1 / (N * N));
      for (let j = 0; j < N; j++) for (let k = 0; k < N; k++) { gl.uniform2f(u.jit, ((j + (k + .5) / N) / N - .5) * 1.1, ((k + (j + .5) / N) / N - .5) * 1.1); this.draw(); }
      gl.disable(gl.BLEND); gl.disable(gl.SCISSOR_TEST);
    }
    const out = this.target(key, outW, outH), c = this.pr.COMP; gl.useProgram(c.p); this.bind(0, room_); this.bind(1, obj); gl.uniform1i(c.u.A, 0); gl.uniform1i(c.u.B, 1); this.draw(); return out;
  }
  /** Pixel rectangle (GL orientation) that the hung piece can cover. */
  private bounds(room: Room, view: string, h: Hang, crop: number[], w: number, ht: number) {
    const f = h.frame, e = f.on ? f.face + f.gap + f.mat : 0, D = f.on ? f.depth : h.depth, X = h.w / 2 + e, Z = h.h / 2 + e; let a = 1e9, b = 1e9, c = -1e9, d = -1e9;
    for (const x of [-X, X]) for (const z of [-Z, Z]) for (const y of [0, -D]) { const q = toPicture(room, view, h.x + x, h.z + z, y); a = Math.min(a, q.u); c = Math.max(c, q.u); b = Math.min(b, q.v); d = Math.max(d, q.v); }
    const x0 = Math.max(0, Math.floor((a - crop[0]) / crop[2] * w) - 2), x1 = Math.min(w, Math.ceil((c - crop[0]) / crop[2] * w) + 2), y0 = Math.max(0, Math.floor((b - crop[1]) / crop[3] * ht) - 2), y1 = Math.min(ht, Math.ceil((d - crop[1]) / crop[3] * ht) + 2);
    return x1 > x0 && y1 > y0 ? [x0, ht - y1, x1 - x0, y1 - y0] : null;
  }
  private setup({ p, u }: Prog, room: Room, v: any, L: Layers, data: { light: Layers; probe: Layers }, hang: Hang, m: ReturnType<typeof mix>, W: Float32Array, probe: WebGLTexture, crop: number[], outW: number, outH: number, upscale: boolean) {
    const gl = this.gl; gl.useProgram(p); gl.uniform2f(u.px, crop[2] / outW, crop[3] / outH);
    this.bind(0, L.tex, gl.TEXTURE_2D_ARRAY); this.bind(1, data.light.tex, gl.TEXTURE_2D_ARRAY); this.bind(2, hang.art?.color ?? this.one); this.bind(3, hang.art?.relief ?? this.one); this.bind(4, probe);
    gl.uniform1i(u.L, 0); gl.uniform1i(u.F, 1); gl.uniform1i(u.art, 2); gl.uniform1i(u.relief, 3); gl.uniform1i(u.probe, 4);
    gl.uniform4fv(u.crop, crop); gl.uniform4fv(u.rect, L.rect); gl.uniform2f(u.texSize, L.w, L.h); gl.uniform1f(u.cubic, upscale ? 1 : 0); gl.uniform3fv(u.W, W);
    const M = v.m; gl.uniformMatrix3fv(u.camR, false, [M[0][0], M[1][0], M[2][0], M[0][1], M[1][1], M[2][1], M[0][2], M[1][2], M[2][2]]); gl.uniform3f(u.camP, M[0][3], M[1][3], M[2][3]);
    gl.uniform2f(u.lens, v.sensor / v.lens, 0); gl.uniform2f(u.shift, v.shift[0], v.shift[1]); gl.uniform1f(u.aspect, v.aspect); gl.uniform4fv(u.wall, room.wall);
    gl.uniform3fv(u.suns, ['sun_am', 'sun_noon', 'sun_pm'].flatMap(k => room.suns[k]));
    const f = hang.frame; gl.uniform1f(u.hasArt, hang.art ? 1 : 0); gl.uniform2f(u.C, hang.x, hang.z); gl.uniform2f(u.H, hang.w / 2, hang.h / 2);
    gl.uniform4f(u.fr, f.face, f.depth, f.on ? f.gap : 0, f.on ? f.mat : 0); gl.uniform4f(u.cv, hang.depth, f.recess, hang.edge, f.glass); gl.uniform4f(u.fcol, f.color[0], f.color[1], f.color[2], f.metal); gl.uniform4f(u.fmt, f.rough, f.wood, f.profile, f.on ? 1 : 0);
    gl.uniform3f(u.surf, hang.relief, hang.rough, hang.tesserae); gl.uniform3fv(u.matCol, f.matColor);
    gl.uniform3fv(u.outDay, m.outDay); gl.uniform3fv(u.outNight, m.outNight); gl.uniform3fv(u.skyCol, m.skyCol); gl.uniform1f(u.desat, m.desat); gl.uniform1f(u.rain, m.rain); gl.uniform1f(u.skyMix, m.skyMix);
    const w = room.windows.slice(0, 4); gl.uniform1i(u.nWin, w.length); const pad = (a: number[]) => new Float32Array([...a, ...Array(12).fill(0)].slice(0, 12));
    gl.uniform3fv(u.wP, pad(w.flatMap(x => x.p))); gl.uniform3fv(u.wU, pad(w.flatMap(x => x.u))); gl.uniform3fv(u.wV, pad(w.flatMap(x => x.v))); gl.uniform1fv(u.wOpen, [...w.map(x => x.open ? 1 : 0), 0, 0, 0, 0].slice(0, 4));
  }
  private glow(src: WebGLTexture, w: number, h: number) {
    const gl = this.gl, bw = 480, bh = Math.max(2, Math.round(480 * h / w));
    const a = this.target('b0', bw, bh); let q = this.pr.DOWN; gl.useProgram(q.p); this.bind(0, src); gl.uniform1i(q.u.T, 0); gl.uniform2f(q.u.px, .25 / bw, .25 / bh); gl.uniform1f(q.u.first, 1); this.draw();
    q = this.pr.BLUR; gl.useProgram(q.p); gl.uniform1i(q.u.T, 0);
    const b = this.target('b1', bw, bh); gl.useProgram(q.p); this.bind(0, a); gl.uniform2f(q.u.px, 1.3 / bw, 0); this.draw();
    const c = this.target('b2', bw, bh); gl.useProgram(q.p); this.bind(0, b); gl.uniform2f(q.u.px, 0, 1.3 / bh); this.draw(); return c;
  }
  private finish(src: WebGLTexture, bloom: WebGLTexture | null, w: number, h: number, part: number[], full: number[], grain: number) {
    const gl = this.gl; if (this.canvas.width !== w || this.canvas.height !== h) { this.canvas.width = w; this.canvas.height = h; }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, w, h); const { p, u } = this.pr.FINAL; gl.useProgram(p); this.bind(0, src); this.bind(1, bloom ?? this.one); gl.uniform1i(u.T, 0); gl.uniform1i(u.B, 1);
    gl.uniform4fv(u.part, part); gl.uniform1f(u.bloom, bloom ? .22 : 0); gl.uniform1f(u.grain, grain); gl.uniform1f(u.seed, 3); gl.uniform2f(u.res, full[0], full[1]); this.draw();
  }
  private lock: Promise<unknown> = Promise.resolve();
  private serial<T>(f: () => Promise<T>): Promise<T> { const r = this.lock.then(f, f); this.lock = r.catch(() => { }); return r; }

  /** Interactive picture drawn into a 2D canvas. */
  async preview(room: Room, view: string, tier: 'sm' | 'hd', getHang: () => Hang, scene: Scene, dst: HTMLCanvasElement, crop = [0, 0, 1, 1]) {
    // Everything after the last await runs in one go, so the artwork and layers cannot be freed under it.
    this.view(room, view, tier).catch(() => { }); const data = await this.roomData(room), L = await this.view(room, view, tier), hang = getHang();
    const w = dst.width, h = dst.height, t = this.main(room, view, L, data, hang, scene, crop, w, h, tier === 'sm' ? 'thumb' : 'main', false), b = tier === 'hd' ? this.glow(t, w, h) : null;
    this.finish(t, b, w, h, [0, 0, 1, 1], [w, h], tier === 'hd' ? .012 : 0); dst.getContext('2d')!.drawImage(this.canvas, 0, 0);
  }
  /** Full-quality picture, rendered in strips so it fits on modest graphics cards. */
  exportImage(room: Room, view: string, hang: Hang, scene: Scene, crop: number[], outW: number, outH: number, onStep?: (f: number) => void): Promise<OffscreenCanvas> {
    return this.serial(async () => {
      const [small, data] = await Promise.all([this.view(room, view, 'hd'), this.roomData(room)]);
      const pw = 960, ph = Math.round(960 * outH / outW); const bloomSrc = () => this.glow(this.main(room, view, small, data, hang, scene, crop, pw, ph, 'exp', false), pw, ph);
      const v = room.views.find(x => x.id === view), frames = await decode(`rooms/${room.id}/${view}.4k.ivf`), FW = frames[0].codedWidth, FH = frames[0].codedHeight;
      const out = new OffscreenCanvas(outW, outH), ctx = out.getContext('2d')!, strip = Math.max(128, Math.floor(4.2e6 / outW)), up = outW / (crop[2] * FW) > 1.02;
      try {
        for (let y = 0; y < outH; y += strip) {
          const h = Math.min(strip, outH - y), c = [crop[0], crop[1] + crop[3] * y / outH, crop[2], crop[3] * h / outH], pad = 56;
          const x0 = Math.max(0, Math.floor(c[0] * FW) - pad) & ~1, x1 = Math.min(FW, Math.ceil((c[0] + c[2]) * FW) + pad + 1) & ~1, y0 = Math.max(0, Math.floor(c[1] * FH) - pad) & ~1, y1 = Math.min(FH, Math.ceil((c[1] + c[3]) * FH) + pad + 1) & ~1;
          const L = await this.upload(frames, [...v.scale, 1, 1, 1], i => i === 6, room.log, { x: x0, y: y0, width: x1 - x0, height: y1 - y0 });
          const b = bloomSrc(), t = this.main(room, view, L, data, hang, scene, c, outW, h, 'strip', up);
          this.finish(t, b, outW, h, [0, y / outH, 1, h / outH], [outW, outH], .010); ctx.drawImage(this.canvas, 0, y); this.gl.deleteTexture(L.tex); onStep?.((y + h) / outH);
          await new Promise(r => setTimeout(r));
        }
      } finally { frames.forEach(f => f.close()); for (const k of ['strip', 'stripR', 'stripO', 'exp', 'expR', 'expO']) { const t = this.targets.get(k); if (t) { this.gl.deleteTexture(t.t); this.targets.delete(k); } } }
      return out;
    });
  }
}

/** Where a pixel of the picture (0..1) meets the hero wall. */
export function toWall(room: Room, view: string, u: number, v: number) {
  const c = room.views.find(x => x.id === view), k = c.sensor / c.lens, M = c.m, a = [(u - .5 + c.shift[0]) * k, ((.5 - v) / c.aspect + c.shift[1]) * k, -1];
  const d = [0, 1, 2].map(i => M[i][0] * a[0] + M[i][1] * a[1] + M[i][2] * a[2]), t = -M[1][3] / d[1]; return { x: M[0][3] + d[0] * t, z: M[2][3] + d[2] * t };
}
/** Projects a wall point to the picture (0..1). */
export function toPicture(room: Room, view: string, x: number, z: number, y = 0) {
  const c = room.views.find(q => q.id === view), k = c.sensor / c.lens, M = c.m, d = [x - M[0][3], y - M[1][3], z - M[2][3]], q = [0, 1, 2].map(j => M[0][j] * d[0] + M[1][j] * d[1] + M[2][j] * d[2]);
  return { u: q[0] / -q[2] / k + .5 - c.shift[0], v: .5 - (q[1] / -q[2] / k - c.shift[1]) * c.aspect };
}
