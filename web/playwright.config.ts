import { defineConfig } from '@playwright/test';

// 실제 브라우저 시험. 시스템 Edge(channel msedge)를 쓰므로 브라우저를 따로 내려받지 않는다.
// 먼저 `npm run build`를 해 둔다(화면 데이터는 prebuild가 준비한다). 서버는 빌드 결과(vite preview)를 쓴다.
export default defineConfig({
  testDir: 'tests/e2e',
  timeout: 90_000,
  expect: { timeout: 20_000 },
  fullyParallel: false,
  workers: 2,
  reporter: [['list'], ['json', { outputFile: 'test-results/e2e.json' }]],
  use: {
    baseURL: 'http://localhost:4173',
    channel: process.env.JDT_E2E_CHANNEL ?? 'msedge',
    locale: 'ko-KR',
    timezoneId: 'Asia/Seoul',
    trace: 'off',
  },
  webServer: {
    command: 'npx vite preview --port 4173 --strictPort',
    url: 'http://localhost:4173',
    reuseExistingServer: false,
    timeout: 60_000,
  },
});
