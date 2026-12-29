import { writeFileSync } from 'node:fs';
// Renders a list of states straight through the engine at a chosen size. JOBS env: JSON [{n, view, S:{…}, crop, w, sample}]
export default async ({ page, out }) => {
  await page.waitForFunction(() => window.vernissage); await page.waitForTimeout(800);
  for (const j of JSON.parse(process.env.JOBS)) {
    const b64 = await page.evaluate(async j => {
      const V = window.vernissage; if (j.dark) { await V.load('dark', async () => { const c = new OffscreenCanvas(1200, 900), x = c.getContext('2d'); x.fillStyle = '#0c0c10'; x.fillRect(0, 0, 1200, 900); return c; }); }
      if (j.sample) { await V.load(j.sample, async () => V.sample(j.sample)); }
      if (j.kind) V.setKind(j.kind); Object.assign(V.S, j.S ?? {}); const room = V.rooms.find(r => r.id === (j.room ?? V.S.room)); const c = document.createElement('canvas'), k = j.crop ?? [0, 0, 1, 1]; c.width = j.w ?? 1280; c.height = Math.round(c.width * k[3] / k[2] * 9 / 16);
      const t0 = performance.now(); let src = c; if (j.full) src = await V.engine.exportImage(room, j.view, V.hang(room), V.scene(), k, c.width, c.height); else await V.engine.preview(room, j.view, 'hd', () => V.hang(room), V.scene(), c, k); console.log(j.n, Math.round(performance.now() - t0) + 'ms');
      const b = src.convertToBlob ? await src.convertToBlob({ type: 'image/' + (j.fmt ?? 'jpeg'), quality: .93 }) : await new Promise(r => src.toBlob(r, 'image/' + (j.fmt ?? 'jpeg'), .93)); const u = new Uint8Array(await b.arrayBuffer()); let s = ''; for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode(...u.subarray(i, i + 32768)); return btoa(s);
    }, j); writeFileSync(`${out}/${j.n}.jpg`, Buffer.from(b64, 'base64'));
  }
};
