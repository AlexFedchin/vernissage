// Rapidly swap artworks, rooms and angles while everything is still loading.
export default async ({ page, settle, shot }) => {
  await page.waitForFunction(() => window.vernissage);
  await page.evaluate(async () => { const V = window.vernissage, w = ms => new Promise(r => setTimeout(r, ms)); for (let i = 0; i < 16; i++) { V.load('a' + i, async () => V.sample(i % 2 ? 'mosaic' : 'painting')); await w(40 + i * 25); document.querySelectorAll('.room input')[i % V.rooms.length].click(); await w(30); document.querySelectorAll('.angles input')[i % 4].click(); } });
  await page.waitForTimeout(3000); await settle(); await shot('swap');
};
