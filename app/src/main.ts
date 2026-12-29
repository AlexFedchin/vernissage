import '@fontsource-variable/instrument-sans/index.css'; import '@fontsource/instrument-serif/400.css'; import './style.css';
import { Engine, toPicture, toWall, type ArtGL, type Hang, type Room } from './engine';
import { KINDS, decodeImage, fit, reliefMap, rotate90, sample, straighten, type Kind, type Pt } from './artwork';
import type { Scene, Time, Weather } from './look';
import { I } from './icons'; import { cropDialog, exportDialog, creditsDialog } from './dialogs';

declare global { interface Window { host: { openImage(): Promise<{ name: string; data: ArrayBuffer } | null>; chooseFolder(last?: string): Promise<string | null>; save(folder: string, name: string, data: ArrayBuffer): Promise<string>; reveal(f: string): void }; vernissage: any } }
export type FrameId = 'none' | 'black' | 'white' | 'oak' | 'walnut' | 'brass' | 'gold';
type FrameDef = { label: string; face: number; depth: number; gap: number; color: number[]; metal: number; rough: number; wood: number; profile: number; css: string };
const FRAMES: Record<FrameId, FrameDef> = {
  none: { label: 'No frame', face: 0, depth: 0, gap: 0, color: [0, 0, 0], metal: 0, rough: .5, wood: 0, profile: 0, css: 'transparent' },
  black: { label: 'Black', face: .014, depth: .03, gap: 0, color: [.016, .015, .015], metal: 0, rough: .42, wood: .25, profile: 0, css: '#1d1b1a' },
  white: { label: 'White', face: .016, depth: .03, gap: 0, color: [.78, .77, .74], metal: 0, rough: .45, wood: 0, profile: 0, css: '#f7f5f0' },
  oak: { label: 'Oak', face: .02, depth: .032, gap: 0, color: [.55, .36, .20], metal: 0, rough: .55, wood: 1, profile: 0, css: '#c59d6e' },
  walnut: { label: 'Walnut', face: .024, depth: .034, gap: 0, color: [.19, .095, .05], metal: 0, rough: .48, wood: 1, profile: 1, css: '#6d4630' },
  brass: { label: 'Brass floater', face: .005, depth: .04, gap: .008, color: [.80, .58, .29], metal: 1, rough: .28, wood: 0, profile: 0, css: 'linear-gradient(135deg,#e3c27c,#a67c39)' },
  gold: { label: 'Gilded', face: .07, depth: .05, gap: 0, color: [.80, .53, .21], metal: .9, rough: .36, wood: 0, profile: 2, css: 'linear-gradient(135deg,#f0d38a,#b98a3c 60%,#8a6326)' },
};
const TIMES: [Time, string][] = [['morning', 'Morning'], ['noon', 'Midday'], ['golden', 'Golden hour'], ['dusk', 'Dusk'], ['night', 'Night']];
const WEATHER: [Weather, string][] = [['clear', 'Clear'], ['cloudy', 'Cloudy'], ['rain', 'Rain']];
const VIEW_NAMES: Record<string, string> = { front: 'Front', left: 'From the left', right: 'From the right', close: 'Close-up' };
const ORDER = ['front', 'left', 'right', 'close'];

