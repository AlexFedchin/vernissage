import type { Engine, Hang, Room } from './engine'; import { toPicture } from './engine';
import type { Scene } from './look'; import { rotate90, type Pt } from './artwork'; import { I } from './icons'; import { $, toast, viewName } from './main';

function open(html: string, cls: string) { const d = document.createElement('dialog'); d.className = cls; d.innerHTML = html; document.body.append(d); d.addEventListener('close', () => d.remove()); d.showModal(); return d; }

export function cropDialog(src0: OffscreenCanvas, start: Pt[]): Promise<{ corners: Pt[]; turns: number } | null> {
  return new Promise(done => {
    let src = src0, turns = 0, c = start.map(p => [...p] as Pt);
    const d = open(`<form method="dialog"><header><h2>Crop and straighten</h2><p>Drag each corner onto a corner of your artwork.</p></header><div class="cropper"><div class="sheet"><canvas></canvas><svg><path class="shade" fill-rule="evenodd"/><polygon/></svg>${[0, 1, 2, 3].map(i => `<button type="button" class="handle" data-i="${i}" aria-label="${['Top left', 'Top right', 'Bottom right', 'Bottom left'][i]} corner"></button>`).join('')}<canvas class="loupe" width="120" height="120"></canvas></div></div><footer><button type="button" class="quiet" id="turn">${I.rotate}Rotate</button><button type="button" class="quiet" id="reset">Reset</button><span></span><button type="button" class="quiet" id="cancel">Cancel</button><button type="button" class="primary" id="ok">Apply</button></footer></form>`, 'crop');
    const cv = $<HTMLCanvasElement>('.sheet canvas', d), sheet = $('.sheet', d), svg = $('svg', d) as unknown as SVGElement, lp = $<HTMLCanvasElement>('.loupe', d);
    const paint = () => { const box = $('.cropper', d).getBoundingClientRect(), k = Math.min((box.width - 48) / src.width, (box.height - 48) / src.height), w = src.width * k, h = src.height * k, r = devicePixelRatio; sheet.style.width = w + 'px'; sheet.style.height = h + 'px'; cv.width = w * r; cv.height = h * r; const x = cv.getContext('2d')!; x.imageSmoothingQuality = 'high'; x.drawImage(src, 0, 0, cv.width, cv.height); lines(); };
    const lines = () => { const w = sheet.clientWidth, h = sheet.clientHeight, p = c.map(q => [q[0] * w, q[1] * h]); svg.setAttribute('viewBox', `0 0 ${w} ${h}`); $('polygon', svg as any).setAttribute('points', p.map(q => q.join()).join(' ')); $('.shade', svg as any).setAttribute('d', `M0 0H${w}V${h}H0Z M${p.map(q => q.join(' ')).join('L')}Z`); d.querySelectorAll<HTMLElement>('.handle').forEach((b, i) => { b.style.left = p[i][0] + 'px'; b.style.top = p[i][1] + 'px'; }); };
    const zoom = (i: number, on: boolean) => { lp.classList.toggle('on', on); if (!on) return; const x = lp.getContext('2d')!, s = Math.max(src.width, src.height) / 14; x.fillStyle = '#222'; x.fillRect(0, 0, 120, 120); x.drawImage(src, c[i][0] * src.width - s / 2, c[i][1] * src.height - s / 2, s, s, 0, 0, 120, 120); x.strokeStyle = '#fff'; x.beginPath(); x.moveTo(60, 48); x.lineTo(60, 72); x.moveTo(48, 60); x.lineTo(72, 60); x.stroke(); lp.style.left = (c[i][0] < .5 ? c[i][0] * sheet.clientWidth + 30 : c[i][0] * sheet.clientWidth - 150) + 'px'; lp.style.top = (c[i][1] < .5 ? c[i][1] * sheet.clientHeight + 30 : c[i][1] * sheet.clientHeight - 150) + 'px'; };
    const set = (i: number, x: number, y: number) => { c[i] = [Math.min(1, Math.max(0, x)), Math.min(1, Math.max(0, y))]; const cr = (a: Pt, b: Pt, e: Pt) => (b[0] - a[0]) * (e[1] - b[1]) - (b[1] - a[1]) * (e[0] - b[0]); return c.every((_, k) => cr(c[k], c[(k + 1) % 4], c[(k + 2) % 4]) > 1e-4); };
    d.querySelectorAll<HTMLElement>('.handle').forEach((b, i) => {
      b.onpointerdown = e => { b.setPointerCapture(e.pointerId); zoom(i, true); }; b.onpointermove = e => { if (!b.hasPointerCapture(e.pointerId)) return; const r = sheet.getBoundingClientRect(), old = c[i]; if (!set(i, (e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height)) c[i] = old; lines(); zoom(i, true); }; b.onpointerup = b.onpointercancel = () => zoom(i, false);
      b.onkeydown = e => { const m = ({ ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] } as any)[e.key]; if (!m) return; e.preventDefault(); const old = c[i], s = (e.shiftKey ? .02 : .002); if (!set(i, old[0] + m[0] * s, old[1] + m[1] * s)) c[i] = old; lines(); };
    });
    $('#turn', d).onclick = () => { src = rotate90(src); turns = (turns + 1) % 4; const r = c.map(([x, y]) => [1 - y, x] as Pt); c = [r[3], r[0], r[1], r[2]]; paint(); }; $('#reset', d).onclick = () => { c = [[0, 0], [1, 0], [1, 1], [0, 1]]; lines(); };
    let result: { corners: Pt[]; turns: number } | null = null; $('#cancel', d).onclick = () => d.close(); $('#ok', d).onclick = () => { result = { corners: c, turns }; d.close(); }; d.addEventListener('close', () => done(result)); const ro = new ResizeObserver(paint); ro.observe($('.cropper', d)); d.addEventListener('close', () => ro.disconnect()); paint();
  });
}

