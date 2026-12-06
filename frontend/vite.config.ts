import { defineConfig } from 'vite';
const proxy = { '/api': { target: process.env.VOICESENTINEL_API_TARGET || 'http://127.0.0.1:8001', ws: true } };
export default defineConfig({ server: { port: 5173, proxy }, preview: { port: 4173, proxy } });