const saved = (() => { try { return JSON.parse(localStorage.getItem('settings') ?? '{}'); } catch { return {}; } })();
export const S = {
  room: 'nordic', view: 'front', time: 'noon' as Time, weather: 'clear' as Weather, lamps: null as number | null, spot: null as number | null,
  kind: 'painting' as Kind, unit: 'cm' as 'cm' | 'in', w: .9, h: .675, lock: true, depth: 3.5, texture: .5, shine: .45, edge: 0, frame: 'none' as FrameId, mat: 0, glass: false, x: null as number | null, z: null as number | null, ...saved,
};
S.x = S.z = null;
let rooms: Room[] = [], engine: Engine, original: OffscreenCanvas | null = null, corners: Pt[] = [[0, 0], [1, 0], [1, 1], [0, 1]], flat: OffscreenCanvas | null = null, art: ArtGL | null = null, title = 'Artwork';
const persist = () => localStorage.setItem('settings', JSON.stringify({ ...S, x: null, z: null }));
export const $ = <T extends HTMLElement = HTMLElement>(q: string, r: ParentNode = document) => r.querySelector(q) as T;
const room = () => rooms.find(r => r.id === S.room)!;
export const viewName = (v: string) => VIEW_NAMES[v] ?? v;
const scene = (): Scene => ({ time: S.time, weather: S.weather, lamps: S.lamps, spot: S.spot });
const outer = () => { const f = FRAMES[S.frame as FrameId], m = S.frame === 'none' ? 0 : S.mat / 100, e = f.face * scaleF(f) + f.gap + m; return { w: S.w + 2 * e, h: S.h + 2 * e }; };
const scaleF = (f: FrameDef) => f.profile === 2 ? Math.min(1.5, Math.max(.45, Math.min(S.w, S.h) / .8)) : Math.min(1.35, Math.max(.6, .55 + Math.min(S.w, S.h) * .55));

/** Default hang: centred, at eye level, but always clear of the furniture below. */
function place(r: Room) {
  const o = outer(), [x0, x1, z0, z1] = r.wall, free = z1 - z0, z = o.h > free ? z0 + o.h / 2 : Math.min(Math.max(r.art[1], z0 + o.h / 2 + .06), z1 - o.h / 2); return { x: Math.min(Math.max(r.art[0], x0), x1), z };
}
export function hang(r = room(), own = r.id === S.room): Hang {
  const f = FRAMES[S.frame as FrameId], k = scaleF(f), K = KINDS[S.kind as Kind], on = S.frame !== 'none', p = place(r), depth = S.depth / 100, rec = f.gap ? .004 : on ? .007 : 0, d = Math.max(f.depth * Math.sqrt(k), on && S.mat === 0 ? depth + rec : 0, .016);
  return {
    art, w: S.w, h: S.h, x: own && S.x !== null ? S.x : p.x, z: own && S.z !== null ? S.z : p.z, depth, edge: S.edge,
    frame: { on, face: f.face * k, depth: d, gap: f.gap, mat: S.mat / 100, matColor: [.86, .845, .80], color: f.color, metal: f.metal, rough: f.rough, wood: f.wood, profile: f.profile, recess: rec, glass: on && S.glass ? .8 : 0 },
    relief: K.relief * S.texture * 2, rough: .92 - .84 * S.shine, tesserae: K.tesserae,
  };
}

