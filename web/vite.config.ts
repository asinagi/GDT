import { fileURLToPath } from 'node:url';
import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

// 화면 데이터는 저장소의 data/export/에서 바로 쓴다(scripts/ui/build_ui_data.py가 만든다).
// 개발 서버와 빌드 모두 /ui/v0/{full,sample}/… 경로로 제공된다. 빌드하면 dist/ui/v0/로 복사된다.
export default defineConfig({
  plugins: [react()],
  publicDir: fileURLToPath(new URL('../data/export', import.meta.url)),
  // /api 는 코스 추천 Python 서버(scripts/course/api_server.py, 8765)로 넘긴다.
  server: { port: 5173, strictPort: true, proxy: { '/api': 'http://127.0.0.1:8765' } },
  preview: { port: 4173, strictPort: true },
  build: { outDir: 'dist', emptyOutDir: true, chunkSizeWarningLimit: 1200 },
});