const SHAPES: Record<string, [string, number]> = { wide: ['16:9', 16 / 9], photo: ['3:2', 3 / 2], square: ['1:1', 1], portrait: ['4:5', 4 / 5] };
const SIZES: Record<string, [string, number]> = { hd: ['Full HD', 1920], uhd: ['4K', 3840], max: ['8K', 7680] };
const FORMATS: Record<string, [string, string, string]> = { png: ['PNG', 'image/png', 'png'], jpeg: ['JPEG', 'image/jpeg', 'jpg'], webp: ['WebP', 'image/webp', 'webp'] };
/** Crop of the full picture for a shape, following the artwork and keeping it inside. */
export function cropFor(room: Room, view: string, h: Hang, ratio: number) {
  const full = room.views.find(v => v.id === view).aspect; if (ratio >= full - .01) { const ch = full / ratio; return [0, (1 - ch) / 2, 1, ch]; }
  const w = ratio / full, c = toPicture(room, view, h.x, h.z).u; return [Math.min(1 - w, Math.max(0, c - w / 2)), 0, w, 1];
}
export function exportDialog(o: { engine: Engine; room: Room; views: string[]; title: string; hang: () => Hang; scene: () => Scene; timeLabel: string; view: string }) {
  const P = { shape: 'wide', size: 'uhd', format: 'jpeg', quality: 92, ...JSON.parse(localStorage.getItem('export') ?? '{}') }; const picked = new Set(o.views);
  const seg = (n: string, m: Record<string, any[]>) => `<div class="seg text" role="radiogroup" aria-label="${n}">${Object.entries(m).map(([k, v]) => `<label><input type="radio" name="x${n}" value="${k}" ${(P as any)[n] === k ? 'checked' : ''}><span><b>${v[0]}</b></span></label>`).join('')}</div>`;
  const d = open(`<form method="dialog"><header><h2>Export images</h2><p>${o.room.name}, ${o.timeLabel.toLowerCase()}</p></header><div class="shots">${o.views.map(v => `<label><input type="checkbox" value="${v}" checked><span><canvas></canvas><b>${viewName(v)}</b><i>${I.check}</i></span></label>`).join('')}</div>
   <div class="opts"><div><h3>Shape</h3>${seg('shape', SHAPES)}</div><div><h3>Format</h3>${seg('format', FORMATS)}</div><div><h3>Resolution</h3>${seg('size', SIZES)}</div><label class="slide" id="q">Quality<input type="range" min="60" max="100" step="1" value="${P.quality}"><output></output></label></div>
   <footer><p id="dim"></p><span></span><button type="button" class="quiet" id="cancel">Cancel</button><button type="button" class="primary" id="go"></button></footer><div class="bar"><i></i></div></form>`, 'export');
  let busy = false, stop = false; const dims = () => { const r = SHAPES[P.shape][1], long = SIZES[P.size][1], full = o.room.views[0].aspect, w = r >= full - .01 ? long : Math.round(long / full * r / 2) * 2; return [w, Math.round(w / r / 2) * 2]; };
  const sync = async () => {
    const [w, h] = dims(); $('#dim', d).textContent = `${w} × ${h} px each${P.size === 'max' ? '. The artwork is rendered at 8K, the room is enlarged from 4K.' : ''}`; $('#q', d).style.visibility = P.format === 'png' ? 'hidden' : ''; $('#q output', d).textContent = P.quality + '%'; $('#q input', d).style.setProperty('--p', `${(P.quality - 60) / 40 * 100}%`);
    const go = $<HTMLButtonElement>('#go', d); go.disabled = !picked.size; go.textContent = picked.size === 1 ? 'Export 1 image' : `Export ${picked.size} images`; localStorage.setItem('export', JSON.stringify(P));
    for (const v of o.views) { const c = $<HTMLCanvasElement>(`.shots input[value="${v}"] + span canvas`, d); if (!c) return; const s = 340 / Math.max(w, h); c.width = Math.round(w * s); c.height = Math.round(h * s); await o.engine.preview(o.room, v, 'sm', o.hang, o.scene(), c, cropFor(o.room, v, o.hang(), SHAPES[P.shape][1])); }
  };
  d.addEventListener('change', e => { const i = e.target as HTMLInputElement; if (i.type === 'checkbox') i.checked ? picked.add(i.value) : picked.delete(i.value); else if (i.name) (P as any)[i.name.slice(1)] = i.value; sync(); });
  $('#q input', d).addEventListener('input', e => { P.quality = +(e.target as HTMLInputElement).value; $('#q output', d).textContent = P.quality + '%'; (e.target as HTMLElement).style.setProperty('--p', `${(P.quality - 60) / 40 * 100}%`); });
  $('#cancel', d).onclick = () => { if (busy) stop = true; else d.close(); }; d.addEventListener('cancel', e => { if (busy) { e.preventDefault(); stop = true; } });
  $('#go', d).onclick = async () => {
    const folder = await window.host.chooseFolder(localStorage.getItem('folder') ?? undefined); if (!folder) return; localStorage.setItem('folder', folder);
    busy = true; d.classList.add('busy'); const go = $<HTMLButtonElement>('#go', d), list = o.views.filter(v => picked.has(v)), [w, h] = dims(), f = FORMATS[P.format], bar = $('.bar i', d); go.disabled = true; let last = '', n = 0;
    try {
      for (const v of list) {
        if (stop) break; go.textContent = `Rendering ${n + 1} of ${list.length}`; const c = await o.engine.exportImage(o.room, v, o.hang(), o.scene(), cropFor(o.room, v, o.hang(), w / h), w, h, p => bar.style.transform = `scaleX(${(n + p * .85) / list.length})`);
        const b = await c.convertToBlob({ type: f[1], quality: P.quality / 100 }); last = await window.host.save(folder, `${o.title} - ${o.room.name} - ${viewName(v)} - ${o.timeLabel}.${f[2]}`, await b.arrayBuffer()); n++; bar.style.transform = `scaleX(${n / list.length})`;
      }
      busy = false; d.close(); if (n) toast(n === 1 ? 'Saved 1 image' : `Saved ${n} images`, { label: 'Show in folder', run: () => window.host.reveal(last) }); else toast('Export cancelled');
    } catch (e) { console.error(e); busy = false; stop = false; d.classList.remove('busy'); sync(); toast(`Export stopped: the image could not be saved.${n ? ` ${n} already saved.` : ''} Check that the folder is writable, or choose a smaller resolution.`); }
  };
  sync();
}
export async function creditsDialog() {
  const c = await (await fetch('rooms/credits.json')).json(); const d = open(`<form method="dialog"><header><h2>Credits</h2><p>The interiors were built for Vernissage and path-traced in Blender.</p></header><div class="credits"><p>Furniture, textures and skies from <a href="https://polyhaven.com" target="_blank">Poly Haven</a>, released under CC0.</p><p>These models are used under <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank">CC BY 4.0</a>, with materials and scale adjusted:</p><ul>${c.map((x: any) => `<li></li>`).join('')}</ul><p>Typeset in Instrument Sans and Instrument Serif (SIL Open Font License).</p></div><footer><span></span><button class="primary">Close</button></footer></form>`, 'about');
  d.querySelectorAll('li').forEach((l, i) => { const a = document.createElement('a'); a.href = c[i].url; a.target = '_blank'; a.textContent = c[i].title; l.append(a, ` by ${c[i].author}`); });
}
