import { app, BrowserWindow, dialog, ipcMain, net, protocol, shell, Menu } from 'electron';
import { promises as fs, existsSync } from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

protocol.registerSchemesAsPrivileged([{ scheme: 'app', privileges: { standard: true, secure: true, supportFetchAPI: true, stream: true } }]);
const root = app.getAppPath(), dist = path.join(root, 'dist'), rooms = app.isPackaged ? path.join(process.resourcesPath, 'rooms') : path.join(root, 'rooms');
let win: BrowserWindow | null = null;
const TYPES = ['png', 'jpg', 'jpeg', 'webp', 'tif', 'tiff', 'avif', 'bmp', 'gif'];
const allowed = new Set<string>();   // folders the user picked in this session

if (!app.requestSingleInstanceLock()) app.quit();
app.on('second-instance', () => { if (win) { if (win.isMinimized()) win.restore(); win.focus(); } });

function create() {
  win = new BrowserWindow({
    width: 1480, height: 900, minWidth: 1080, minHeight: 680, show: false, backgroundColor: '#efede8', title: 'Vernissage', icon: path.join(root, 'build', 'icon.png'),
    titleBarStyle: 'hidden', titleBarOverlay: { color: '#efede8', symbolColor: '#1d1c1a', height: 51 },
    webPreferences: { preload: path.join(root, 'dist-electron', 'preload.js'), contextIsolation: true, sandbox: true, nodeIntegration: false },
  });
  win.once('ready-to-show', () => win?.show());
  win.webContents.setWindowOpenHandler(({ url }) => { if (/^https:\/\//.test(url)) shell.openExternal(url); return { action: 'deny' }; });
  win.webContents.on('will-navigate', e => e.preventDefault());
  win.loadURL('app://vernissage/index.html');
}

app.whenReady().then(() => {
  Menu.setApplicationMenu(null);
  protocol.handle('app', req => {
    const p = decodeURIComponent(new URL(req.url).pathname).replace(/^\/+/, ''), base = p.startsWith('rooms/') ? rooms : dist, f = path.normalize(path.join(base, p.startsWith('rooms/') ? p.slice(6) : p));
    if (!f.startsWith(base + path.sep)) return new Response('', { status: 403 });
    return net.fetch(pathToFileURL(f).toString()).catch(() => new Response('', { status: 404 }));
  });
  ipcMain.handle('open-image', async () => {
    const r = await dialog.showOpenDialog(win!, { title: 'Choose your artwork', properties: ['openFile'], filters: [{ name: 'Images', extensions: TYPES }] });
    if (r.canceled || !r.filePaths[0]) return null; const b = await fs.readFile(r.filePaths[0]);
    return { name: path.basename(r.filePaths[0]), data: b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) };
  });
  ipcMain.handle('choose-folder', async (_e, last?: string) => {
    const r = await dialog.showOpenDialog(win!, { title: 'Save images to', buttonLabel: 'Save here', defaultPath: last && existsSync(last) ? last : app.getPath('pictures'), properties: ['openDirectory', 'createDirectory'] });
    if (r.canceled || !r.filePaths[0]) return null; allowed.add(r.filePaths[0]); return r.filePaths[0];
  });
  ipcMain.handle('save', async (_e, folder: string, name: string, data: ArrayBuffer) => {
    if (!allowed.has(folder)) throw new Error('Folder was not chosen by the user');
    const clean = name.replace(/[<>:"/\\|?*\u0000-\u001f]/g, ' ').replace(/\s+/g, ' ').trim(), ext = path.extname(clean), stem = clean.slice(0, -ext.length || undefined);
    let f = path.join(folder, clean); for (let i = 2; existsSync(f); i++) f = path.join(folder, `${stem} (${i})${ext}`);
    await fs.writeFile(f, Buffer.from(data)); return f;
  });
  ipcMain.handle('reveal', (_e, f: string) => { if (allowed.has(path.dirname(f))) shell.showItemInFolder(f); });
  create();
  app.on('activate', () => { if (!BrowserWindow.getAllWindows().length) create(); });
});
app.on('window-all-closed', () => { if (process.platform !== 'darwin') app.quit(); });
