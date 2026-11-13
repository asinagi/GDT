import { expect, type Page } from '@playwright/test';

/** 지도 공급자 요청을 막는다(지도와 무관한 시험에서 외부 요청을 줄인다). 지도는 실패 상태가 되고 목록은 그대로다. */
export async function blockMap(page: Page) {
  await page.route(/tiles\.openfreemap\.org/, (r) => r.abort());
}

export async function count(page: Page): Promise<number> {
  const t = await page.locator('.resultbar__count').first().innerText();
  return Number(t.replace(/[^0-9]/g, ''));
}

export async function expectCount(page: Page, n: number) {
  await expect(page.locator('.resultbar__count').first()).toHaveText(`장소 ${n.toLocaleString('ko-KR')}곳`);
}

export async function noHorizontalScroll(page: Page) {
  const [sw, iw] = await page.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth]);
  expect(sw, `가로 스크롤 없음(scrollWidth ${sw} ≤ innerWidth ${iw})`).toBeLessThanOrEqual(iw);
}

/** 지도에 그려진 장소 수 = 묶음 숫자 합 + 낱개 마커(고른 장소 포함). */
export async function markerTotal(page: Page): Promise<number> {
  await expect(page.locator('[data-map-status="ready"]')).toBeVisible({ timeout: 30_000 });
  await page.waitForTimeout(800);
  return page.evaluate(() => {
    const clusters = [...document.querySelectorAll('.pcl')].reduce((s, el) => s + Number((el.getAttribute('aria-label') ?? '').replace(/[^0-9]/g, '').slice(0, 6) || 0), 0);
    const points = document.querySelectorAll('.pmk').length;
    return clusters + points;
  });
}
