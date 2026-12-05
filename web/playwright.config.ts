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
    // 장소 찾기 화면은 들어갈 때 축제 팝업을 띄운다(코스 기능과 함께 추가됨). 팝업이 화면을 덮어 다른 조작을 가로채므로,
    // 팝업과 무관한 이 시험들은 사용자가 '오늘 하루 보지 않기'를 고른 상태에서 시작한다(src/course/popupPref.ts와 같은 키).
    storageState: {
      cookies: [],
      origins: [{ origin: 'http://localhost:4173', localStorage: [{ name: 'hideGunsanMultiPopup', value: new Date().toDateString() }] }],
    },
  },
  webServer: {
    command: 'npx vite preview --port 4173 --strictPort',
    url: 'http://localhost:4173',
    reuseExistingServer: false,
    timeout: 60_000,
  },
});