// ---------------------------------------------------------------- layout
const seg = (name: string, items: [string, string][], val: string, icons = true) => `<div class="seg" role="radiogroup" aria-label="${name}">${items.map(([v, l]) => `<label title="${l}"><input type="radio" name="${name}" value="${v}" ${v === val ? 'checked' : ''}><span>${icons ? (I as any)[v] : ''}<b>${l}</b></span></label>`).join('')}</div>`;
function layout() {
  $('#app').innerHTML = `
  <header><h1>Vernissage</h1><div class="actions"><button class="quiet" id="credits">Credits</button><button class="primary" id="export" disabled>Export images</button></div></header>
  <nav aria-label="Interiors"><h2>Interiors</h2><div class="rooms" role="radiogroup" aria-label="Interior">${rooms.map(r => `<label class="room"><input type="radio" name="room" value="${r.id}" ${r.id === S.room ? 'checked' : ''}><span><canvas width="400" height="225"></canvas><em>${r.name}</em><small>${r.blurb}</small></span></label>`).join('')}</div></nav>
  <main><div class="stage"><div class="picture" tabindex="0" aria-label="Preview. Drag the artwork, or use the arrow keys, to move it on the wall."><canvas id="view"></canvas><canvas id="ghost"></canvas><i class="guide v"></i><i class="guide h"></i>
    <div class="drop" id="drop"><p>Drop your artwork here</p><button class="primary" id="choose">Choose an image</button><span>or try a sample <button class="link" data-sample="painting">painting</button> or <button class="link" data-sample="mosaic">mosaic</button></span></div>
    <output class="pill" id="pill"></output><div class="busy" id="busy"><i></i></div></div></div>
    <div class="under"><div class="angles" role="radiogroup" aria-label="Camera angle"></div><div class="light">${seg('time', TIMES, S.time)}<div class="row">${seg('weather', WEATHER, S.weather)}<div class="toggles"><button class="tog" id="lamps" title="Room lamps">${I.lamp}<b>Lamps</b></button><button class="tog" id="spot" title="Spotlight on the artwork">${I.spot}<b>Spotlight</b></button></div></div></div></div></main>
  <aside aria-label="Artwork"><section class="piece"><button class="thumb" id="replace" title="Change artwork"><canvas width="144" height="144"></canvas>${I.plus}</button><div><h2 id="title">Your artwork</h2><div class="links"><button class="link" id="replace2">Choose image</button><button class="link" id="crop" hidden>Crop and straighten</button></div></div></section>
   <section><h3>Type</h3><div class="chips" role="radiogroup" aria-label="Type">${Object.entries(KINDS).map(([k, v]) => `<label><input type="radio" name="kind" value="${k}" ${k === S.kind ? 'checked' : ''}><span>${v.label}</span></label>`).join('')}</div></section>
   <section><div class="head"><h3>Size</h3><div class="units">${seg('unit', [['cm', 'cm'], ['in', 'in']], S.unit, false)}</div></div><div class="size"><label>Width<input id="w" inputmode="decimal" autocomplete="off"></label><button class="icon" id="lock"></button><label>Height<input id="h" inputmode="decimal" autocomplete="off"></label></div><p class="note" id="note" role="status"></p></section>
   <section><h3>Frame</h3><div class="frames" role="radiogroup" aria-label="Frame">${Object.entries(FRAMES).map(([k, v]) => `<label title="${v.label}"><input type="radio" name="frame" value="${k}" ${k === S.frame ? 'checked' : ''}><i style="--c:${v.css}" class="${k}"></i><span class="sr">${v.label}</span></label>`).join('')}<b id="framename"></b></div>
    <div id="framed"><label class="slide">Mat<input type="range" id="mat" min="0" max="15" step="0.5"><output></output></label><label class="switch"><input type="checkbox" id="glass"><i></i>Glass</label></div></section>
   <details ${saved.fine ? 'open' : ''}><summary>${I.chevron}Surface and depth</summary><label class="slide">Texture<input type="range" id="texture" min="0" max="1" step="0.02"><output></output></label><label class="slide">Shine<input type="range" id="shine" min="0" max="1" step="0.02"><output></output></label><label class="slide">Depth<input type="range" id="depth" min="0.2" max="8" step="0.1"><output></output></label>
     <div class="edge" id="edge"><span>Edges</span>${seg('edge', [['0', 'Wrapped'], ['1', 'White'], ['2', 'Stone']], String(S.edge), false)}</div></details>
   <section class="foot"><button class="link" id="recenter">Reset position</button></section></aside><div id="toast" role="status"></div>`;
}

