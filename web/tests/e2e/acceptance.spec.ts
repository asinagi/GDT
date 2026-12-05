// 인수 시험: 핸드오프 7장 표본 16곳(?dataset=sample)에 실제 화면을 적용한 기대값. 데스크톱 1440×900.
import { expect, test } from '@playwright/test';
import { blockMap, count, expectCount, markerTotal } from './helpers';

test.use({ viewport: { width: 1440, height: 900 } });

test.describe('표본 필터 결과(핸드오프 7.2)', () => {
  test.beforeEach(async ({ page }) => blockMap(page));

  const cases: [string, string, number][] = [
    ['없음', '', 16],
    ['유형 관광지', 'type=tour', 5],
    ['유형 음식점', 'type=food', 8],
    ['유형 음식점, 식품접객업 제외', 'type=food&fs=0', 3],
    ['유형 주차장', 'type=parking', 3],
    ['지역 동 미확인만', 'area=unknown', 7],
    ['반려동물 동반 가능만', 'pet=only', 2],
    ['반려동물 전 구역만', 'pet=only&pet_scope=all', 1],
    ['무장애 원문 있는 곳만', 'acc=only', 4],
    ['무장애 항목 접근로', 'acc=only&acc_items=route', 4],
    ['무장애 항목 화장실', 'acc=only&acc_items=restroom', 2],
    ['무장애 항목 엘리베이터', 'acc=only&acc_items=elevator', 1],
    ['주차 후보 있는 곳만', 'parking=only', 5],
    ['반려동물 동반 가능만 + 무장애 원문 있는 곳만', 'pet=only&acc=only', 2],
    ['반려동물 먼저(거르지 않음)', 'pet=first', 16],
  ];
  for (const [name, q, n] of cases) {
    test(`${name} → ${n}곳`, async ({ page }) => {
      await page.goto(`/places?dataset=sample${q ? `&${q}` : ''}`);
      await expectCount(page, n);
    });
  }

  test('반려동물 동반 가능만: 적용 대상 제외 안내(주차장 3곳)', async ({ page }) => {
    await page.goto('/places?dataset=sample&pet=only');
    await expect(page.getByText('주차장 3곳은 이 조건의 적용 대상이 아니라 빠졌습니다.')).toBeVisible();
    await expect(page.locator('.pcard')).toHaveCount(2);
  });

  test('복합 필터 0곳: 원인 안내와 완화 제안(주차를 먼저로 → 2곳)', async ({ page }) => {
    await page.goto('/places?dataset=sample&pet=only&acc=only&parking=only');
    await expectCount(page, 0);
    await expect(page.getByText('조건에 맞는 장소가 없습니다.')).toBeVisible();
    const relax = page.getByRole('button', { name: '주차를 ‘공영주차장 후보 있는 곳 먼저’로 바꾸면 2곳' });
    await expect(relax).toBeVisible();
    await relax.click();
    await expectCount(page, 2);
    await expect(page).toHaveURL(/parking=first/);
  });

  test('반려동물 먼저: 동반 가능 2곳이 맨 앞, 주차장이 맨 뒤', async ({ page }) => {
    await page.goto('/places?dataset=sample&pet=first');
    await expectCount(page, 16);
    const names = await page.locator('.pcard__name').allInnerTexts();
    expect(names.slice(0, 2).sort()).toEqual(['경암동 철길마을', '금강습지생태공원']);
  });

  test('필터 패널로 고르기: 칩 → 동반 가능만 → 전 구역만(즉시 적용, Esc로 닫고 칩으로 초점)', async ({ page }) => {
    await page.goto('/places?dataset=sample');
    await expectCount(page, 16);
    const chip = page.locator('.filterbar .fchip', { hasText: '반려동물' });
    await chip.click();
    // 고르면 URL이 바뀌며 패널이 다시 그려진다. check()는 누른 직후의 상태를 바로 읽어 실패하므로 누른 뒤 결과를 기다린다.
    await page.getByLabel('동반 가능만').click();
    await expectCount(page, 2);
    await expect(chip).toContainText('반려동물: 동반 가능만');
    // 선택 후 패널 제목에도 같은 문구가 생기므로 체크박스 역할로 한정한다.
    const allAreas = page.getByRole('checkbox', { name: /^전 구역만/ });
    await expect(allAreas).not.toBeChecked();
    await allAreas.click();
    await expect(allAreas).toBeChecked();
    await expectCount(page, 1);
    await page.keyboard.press('Escape');
    await expect(page.locator('.fpanel')).toHaveCount(0);
    await expect(chip).toBeFocused();
    await expect(page).toHaveURL(/pet=only&pet_scope=all/);
  });
});

