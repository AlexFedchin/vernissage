import { defineConfig } from 'vite';
export default defineConfig({ base: './', publicDir: 'public', build: { outDir: 'dist', target: 'chrome140', assetsInlineLimit: 0 } });
