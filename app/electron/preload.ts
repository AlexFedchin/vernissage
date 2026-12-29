import { contextBridge, ipcRenderer } from 'electron';
contextBridge.exposeInMainWorld('host', {
  openImage: () => ipcRenderer.invoke('open-image'),
  chooseFolder: (last?: string) => ipcRenderer.invoke('choose-folder', last),
  save: (folder: string, name: string, data: ArrayBuffer) => ipcRenderer.invoke('save', folder, name, data),
  reveal: (file: string) => ipcRenderer.invoke('reveal', file),
});