// ---------------------------------------------------------------- rendering
let wanted = 0, drawing = false, fadeNext = false;
export function draw(fade = false) { fadeNext ||= fade; wanted++; if (!drawing) loop(); queueThumbs(); }
async function loop() {
  drawing = true;
  while (wanted) {
    wanted = 0; await new Promise(r => requestAnimationFrame(r)); const r = room(), cv = $<HTMLCanvasElement>('#view'), box = $('.picture').getBoundingClientRect(), dpr = window.devicePixelRatio || 1, w = Math.min(2560, Math.round(box.width * dpr)), h = Math.round(w * 9 / 16); if (w < 16) continue;
    const slow = !engine.ready(r, S.view, 'hd'), timer = slow ? setTimeout(() => $('#busy').classList.add('on'), 250) : 0;
    try {
      const tmp = scratch(w, h); await engine.preview(r, S.view, 'hd', () => hang(r, true), scene(), tmp);
      if (fadeNext && cv.width > 16 && !matchMedia('(prefers-reduced-motion: reduce)').matches) { const g = $<HTMLCanvasElement>('#ghost'); g.width = cv.width; g.height = cv.height; g.getContext('2d')!.drawImage(cv, 0, 0); g.style.transition = 'none'; g.style.opacity = '1'; g.offsetWidth; g.style.transition = ''; g.style.opacity = '0'; }
      fadeNext = false; if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; } cv.getContext('2d')!.drawImage(tmp, 0, 0); $('.picture').classList.add('live');
    } catch (e) { console.error(e); toast('This interior could not be loaded. Reinstalling Vernissage usually fixes missing files.'); }
    clearTimeout(timer); $('#busy').classList.remove('on'); layoutDrop();
  }
  drawing = false; document.body.dataset.idle = String(Number(document.body.dataset.idle ?? 0) + 1);
}
let sc: HTMLCanvasElement | null = null; const scratch = (w: number, h: number) => { sc ??= document.createElement('canvas'); if (sc.width !== w || sc.height !== h) { sc.width = w; sc.height = h; } return sc; };
let tq = 0, trun = 0;
function queueThumbs() { clearTimeout(tq); tq = window.setTimeout(thumbs, 160); }
async function thumbs() {
  const run = ++trun, jobs: (() => Promise<void>)[] = [];
  for (const v of ORDER.filter(v => room().views.some(q => q.id === v))) { const c = $<HTMLCanvasElement>(`.angles [data-v="${v}"] canvas`); if (c) jobs.push(() => engine.preview(room(), v, 'sm', () => hang(), scene(), c)); }
  for (const r of rooms) { const c = $<HTMLCanvasElement>(`.room input[value="${r.id}"] + span canvas`); jobs.push(() => engine.preview(r, 'left', 'sm', () => hang(r), scene(), c)); }
  for (const j of jobs) { if (run !== trun) return; try { await j(); } catch (e) { console.error(e); } await new Promise(r => setTimeout(r)); }
  document.body.dataset.thumbs = String(run);
}
function angles() { $('.angles').innerHTML = ORDER.filter(v => room().views.some(q => q.id === v)).map(v => `<label data-v="${v}"><input type="radio" name="view" value="${v}" ${v === S.view ? 'checked' : ''}><span><canvas width="400" height="225"></canvas><b>${viewName(v)}</b></span></label>`).join(''); }
/** The empty state sits on the wall itself, where the piece will hang. */
function layoutDrop() {
  const d = $('#drop'); d.hidden = !!art; if (art) return; const r = room(), a = toPicture(r, S.view, r.art[0], r.art[1]); d.style.left = `${a.u * 100}%`; d.style.top = `${Math.min(.5, Math.max(.3, a.v)) * 100}%`;
}

