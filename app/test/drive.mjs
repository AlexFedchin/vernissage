// Launches the real app and runs a scenario: node test/drive.mjs scenario.mjs outDir
import { _electron } from 'playwright-core'; import path from 'node:path'; import { pathToFileURL } from 'node:url'; import { mkdirSync } from 'node:fs'; import electron from 'electron';
const out = path.resolve(process.argv[3] ?? 'test/out'); mkdirSync(out, { recursive: true });
const app = await _electron.launch({ executablePath: process.env.APP ?? electron, args: process.env.APP ? [`--user-data-dir=${out}/profile`] : ['.', `--user-data-dir=${out}/profile`] });
const page = await app.firstWindow(); const errors = [];
page.on('console', m => { if (['error', 'warning'].includes(m.type())) { errors.push(m.text()); console.log('[page]', m.text().slice(0, 1500)); } }); page.on('pageerror', e => { errors.push(String(e)); console.log('[pageerror]', e.message); });
const settle = async () => { await page.waitForTimeout(120); await page.waitForFunction(() => new Promise(r => { const a = document.body.dataset.idle; setTimeout(() => r(a !== undefined && a === document.body.dataset.idle && !document.querySelector('.busy.on')), 350); }), null, { timeout: 60000 }); };
const shot = async (n) => { await page.screenshot({ path: path.join(out, n + '.png') }); };
try { await (await import(pathToFileURL(path.resolve(process.argv[2])))).default({ app, page, settle, shot, out }); } catch (e) { console.log('SCENARIO FAILED', e.message); await shot('failed').catch(() => { }); process.exitCode = 1; }
console.log('page errors:', errors.length); await app.close();