test.describe('곳별 기대 표시(핸드오프 7.1)', () => {
  test.beforeEach(async ({ page }) => blockMap(page));

  test('경암동 철길마을: 반려동물 전 구역, 무장애 원문 7항목, 주차 후보 없음, 운영시간 미수집', async ({ page }) => {
    await page.goto('/places/P-tourapi-2605528?dataset=sample');
    await expect(page.getByRole('heading', { level: 1, name: '경암동 철길마을' })).toBeVisible();
    await expect(page.getByText('반려동물과 함께 들어갈 수 있습니다(전 구역).')).toBeVisible();
    await expect(page.getByText('무장애 안내 원문 7항목 · 판정 전')).toBeVisible();
    await expect(page.getByText('반경 300m 안에서 공영주차장 후보를 찾지 못했습니다. 민영·건물 주차장 정보는 없습니다.')).toBeVisible();
    await expect(page.getByText('운영시간 미수집 · 원천 자료에 운영시간 항목이 없습니다.')).toBeVisible();
    await expect(page.getByText('원문은 시설 안내를 옮긴 것이며, 조건 충족을 판정한 것이 아닙니다.')).toBeVisible();
    await expect(page.getByText('장애인 주차장 있음')).toBeVisible();
  });

  test('발렌타인: 원천 표기 "N"을 불가로 쓰지 않음, 후보 주차장은 표본 밖이라 불러오지 못함', async ({ page }) => {
    await page.goto('/places/P-foodservice-1989001002173857?dataset=sample');
    await expect(page.getByText('인허가 자료에 “N”로 적혀 있지만 이 값의 공식 뜻을 확인하지 않아 판정하지 않습니다.')).toBeVisible();
    await expect(page.locator('.rlist__name', { hasText: '주차장 정보를 불러오지 못했습니다' })).toHaveCount(3);
    await expect(page.locator('.pdetail')).not.toContainText('동반 불가');
  });

  test('동국사(군산): 후보 1 삼학동 1, 2 월명동 2, 3 월명동 11 — 거리 숫자는 근거 펼침 안에만', async ({ page }) => {
    await page.goto('/places/P-tourapi-129509?dataset=sample');
    const rows = page.locator('#parking .rlist__name');
    await expect(rows).toHaveText(['삼학동 1', '월명동 2', '월명동 11']);
    const visibleText = await page.locator('#parking').evaluate((el) => {
      const clone = el.cloneNode(true) as HTMLElement;
      clone.querySelectorAll('details').forEach((d) => d.remove());
      return clone.innerText;
    });
    expect(visibleText).not.toMatch(/\d+\.\d+m/);
    await page.locator('#parking details').first().locator('summary').click();
    await expect(page.locator('#parking').getByText('좌표 간 직선 51.6m(좌표계 미확인) · 직선거리 1위(장소당 최대 3곳)')).toBeVisible();
  });

  test('해송: 두 기록을 합치지 않고 후보로만(HIGH, 2.1m, 구형 EXACT_MATCH 설명은 근거 펼침)', async ({ page }) => {
    await page.goto('/places/P-tourapi-2569129?dataset=sample');
    await expect(page.getByText(/식품접객업 기록 ‘해송’이 같은 장소일 수 있습니다/)).toBeVisible();
    await expect(page.getByText(/좌표 2\.1m 차이 · 미검토/)).toBeVisible();
    await expect(page.getByText('두 기록을 합쳐 보여 주지 않습니다.')).toBeVisible();
    await page.locator('#identity details summary').first().click();
    await expect(page.getByText(/EXACT_MATCH/)).toBeVisible();
    await expect(page.getByText(/식별자 일치가 아니므로 SAME이 아니다/)).toBeVisible();
    await page.getByRole('link', { name: /해송\(식품접객업\) 보기/ }).click();
    await expect(page).toHaveURL(/P-foodservice-2008001002180707/);
    await expect(page.getByRole('heading', { level: 1, name: '해송' })).toBeVisible();
    await expect(page.getByRole('button', { name: /해송/ }).first()).toBeVisible();
  });

  test('새만금횟집(식품접객업): 모호 후보 표시', async ({ page }) => {
    await page.goto('/places/P-foodservice-2008001002180648?dataset=sample');
    await expect(page.getByText(/같은 점수의 다른 후보가 있어 모호함/)).toBeVisible();
  });

  test('등대로: 무장애 상세 미수집, 매칭 평가 안 함', async ({ page }) => {
    await page.goto('/places/P-tourapi-1305903?dataset=sample');
    await expect(page.getByText('무장애 목록에는 있지만 상세를 받지 않았습니다.').first()).toBeVisible();
    await expect(page.getByText(/인허가 정보와 대조하지 않았습니다/)).toBeVisible();
  });

  test('주차장(삼학동 1): 운영시간 행만, 반려동물·무장애·근접 주차 행 없음, 주소 원문 그대로', async ({ page }) => {
    await page.goto('/places/P-parking-PARK-0040?dataset=sample');
    await expect(page.locator('.crow')).toHaveCount(1);
    await expect(page.locator('.crow__name')).toHaveText(['운영시간']);
    await expect(page.getByText(/00:00~23:59로 기록되어 있습니다/)).toBeVisible();
    await expect(page.locator('.phead__addr')).toHaveText('전북특별자치도 군산시 동 국사길19, (금광동 , 베르하임)');
    await expect(page.locator('.phead__meta')).toHaveText('노외주차장 · 금광동');
    await expect(page.getByText(/이 주차장을 후보로 둔 장소/)).toBeVisible();
    await expect(page.locator('#parking-of').getByRole('link', { name: '동국사(군산)' })).toBeVisible();
  });

  test('구불1길 비단강길: "동반할 수 없다는 뜻이 아닙니다"', async ({ page }) => {
    await page.goto('/places/P-tourapi-1034132?dataset=sample');
    await expect(page.getByText('반려동물 동반 정보를 조회했지만 자료가 없습니다. 동반할 수 없다는 뜻이 아닙니다.')).toBeVisible();
  });

  test('경암동 원천 데이터: 조건 관측 31행 중 기본 규칙 1행', async ({ page }) => {
    await page.goto('/places/P-tourapi-2605528/data?dataset=sample&tab=observations');
    await expect(page.locator('.table--obs tbody tr')).toHaveCount(31);
    await expect(page.locator('.table--obs tbody tr.is-default')).toHaveCount(1);
    await expect(page.locator('.table--obs tbody tr.is-default')).toContainText('관측 없음 · 기본 규칙(NO_OBSERVATION)');
  });
});