// ---------------------------------------------------------------- controls
const U = () => S.unit === 'cm' ? 100 : 39.3700787, fmt = (m: number) => String(+(m * U()).toFixed(S.unit === 'cm' ? 1 : 2));
function sync() {
  ($('#w') as HTMLInputElement).value = fmt(S.w); ($('#h') as HTMLInputElement).value = fmt(S.h);
  const l = $('#lock'); l.innerHTML = S.lock ? I.link : I.unlink; l.setAttribute('aria-pressed', String(S.lock)); l.title = S.lock ? 'Proportions follow the image' : 'Proportions unlocked: the image is cropped to fit';
  l.setAttribute('aria-label', l.title);
  for (const [id, f] of [['mat', (v: number) => v ? `${S.unit === 'cm' ? v : +(v / 2.54).toFixed(1)} ${S.unit}` : 'None'], ['texture', (v: number) => `${Math.round(v * 100)}%`], ['shine', (v: number) => `${Math.round(v * 100)}%`], ['depth', (v: number) => `${S.unit === 'cm' ? (+v).toFixed(1) : (v / 2.54).toFixed(2)} ${S.unit}`]] as [string, (v: number) => string][]) { const i = $<HTMLInputElement>('#' + id); i.value = String((S as any)[id]); i.nextElementSibling!.textContent = f((S as any)[id]); i.style.setProperty('--p', `${(+i.value - +i.min) / (+i.max - +i.min) * 100}%`); }
  $<HTMLInputElement>('#glass').checked = S.glass; $('#framed').hidden = S.frame === 'none'; $('#edge').hidden = S.frame !== 'none'; $('#framename').textContent = FRAMES[S.frame as FrameId].label;
  $<HTMLInputElement>('#texture').disabled = !KINDS[S.kind as Kind].relief;
  for (const k of ['kind', 'frame', 'room', 'time', 'weather', 'view', 'edge', 'unit']) { const i = $<HTMLInputElement>(`input[name="${k}"][value="${(S as any)[k]}"]`); if (i) i.checked = true; }
  const nightish = S.time === 'dusk' || S.time === 'night', lamps = S.lamps ?? (nightish ? 1 : 0), spot = S.spot ?? (nightish ? 1 : 0); $('#lamps').setAttribute('aria-pressed', String(!!lamps)); $('#spot').setAttribute('aria-pressed', String(!!spot));
  $<HTMLButtonElement>('#export').disabled = !art; $('#crop').hidden = !original; $('#replace2').textContent = original ? 'Change image' : 'Choose image'; $('#title').textContent = original ? title : 'Your artwork'; $('#replace').classList.toggle('has', !!original);
  const o = outer(), [x0, x1, z0, z1] = room().wall, big = o.w > x1 - x0 || o.h > z1 - z0, n = $('#note'); n.textContent = '';
  if (art && big) { const alt = rooms.filter(r => r.wall[1] - r.wall[0] >= o.w && r.wall[3] - r.wall[2] >= o.h).sort((a, b) => (b.wall[1] - b.wall[0]) - (a.wall[1] - a.wall[0]))[0]; n.innerHTML = `Larger than the free wall here (${fmt(x1 - x0)} × ${fmt(z1 - z0)} ${S.unit}).${alt ? ` <button class="link" data-go="${alt.id}">Try ${alt.name}</button>` : ''}`; }
  persist();
}
function num(v: string) { const x = parseFloat(v.replace(',', '.')); return isFinite(x) && x > 0 ? x : null; }
function setSize(which: 'w' | 'h', raw: string) {
  const v = num(raw); if (v === null) return sync(); const m = Math.min(8, Math.max(.03, v / U())), k = flat ? flat.width / flat.height : S.w / S.h;
  S[which] = m; if (S.lock) { if (which === 'w') S.h = m / k; else S.w = m * k; } keepOnWall(); if (!S.lock) retexture(); sync(); draw();
}
function keepOnWall() { if (S.x === null) return; const o = outer(), [x0, x1, z0, z1] = room().wall, c = (v: number, a: number, b: number) => a > b ? (a + b) / 2 : Math.min(b, Math.max(a, v)); S.x = c(S.x, x0 + o.w / 2, x1 - o.w / 2); S.z = c(S.z!, z0 + o.h / 2, z1 - o.h / 2); }

