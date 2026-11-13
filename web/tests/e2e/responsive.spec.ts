// 반응형: 1440·1024·820·768·390에서 가로 스크롤 없음과 배치 확인. 화면 캡처를 검수 자료로 남긴다(JPEG).
// 지도는 실제 공급자 타일로 그린다(보이는 범위만, 미리 받지 않음).
import { mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { expect, test, type Page } from '@playwright/test';
import { noHorizontalScroll } from './helpers';

const OUT = fileURLToPath(new URL('../../../docs/ui_design/review/ui_v0/', import.meta.url));
mkdirSync(OUT, { recursive: true });

const SIZES = [
  { w: 1440, h: 900, kind: 'desktop' },
  { w: 1024, h: 768, kind: 'desktop' },
  { w: 820, h: 1180, kind: 'tablet' },
  { w: 768, h: 1024, kind: 'tablet' },
  { w: 390, h: 844, kind: 'phone' },
] as const;

async function shot(page: Page, w: number, name: string) {
  await page.screenshot({ path: `${OUT}${w}-${name}.jpg`, type: 'jpeg', quality: 72 });
}

async function mapReady(page: Page) {
  await expect(page.locator('[data-map-status="ready"]')).toBeVisible({ timeout: 40_000 });
  await page.waitForLoadState('networkidle').catch(() => undefined);
  await page.waitForTimeout(1200);
}

for (const s of SIZES) {
  test.describe(`${s.w}×${s.h}`, () => {
    test.use({ viewport: { width: s.w, height: s.h }, isMobile: s.kind === 'phone', hasTouch: s.kind !== 'desktop' });

    test('홈', async ({ page }) => {
      await page.goto('/');
      await expect(page.getByRole('heading', { level: 1, name: '군산 관광지·음식점·공영주차장 지도' })).toBeVisible();
      await expect(page.getByText('관광정보 330곳 · 식품접객업 5,975곳 · 공영주차장 176곳')).toBeVisible();
      await noHorizontalScroll(page);
      await shot(page, s.w, 'home');
      await page.locator('#status').scrollIntoViewIfNeeded();
      await noHorizontalScroll(page);
      await shot(page, s.w, 'home-status');
    });

    test('장소 찾기', async ({ page }) => {
      await page.goto('/places');
      await expect(page.locator('.resultbar__count').first()).toHaveText('장소 6,481곳', { timeout: 30_000 }).catch(async () => {
        // 휴대폰 기본 보기는 지도라 결과 줄 대신 지도 위 건수를 본다.
        await expect(page.locator('.mapcount')).toHaveText('장소 6,481곳');
      });
      await mapReady(page);
      await noHorizontalScroll(page);
      if (s.kind === 'desktop') await expect(page.locator('.explore__panel')).toBeVisible();
      if (s.kind === 'tablet') await expect(page.locator('.explore__tabletlist')).toBeVisible();
      await shot(page, s.w, 'places');
      if (s.kind === 'phone') {
        await page.getByRole('radio', { name: /목록/ }).click();
        await expect(page.locator('.resultbar__count')).toHaveText('장소 6,481곳');
        await noHorizontalScroll(page);
        await shot(page, s.w, 'places-list');
        await page.getByRole('button', { name: /필터/ }).click();
        await expect(page.getByRole('dialog', { name: '필터' })).toBeVisible();
        await noHorizontalScroll(page);
        await shot(page, s.w, 'filter-sheet');
      }
    });

    test('장소 상세(동국사)', async ({ page }) => {
      await page.goto('/places/P-tourapi-129509');
      await expect(page.getByRole('heading', { level: 1, name: '동국사(군산)' })).toBeVisible();
      if (s.kind === 'desktop') {
        await mapReady(page);
        await expect(page.locator('.pmk-cand')).toHaveCount(3);
      } else {
        await expect(page.locator('.dpage')).toBeVisible();
      }
      await noHorizontalScroll(page);
      await shot(page, s.w, 'detail');
      if (s.kind === 'phone') {
        await expect(page.getByRole('button', { name: '지도에서 보기' })).toBeVisible();
        await page.getByRole('button', { name: '지도에서 보기' }).click();
        await expect(page).toHaveURL(/\/places\?focus=P-tourapi-129509$/); // view=map은 기본값이라 생략
        await mapReady(page);
        await expect(page.getByText('동국사(군산) 주변')).toBeVisible();
        await expect(page.locator('.pmk-cand')).toHaveCount(3);
        await shot(page, s.w, 'detail-map');
      }
    });

    test('표현 비교·데이터 홈·표시 기준', async ({ page }) => {
      await page.route(/tiles\.openfreemap\.org/, (r) => r.abort());
      await page.goto('/data/formats?place=P-tourapi-2605528');
      await expect(page.getByRole('heading', { level: 1, name: '표현 비교' })).toBeVisible();
      await noHorizontalScroll(page);
      await shot(page, s.w, 'formats');
      await page.goto('/data');
      await expect(page.getByRole('heading', { level: 1, name: '데이터' })).toBeVisible();
      await noHorizontalScroll(page);
      await shot(page, s.w, 'data');
      for (const p of ['/data/datasets', '/data/links', '/data/coverage', '/data/columns', '/data/quality', '/data/graph', '/guide']) {
        await page.goto(p);
        await expect(page.locator('h1').first()).toBeVisible();
        await noHorizontalScroll(page);
      }
      await shot(page, s.w, 'guide');
    });
  });
}
