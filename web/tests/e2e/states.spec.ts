// 오류·빈 상태(블루프린트 8.6)와 전체 데이터(6,481곳) 확인.
import { expect, test } from '@playwright/test';
import { blockMap, expectCount } from './helpers';

test.use({ viewport: { width: 1440, height: 900 } });

test('지도 실패: 지도 자리에 안내, 목록·필터는 그대로', async ({ page }) => {
  await blockMap(page);
  await page.goto('/places?dataset=sample');
  await expect(page.getByText('지도를 불러오지 못했습니다. 목록은 그대로 쓸 수 있습니다.')).toBeVisible({ timeout: 30_000 });
  await expectCount(page, 16);
  await page.goto('/places?type=parking');
  await expectCount(page, 3);
});

test('없는 place_id: 찾을 수 없음 + 장소 찾기 링크', async ({ page }) => {
  await blockMap(page);
  await page.goto('/places/P-tourapi-0000000?dataset=sample');
  await expect(page.getByText('이 장소를 찾을 수 없습니다')).toBeVisible();
  await expect(page.getByRole('link', { name: '장소 찾기로 가기' })).toBeVisible();
});

test('데이터 버전 불일치: 장소를 그리지 않고 버전을 밝힌다', async ({ page }) => {
  await blockMap(page);
  await page.route('**/ui/v0/sample/meta.json', async (route) => {
    const res = await route.fetch();
    const body = await res.json();
    await route.fulfill({ response: res, json: { ...body, contract_version: '9.9.9' } });
  });
  await page.goto('/places?dataset=sample');
  await expect(page.getByText('데이터 버전이 맞지 않아 표시하지 않습니다(계약 v9.9.9, 화면 v1.0.1).')).toBeVisible();
  await expect(page.locator('.pcard')).toHaveCount(0);
  // 버전 오류 뒤 목록 읽기가 meta.json을 한 번 더 요청한다. 그 처리가 끝나기 전에 시험이 닫히면
  // route.fetch() 응답이 버려져 "Response has been disposed"로 실패하므로 끝까지 기다린다.
  await page.unrouteAll({ behavior: 'wait' });
});

test('장소 자료 실패: 다시 시도', async ({ page }) => {
  await blockMap(page);
  let fail = true;
  await page.route('**/ui/v0/sample/places-index.json', (route) => (fail ? route.abort() : route.continue()));
  await page.goto('/places?dataset=sample');
  await expect(page.getByText('장소 자료를 불러오지 못했습니다.')).toBeVisible();
  fail = false;
  await page.getByRole('button', { name: '다시 시도' }).click();
  await expectCount(page, 16);
});

test.describe('전체 데이터(6,481곳)', () => {
  test('범위·유형 건수, 식품접객업 상세, 표본 밖 XML 탭 안내', async ({ page }) => {
    await blockMap(page);
    const t0 = Date.now();
    await page.goto('/places?dataset=full');
    await expectCount(page, 6481);
    const firstListMs = Date.now() - t0;
    test.info().annotations.push({ type: 'perf', description: `목록 첫 표시까지 ${firstListMs}ms(지도 차단, 로컬 미리보기 서버)` });
    await expect(page.locator('.scope')).toContainText('관광정보 330곳 · 식품접객업 5,975곳 · 공영주차장 176곳 기준 · 계약 v1.0.1');
    await expect(page.getByRole('radio', { name: /관광지 205/ })).toBeVisible();
    await expect(page.getByRole('radio', { name: /음식점 6,100/ })).toBeVisible();
    await expect(page.getByRole('radio', { name: /주차장 176/ })).toBeVisible();
    await page.goto('/places?pet=only');
    await expectCount(page, 4);
    await expect(page.getByText('주차장 176곳은 이 조건의 적용 대상이 아니라 빠졌습니다.')).toBeVisible();
    await page.goto('/places?acc=only');
    await expectCount(page, 27);
    await page.goto('/places/P-foodservice-1965001002173362');
    await expect(page.locator('.phead__meta')).toContainText('군산시(동 미확인)');
    await expect(page.getByText('업소 정보')).toBeVisible();
    await page.goto('/places/P-foodservice-1965001002173362/data?tab=xml');
    await expect(page.getByText(/조각은 화면 데이터에 넣지 않았습니다/)).toBeVisible();
  });
});