/** Rebuild GPU textures. With unlocked proportions the picture is cropped, never stretched. */
let relief: { src: OffscreenCanvas; kind: string; c: OffscreenCanvas } | null = null;
function retexture() {
  if (!flat) return; let src = flat; const want = S.w / S.h, have = flat.width / flat.height;
  if (!S.lock && Math.abs(want / have - 1) > .002) { const w = want > have ? flat.width : Math.round(flat.height * want), h = want > have ? Math.round(flat.width / want) : flat.height; src = new OffscreenCanvas(Math.max(1, w), Math.max(1, h)); src.getContext('2d', { willReadFrequently: true })!.drawImage(flat, (w - flat.width) / 2, (h - flat.height) / 2); }
  if (!relief || relief.src !== src || relief.kind !== S.kind) relief = { src, kind: S.kind, c: reliefMap(src, S.kind) };
  const old = art; art = engine.uploadArt(src, relief.c); if (old) engine.freeArt(old);
  const t = $<HTMLCanvasElement>('#replace canvas'), x = t.getContext('2d')!, k = Math.min(t.width / src.width, t.height / src.height); x.clearRect(0, 0, t.width, t.height); x.imageSmoothingQuality = 'high'; x.drawImage(src, (t.width - src.width * k) / 2, (t.height - src.height * k) / 2, src.width * k, src.height * k);
}
function applyFlat(keepWidth = false) {
  if (!original) return; flat = straighten(original, corners); const k = flat.width / flat.height;
  if (S.lock || !keepWidth) { S.lock = true; if (keepWidth) S.h = S.w / k; else { const area = Math.sqrt(S.w * S.h); S.w = area * Math.sqrt(k); S.h = area / Math.sqrt(k); const r = (v: number) => Math.max(.05, Math.round(v * 100 / 5) * 5 / 100); if (k >= 1) { S.w = r(S.w); S.h = S.w / k; } else { S.h = r(S.h); S.w = S.h * k; } } }
  S.x = S.z = null; retexture(); sync(); draw();
}
async function load(name: string, get: () => Promise<OffscreenCanvas>) {
  $('#busy').classList.add('on'); await new Promise(r => setTimeout(r, 30));
  try { const c = await get(), x = c.getContext('2d', { willReadFrequently: true })!; x.globalCompositeOperation = 'destination-over'; x.fillStyle = '#fff'; x.fillRect(0, 0, c.width, c.height); x.globalCompositeOperation = 'source-over'; original = c; title = name.replace(/\.[^.]+$/, '').replace(/[_]+/g, ' ').trim() || 'Artwork'; corners = [[0, 0], [1, 0], [1, 1], [0, 1]]; applyFlat(); }
  catch (e) { console.error(e); toast('That file could not be opened as an image. Try a JPG, PNG, WebP or TIFF.'); }
  $('#busy').classList.remove('on');
}
const loadData = (name: string, data: ArrayBuffer) => load(name, async () => fit(await decodeImage(data, name), engine.maxTex));
async function choose() { const f = await window.host.openImage(); if (f) loadData(f.name, f.data); }
function setKind(k: Kind) { S.kind = k; const K = KINDS[k]; S.depth = K.depth; S.texture = K.texture; S.shine = K.shine; S.edge = K.edge; if (k === 'print' && S.frame === 'none') { S.frame = 'oak'; S.mat = 5; S.glass = true; } retexture(); }

export function toast(msg: string, action?: { label: string; run: () => void }) { const t = $('#toast'); t.textContent = msg; if (action) { const b = document.createElement('button'); b.className = 'link'; b.textContent = action.label; b.onclick = action.run; t.append(b); } t.classList.add('on'); clearTimeout((t as any)._t); (t as any)._t = setTimeout(() => t.classList.remove('on'), action ? 8000 : 5000); }

