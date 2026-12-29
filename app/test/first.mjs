export default async ({ page, settle, shot }) => {
  await page.reload(); await page.waitForTimeout(2500); await shot('1-empty'); const t = await page.textContent('body'); console.log(t.slice(0, 200));
  await page.click('[data-sample=painting]'); await page.waitForTimeout(3000); await settle(); await page.waitForTimeout(1500); await shot('2-painting');
};
