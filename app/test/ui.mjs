import path from 'node:path'; import { readdirSync, rmSync, mkdirSync } from 'node:fs';
const A = process.env.ART, E = process.env.EXP; const ok = (n, c, x = '') => console.log(c ? 'PASS' : 'FAIL', n, x);
export default async ({ app, page, settle, shot }) => {
  rmSync(E, { recursive: true, force: true }); mkdirSync(E, { recursive: true });
  const pick = f => app.evaluate(({ dialog }, f) => { dialog.showOpenDialog = async () => ({ canceled: !f, filePaths: f ? [f] : [] }); }, f);
  const S = () => page.evaluate(() => { const { S } = window.vernissage; return { ...S }; }); const val = id => page.inputValue(id);
  await page.evaluate(() => localStorage.clear()); await page.reload(); await page.waitForFunction(() => window.vernissage); await settle();
  ok('export disabled when empty', await page.isDisabled('#export'));
  await pick(path.resolve(A, 'portrait_exif.jpg')); await page.click('#choose'); await page.waitForTimeout(1500); await settle();
  let s = await S(); ok('EXIF rotation gives portrait', s.h > s.w, `${s.w.toFixed(2)}x${s.h.toFixed(2)}`); await shot('01-portrait');
  await page.fill('#w', '60'); await page.press('#w', 'Enter'); await settle(); ok('height follows', await val('#h') === '80', await val('#h'));
  await page.click('.units label:last-child'); ok('inches', await val('#w') === '23.62', await val('#w')); await page.click('.units label:first-child');
  await page.fill('#w', 'abc'); await page.press('#w', 'Enter'); ok('bad input reverts', await val('#w') === '60', await val('#w'));
  await page.fill('#w', '62,5'); await page.press('#w', 'Enter'); ok('comma decimal', await val('#w') === '62.5', await val('#w'));
  await page.click('#lock'); await page.fill('#h', '62.5'); await page.press('#h', 'Enter'); await settle(); ok('unlocked: only height changes', await val('#w') === '62.5' && await val('#h') === '62.5'); await shot('02-square-crop'); await page.click('#lock'); await settle(); ok('relock restores', await val('#h') === '83.3', await val('#h'));
  // drag
  const b = await page.locator('.picture').boundingBox(), cx = b.x + b.width / 2, cy = b.y + b.height * .45; await page.mouse.move(cx, cy); await page.mouse.down(); await page.mouse.move(cx - 120, cy - 20, { steps: 6 }); await page.waitForTimeout(100); await shot('03-dragging'); await page.mouse.up(); await settle(); s = await S(); ok('drag moved left', s.x !== null && s.x < -.3, String(s.x));
  await page.focus('.picture'); await page.keyboard.press('Shift+ArrowRight'); const s2 = await S(); ok('arrow nudges 10 cm', Math.abs(s2.x - s.x - .1) < .001); await page.click('#recenter'); ok('reset', (await S()).x === null);
  for (const f of ['black', 'oak', 'gold']) { await page.click(`.frames label:has([value=${f}])`); await settle(); } await page.evaluate(() => { const m = document.querySelector('#mat'); m.value = 6; m.dispatchEvent(new Event('input')); }); await settle(); await page.click('details summary'); await page.waitForTimeout(250); await shot('04-gold-mat');
  await page.fill('#w', '500'); await page.press('#w', 'Enter'); await settle(); ok('too-large note', (await page.textContent('#note')).includes('Larger'), await page.textContent('#note')); await shot('05-large'); await page.fill('#w', '70'); await page.press('#w', 'Enter');
  for (const f of ['portrait.tif', 'oval.png']) { await pick(path.resolve(A, f)); await page.click('#replace2'); await page.waitForTimeout(1200); await settle(); ok('opened ' + f, (await page.textContent('#title')) === f.split('.')[0]); await shot('06-' + f.split('.')[0]); }
  await pick(path.resolve(A, 'broken.jpg')); await page.click('#replace2'); await page.waitForTimeout(700); ok('broken file message', (await page.textContent('#toast')).includes('could not be opened')); ok('old art kept', (await page.textContent('#title')) === 'oval');
  await pick(path.resolve(A, 'photo_skewed.jpg')); await page.click('#replace2'); await page.waitForTimeout(1200); await settle(); await page.click('#crop'); await page.waitForTimeout(400);
  // corners of the rotated picture inside the photo
  const sh = await page.locator('.sheet').boundingBox(), rot = (px, py) => { const a = -8 * Math.PI / 180, W = Math.ceil(600 * Math.cos(-a) + 800 * Math.sin(-a)), H = Math.ceil(800 * Math.cos(-a) + 600 * Math.sin(-a)), x = px - 300, y = py - 400; return [(650 + W / 2 + x * Math.cos(a) - y * Math.sin(a)) / 2000, (300 + H / 2 + x * Math.sin(a) + y * Math.cos(a)) / 1500]; };
  const cs = [[0, 0], [600, 0], [600, 800], [0, 800]].map(p => rot(...p)); for (let i = 0; i < 4; i++) { const h = await page.locator(`.handle[data-i="${i}"]`).boundingBox(); await page.mouse.move(h.x + h.width / 2, h.y + h.height / 2); await page.mouse.down(); await page.mouse.move(sh.x + cs[i][0] * sh.width, sh.y + cs[i][1] * sh.height, { steps: 4 }); if (i === 2) await shot('07-crop'); await page.mouse.up(); }
  await page.click('dialog #ok'); await page.waitForTimeout(600); await settle(); s = await S(); ok('straightened ratio 3:4', Math.abs(s.w / s.h - .75) < .02, (s.w / s.h).toFixed(3)); await shot('08-straightened');
  await page.click('#export'); await page.waitForTimeout(900); await shot('09-export'); await pick(path.resolve(E));
  for (const [fmt, size, shape] of [['png', 'hd', 'wide'], ['jpeg', 'uhd', 'portrait'], ['webp', 'max', 'square']]) {
    if (!(await page.$('dialog[open]'))) { await page.click('#export'); await page.waitForTimeout(400); } for (const [k, v] of [['format', fmt], ['size', size], ['shape', shape]]) await page.click(`dialog label:has([name=x${k}][value=${v}])`);
    if (fmt === 'webp') for (const v of ['front', 'left', 'right']) await page.click(`.shots label:has([value=${v}])`); await page.waitForTimeout(300); const t = Date.now(); await page.click('#go'); await page.waitForTimeout(300); await page.waitForFunction(() => !document.querySelector('dialog[open]') || document.querySelector('#toast.on')?.textContent.includes('stopped'), null, { timeout: 240000 }); console.log(fmt, size, shape, Date.now() - t, 'ms', await page.textContent('#toast'));
  }
  await shot('10-toast'); console.log(readdirSync(E).join('\n')); await page.click('#credits'); await page.waitForTimeout(400); await shot('11-credits'); await page.keyboard.press('Escape');
  // every light switch must change the picture
  const bright = (time, o) => page.evaluate(async ([time, o]) => { const V = window.vernissage; Object.assign(V.S, { time, weather: 'clear', lamps: null, spot: null, ...o }); const c = await V.engine.exportImage(V.rooms[0], 'front', V.hang(), V.scene(), [.35, .1, .3, .5], 320, 300); const x = new OffscreenCanvas(320, 300).getContext('2d'); x.drawImage(c, 0, 0); return [...x.getImageData(0, 0, 320, 300).data].reduce((a, v) => a + v, 0) / 384000; }, [time, o]);
  for (const k of ['lamps', 'spot']) { const a = await bright('night', { [k]: 0 }), b = await bright('night', { [k]: 1 }); ok(k + ' switch changes the picture', Math.abs(a - b) > 2, `${a.toFixed(1)} ${b.toFixed(1)}`); }
  await app.evaluate(({ BrowserWindow }) => BrowserWindow.getAllWindows()[0].setSize(1080, 680)); await page.waitForTimeout(600); await settle(); await shot('12-small');
};