test.describe('지도·URL·뒤로 가기·키보드', () => {
  test('표본 지도 마커 15곳(충남옥 제외)', async ({ page }) => {
    await page.goto('/places?dataset=sample');
    await expectCount(page, 16);
    expect(await markerTotal(page)).toBe(15);
    // 가상 스크롤 목록이라 맨 아래 묶음은 스크롤해야 그려진다.
    await page.locator('.plist').evaluate((el) => el.scrollTo(0, el.scrollHeight));
    await expect(page.locator('.nolocgroup')).toHaveText(/지도 위치가 없는 장소 1곳/);
    await page.locator('.nolocgroup').click();
    await expect(page.locator('.pcard', { hasText: '충남옥' })).toContainText('지도 위치 없음');
  });

  test('동국사 상세: 지도에 P1~P3 후보 마커, 선택 마커, 300m 점선 원 자료', async ({ page }) => {
    await page.goto('/places/P-tourapi-129509?dataset=sample');
    await expect(page.locator('[data-map-status="ready"]')).toBeVisible({ timeout: 30_000 });
    await expect(page.locator('.pmk-cand')).toHaveText(['P1', 'P2', 'P3'], { timeout: 15_000 });
    await expect(page.locator('.pmk.is-selected')).toHaveCount(1);
  });

  test('카드 → 상세 URL, 뒤로 가기 → 같은 필터의 목록', async ({ page }) => {
    await blockMap(page);
    await page.goto('/places?dataset=sample&type=tour');
    await expectCount(page, 5);
    await page.locator('.pcard', { hasText: '동국사(군산)' }).click();
    await expect(page).toHaveURL(/\/places\/P-tourapi-129509\?type=tour/);
    await expect(page.getByRole('heading', { level: 1, name: '동국사(군산)' })).toBeFocused();
    await page.goBack();
    await expect(page).toHaveURL(/\/places\?(dataset=sample&)?type=tour$/);
    await expectCount(page, 5);
    await page.goForward();
    await expect(page.getByRole('heading', { level: 1, name: '동국사(군산)' })).toBeVisible();
    await page.keyboard.press('Escape');
    await expect(page).toHaveURL(/\/places\?(dataset=sample&)?type=tour$/);
    await expectCount(page, 5);
  });

  test('URL만으로 같은 상태가 다시 열림', async ({ page }) => {
    await blockMap(page);
    await page.goto('/places?dataset=sample&acc=only&acc_items=restroom&sort=name');
    await expectCount(page, 2);
    await expect(page.locator('.pcard__name')).toHaveText(['경암동 철길마을', '금강호 관광지']);
    await expect(page.locator('.filterbar .fchip', { hasText: '무장애' })).toContainText('무장애: 안내 원문 있는 곳만 · 항목 1');
  });

  test('키보드만으로 검색 → 필터 → 장소 선택', async ({ page }) => {
    await blockMap(page);
    await page.goto('/places?dataset=sample');
    await expectCount(page, 16);
    const input = page.getByRole('combobox', { name: '장소 이름' });
    await input.focus();
    await page.keyboard.type('새만금');
    await page.keyboard.press('Enter');
    await expectCount(page, 2);
    // 필터: 유형 분절 버튼으로 이동해 → 키로 음식점, 그다음 칩
    await page.locator('.filterbar .segment__opt.is-on').focus();
    await page.keyboard.press('ArrowRight');
    await page.keyboard.press('ArrowRight');
    await expect(page).toHaveURL(/type=food/);
    await expectCount(page, 2);
    // 목록의 첫 카드까지 Tab
    for (let i = 0; i < 30; i++) {
      await page.keyboard.press('Tab');
      if (await page.evaluate(() => document.activeElement?.classList.contains('pcard'))) break;
    }
    await expect(page.locator('.pcard').first()).toBeFocused();
    await page.keyboard.press('Enter');
    await expect(page).toHaveURL(/\/places\/P-/);
    await expect(page.locator('.phead__name')).toBeFocused();
  });

  test('검색 결과 없음: 필터를 끄고 찾기', async ({ page }) => {
    await blockMap(page);
    await page.goto('/places?dataset=sample&q=%EA%B2%BD%EC%95%94&type=parking');
    await expectCount(page, 0);
    await expect(page.getByText('‘경암’과 일치하는 장소가 없습니다.')).toBeVisible();
    await page.getByRole('button', { name: '필터 1개를 끄고 찾기' }).click();
    await expectCount(page, 1);
    expect(await count(page)).toBe(1);
  });
});