function wire() {
  document.addEventListener('change', e => {
    const i = e.target as HTMLInputElement, v = i.value; if (i.closest('dialog')) return;
    switch (i.name) {
      case 'room': S.room = v; S.x = S.z = null; angles(); sync(); draw(true); break; case 'view': S.view = v; sync(); draw(true); break;
      case 'time': S.time = v as Time; S.lamps = S.spot = null; sync(); draw(true); break; case 'weather': S.weather = v as Weather; sync(); draw(true); break;
      case 'kind': setKind(v as Kind); sync(); draw(); break; case 'frame': S.frame = v as FrameId; if (S.frame === 'none') { S.mat = 0; S.glass = false; } keepOnWall(); sync(); draw(); break;
      case 'unit': S.unit = v as any; sync(); break; case 'edge': S.edge = +v; sync(); draw(); break;
    }
    if (i.id === 'w' || i.id === 'h') setSize(i.id, v); if (i.id === 'glass') { S.glass = i.checked; sync(); draw(); }
  });
  for (const id of ['mat', 'texture', 'shine', 'depth']) $('#' + id).addEventListener('input', e => { (S as any)[id] = +(e.target as HTMLInputElement).value; if (id === 'mat') keepOnWall(); sync(); draw(); });
  for (const id of ['w', 'h']) { $('#' + id).addEventListener('keydown', e => { const k = e.key; if (k === 'Enter') (e.target as HTMLInputElement).blur(); if (k === 'ArrowUp' || k === 'ArrowDown') { e.preventDefault(); const c = num((e.target as HTMLInputElement).value) ?? 0; setSize(id as any, String(c + (k === 'ArrowUp' ? 1 : -1) * (e.shiftKey ? 10 : 1))); } }); $('#' + id).addEventListener('focus', e => (e.target as HTMLInputElement).select()); }
  $('details').addEventListener('toggle', e => { (S as any).fine = (e.target as HTMLDetailsElement).open; persist(); });
  document.addEventListener('click', e => { const b = (e.target as HTMLElement).closest<HTMLElement>('[data-sample],[data-go]'); if (b?.dataset.sample) { const k = b.dataset.sample as 'painting' | 'mosaic'; load(k === 'mosaic' ? 'Sample mosaic' : 'Sample painting', async () => { S.w = S.h = 1.0; setKind(k); return sample(k); }); } if (b?.dataset.go) { S.room = b.dataset.go; S.x = S.z = null; angles(); sync(); draw(true); $(`.room input[value="${S.room}"]`).parentElement!.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); } });
  $('#choose').onclick = $('#replace').onclick = $('#replace2').onclick = choose;
  $('#lock').onclick = () => { S.lock = !S.lock; if (S.lock && flat) { S.h = S.w * flat.height / flat.width; keepOnWall(); retexture(); } sync(); draw(); };
  $('#lamps').onclick = () => { S.lamps = $('#lamps').getAttribute('aria-pressed') === 'true' ? 0 : 1; sync(); draw(true); }; $('#spot').onclick = () => { S.spot = $('#spot').getAttribute('aria-pressed') === 'true' ? 0 : 1; sync(); draw(true); };
  $('#recenter').onclick = () => { S.x = S.z = null; draw(); }; $('#credits').onclick = () => creditsDialog();
  $('#crop').onclick = async () => { if (!original) return; const r = await cropDialog(original, corners); if (r) { if (r.turns) for (let i = 0; i < r.turns; i++) original = rotate90(original!); corners = r.corners; applyFlat(true); } };
  const doExport = () => { if (art) exportDialog({ engine, room: room(), views: ORDER.filter(v => room().views.some(q => q.id === v)), title, hang: () => hang(), scene, timeLabel: TIMES.find(t => t[0] === S.time)![1], view: S.view }); }; $('#export').onclick = doExport;
  // files dropped or pasted anywhere
  let depth = 0; addEventListener('dragenter', e => { e.preventDefault(); if (++depth) document.body.classList.add('dragging'); }); addEventListener('dragleave', () => { if (--depth <= 0) { depth = 0; document.body.classList.remove('dragging'); } }); addEventListener('dragover', e => e.preventDefault());
  addEventListener('drop', async e => { e.preventDefault(); depth = 0; document.body.classList.remove('dragging'); const f = e.dataTransfer?.files[0]; if (f && !$('dialog[open]')) loadData(f.name, await f.arrayBuffer()); });
  addEventListener('paste', async e => { const f = [...(e.clipboardData?.files ?? [])].find(f => f.type.startsWith('image/')); if (f && !$('dialog[open]')) loadData(f.name === 'image.png' ? 'Pasted artwork' : f.name, await f.arrayBuffer()); });
  addEventListener('keydown', e => { if (!(e.ctrlKey || e.metaKey) || $('dialog[open]')) return; if (e.key === 'o') { e.preventDefault(); choose(); } if (e.key === 'e') { e.preventDefault(); doExport(); } });
  // moving the piece on the wall
  const pic = $('.picture'), at = (e: PointerEvent) => { const b = pic.getBoundingClientRect(); return toWall(room(), S.view, (e.clientX - b.left) / b.width, (e.clientY - b.top) / b.height); }; let grab: { x: number; z: number } | null = null;
  const over = (p: { x: number; z: number }) => { const h = hang(), o = outer(); return !!art && Math.abs(p.x - h.x) < o.w / 2 + .02 && Math.abs(p.z - h.z) < o.h / 2 + .02; };
  const guides = (sx: boolean, sz: boolean) => { const h = hang(), a = toPicture(room(), S.view, h.x, h.z); $('.guide.v').style.cssText = `left:${a.u * 100}%;opacity:${sx && S.view === 'front' ? 1 : 0}`; $('.guide.h').style.cssText = `top:${a.v * 100}%;opacity:${sz && S.view === 'front' ? 1 : 0}`; };
  const pill = () => { const h = hang(); $('#pill').textContent = `Centre ${fmt(h.z)} ${S.unit} from the floor`; $('#pill').classList.add('on'); };
  const move = (x: number, z: number, snap = true) => { const d = place(room()), sx = snap && Math.abs(x - d.x) < .035, sz = snap && Math.abs(z - d.z) < .03; S.x = sx ? d.x : x; S.z = sz ? d.z : z; keepOnWall(); guides(sx, sz); pill(); draw(); };
  pic.addEventListener('pointermove', e => { const p = at(e); if (grab) move(p.x - grab.x, p.z - grab.z); else pic.classList.toggle('grab', over(p)); });
  pic.addEventListener('pointerdown', e => { if ((e.target as HTMLElement).closest('.drop')) return; const p = at(e); if (e.button === 0 && over(p)) { const h = hang(); grab = { x: p.x - h.x, z: p.z - h.z }; pic.setPointerCapture(e.pointerId); pic.classList.add('grabbing'); pill(); } });
  const end = () => { grab = null; pic.classList.remove('grabbing'); guides(false, false); $('#pill').classList.remove('on'); }; pic.addEventListener('pointerup', end); pic.addEventListener('pointercancel', end);
  let kt = 0; pic.addEventListener('keydown', e => { const d = ({ ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] } as any)[e.key]; if (!d || !art) return; e.preventDefault(); const h = hang(), s = e.shiftKey ? .1 : .01; move(h.x + d[0] * s, h.z + d[1] * s, false); clearTimeout(kt); kt = window.setTimeout(end, 900); });
  new ResizeObserver(() => draw()).observe($('.stage'));
}

(async () => {
  try {
    engine = new Engine(); rooms = await (await fetch('rooms/index.json')).json(); if (!rooms.some(r => r.id === S.room)) S.room = rooms[0].id; if (!room().views.some(v => v.id === S.view)) S.view = room().views[0].id; S.view = 'front'; layout(); angles(); wire(); sync(); draw();
    window.vernissage = { S, sync, draw, loadData, engine, rooms, hang, scene, setKind, load, sample };
  } catch (e: any) { $('#app').innerHTML = `<div class="fatal"><h1>Vernissage</h1><p>${String(e?.message ?? e)}</p><p>Updating your graphics driver usually fixes this.</p></div>`; console.error(e); }
})();