test.describe('데이터 영역', () => {
  test.beforeEach(async ({ page }) => blockMap(page));

  test('표현 비교: 대응표 23행, 행을 고르면 두 창에서 줄 강조, XML·JSON-LD 차이 유지', async ({ page }) => {
    await page.goto('/data/formats?dataset=sample&place=P-tourapi-2605528');
    await expect(page.locator('.fieldmap tbody tr')).toHaveCount(23);
    await page.getByRole('button', { name: '조건 원문 값' }).click();
    await expect(page.locator('.codepane').first().locator('.codepane__line.is-hl').first()).toBeVisible();
    await expect(page.locator('.fieldmap tbody tr', { hasText: '기본 판정' })).toContainText('XML에만');
    // 기준 JSON-LD(커밋 11d81ff 이후)는 routable을 싣지 않고 좌표 유무에서 계산한다 → 'JSON-LD에만'이 아니라 '표현 다름'.
    await expect(page.locator('.fieldmap tbody tr', { hasText: '위치 계산 가능' })).toContainText('표현 다름');
    await expect(page.getByText(/XSD 검증 통과·DTD 검증 통과/)).toBeVisible();
    await page.getByLabel('차이만 보기').check();
    await expect(page.locator('.fieldmap tbody tr', { hasText: '장소 ID' })).toHaveCount(0);
  });

  test('데이터셋 7행, 공영주차장·법정동 이용 조건 확인 필요', async ({ page }) => {
    await page.goto('/data/datasets?dataset=sample');
    await expect(page.locator('.table tbody > tr:not(.row-detail)')).toHaveCount(7);
    await expect(page.locator('tr', { hasText: '군산시 공영주차장' }).getByText('확인 필요').first()).toBeVisible();
    await expect(page.locator('tr', { hasText: '법정동' }).getByText('확인 필요').first()).toBeVisible();
  });

  test('예정 화면: 링크 외 상호작용 요소 없음', async ({ page }) => {
    await page.goto('/data/sparql?dataset=sample');
    await expect(page.getByText('아직 만들지 않았습니다.')).toBeVisible();
    const article = page.locator('article.planned');
    await expect(article.locator('input, textarea, select, button')).toHaveCount(0);
  });

  test('조건 집계: 계약 31개 조건', async ({ page }) => {
    await page.goto('/data/coverage?dataset=sample');
    await expect(page.locator('.table tbody tr')).toHaveCount(31);
  });
});
