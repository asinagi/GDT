// 검색어에 나온 장소 이름을 말한 순서대로 코스에 고정하는지.
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import { resolveAnchors } from '../../src/course/anchors';
import { haversineKm, recommendLocal, type StaticCourseData } from '../../src/course/engine';
import type { FestivalData } from '../../src/course/festival';
import { fullIndex } from './data';

const read = <T,>(name: string) =>
  JSON.parse(readFileSync(fileURLToPath(new URL(`../../../data/export/course/v1/${name}`, import.meta.url)), 'utf-8')) as T;
const data = read<StaticCourseData>('places.json');
const fest = read<FestivalData>('festivals.json');
const ui = fullIndex().places;

describe('검색어 속 장소 이름', () => {
  const q = '고래설렁탕 들렀다가 메가커피 가고 불꽃축제 가고싶어';
  const a = resolveAnchors(q, data, ui, fest);

  it('말한 순서대로 찾고, 데이터에 없는 이름은 찾지 못함으로 알린다', () => {
    expect(a.matched.map((m) => m.text)).toEqual(['고래설렁탕', '메가커피']);
    expect(a.matched[0].name).toBe('고래설렁탕');
    expect(a.matched[1].name).toMatch(/메가/);
    expect(a.unmatched).toEqual(['불꽃축제']);
  });

  it('지점이 여럿인 가게(메가커피)는 앞에 말한 장소에서 가장 가까운 지점', () => {
    const [first, second] = a.places;
    const megas = ui.filter((p) => /메가(엠지씨|MGC)?커피/.test(p.name) && p.location);
    const dist = (p: { lat: number; lng: number }) => haversineKm([first.lat, first.lng], [p.lat, p.lng]);
    const nearest = Math.min(...megas.map((p) => dist({ lat: Number(p.location!.lat), lng: Number(p.location!.lng) })));
    expect(dist(second)).toBeLessThanOrEqual(nearest + 1e-9);
  });

  it('고정 장소가 모든 경로에 말한 순서로 들어가고, 나머지는 근처 추천으로 채운다', () => {
    const r = recommendLocal(data, q, {}, undefined, 3, { anchors: a.places });
    expect(r.routes.length).toBeGreaterThanOrEqual(1);
    for (const route of r.routes) {
      const ids = route.stops.filter((s) => s.anchor).map((s) => s.name);
      expect(ids).toEqual(a.places.map((p) => p.name));
      expect(route.stops[0].anchor).toBe(true); // 첫 고정 장소에서 시작
      expect(route.stops.length).toBe(data.car.default_stops);
    }
    // 경로마다 채운 장소가 다르다
    const fills = r.routes.map((x) => x.stops.filter((s) => !s.anchor).map((s) => s.id).join(','));
    expect(new Set(fills).size).toBe(fills.length);
  });

  it('축제 이름("짬뽕축제")은 축제 목록에서 찾는다', () => {
    const f = resolveAnchors('이성당 갔다가 짬뽕축제', data, ui, fest);
    expect(f.matched.map((m) => m.name)).toEqual(['이성당', '군산짬뽕페스티벌']);
    expect(f.places[1].kind).toBe('festival');
  });

  it('말하듯 쓴 문장: 두 글자 지명(은파)·띄어 쓴 가게(메가 커피좀)·"근처"', () => {
    const s = resolveAnchors('은파에서 산책후 고래설렁탕에서 밥먹고 근처 메가 커피좀 들리고 싶어', data, ui, fest);
    expect(s.matched.map((m) => m.text)).toEqual(['은파', '고래설렁탕', '메가 커피']);
    expect(s.matched[0].name).toMatch(/^은파/);
    expect(s.places[0].kind).toBe('spot'); // 지명은 관광지로(같은 이름 식당이 아니라)
    expect(s.matched[1].name).toBe('고래설렁탕');
    expect(s.matched[2].name).toMatch(/메가/);
    expect(s.unmatched).toEqual([]);
    // 코스도 이 순서로
    const r = recommendLocal(data, '은파에서 산책후 고래설렁탕에서 밥먹고 근처 메가 커피좀 들리고 싶어', {}, undefined, 3, { anchors: s.places });
    for (const route of r.routes) expect(route.stops.filter((x) => x.anchor).map((x) => x.name)).toEqual(s.places.map((p) => p.name));
  });

  it('장소 이름이 없는 문장은 고정 장소 없이 지금처럼', () => {
    for (const s of ['아이와 반려동물을 데리고 갈 수 있는 산책', '부모님을 모시고 갈 수 있는 역사 박물관', '근대 역사 맛집']) {
      expect(resolveAnchors(s, data, ui, fest).places, s).toEqual([]);
    }
  });
});

describe('AI가 뽑은 장소 이름', () => {
  it('AI가 준 이름을 데이터와 맞추고, 없는 이름은 찾지 못함(코스에 넣지 않음)', () => {
    const r = resolveAnchors('아무 문장', data, ui, fest, ['은파', '고래설렁탕', '메가커피', '불꽃축제', '없는가게이름']);
    expect(r.source).toBe('ai');
    expect(r.matched.map((m) => m.text)).toEqual(['은파', '고래설렁탕', '메가커피']);
    expect(r.matched[0].name).toMatch(/^은파/);
    expect(r.unmatched).toEqual(['불꽃축제', '없는가게이름']);
  });

  it('AI 이름이 없으면 규칙 방식', () => {
    expect(resolveAnchors('고래설렁탕 갔다가 이성당', data, ui, fest, []).source).toBe('rules');
  });
});

describe('메뉴·축제를 말한 문장', () => {
  const run = (q: string) => {
    const a = resolveAnchors(q, data, ui, fest);
    const r = recommendLocal(data, q, {}, undefined, 3, { anchors: a.places, festivals: a.festivals, menu: a.menu });
    return { a, r };
  };

  it('"축제"만 말하면 경로마다 다른 축제를, "대패삼겹살"이면 그 메뉴 가게를 넣는다', () => {
    const { a, r } = run('장애가 잇는 아이와 함게 산책하며 즐길 축제를 가고싶어 음식은 대패삼겹살이 좋을거 같아');
    expect(a.menu?.text).toBe('대패삼겹살');
    expect(a.festivals.length).toBeGreaterThan(0);
    expect(r.routes.length).toBeGreaterThanOrEqual(2);
    const fests = r.routes.map((x) => x.stops.find((s) => s.kind === 'festival')?.name);
    expect(fests.every(Boolean)).toBe(true);
    expect(new Set(fests).size).toBe(fests.length); // 경로마다 다른 축제
    for (const x of r.routes) {
      const m = x.stops.find((s) => s.menu);
      expect(m?.name).toMatch(/대패|삼겹살/);
      expect(x.stops.filter((s) => s.kind === 'food').length).toBe(1); // 점심은 한 번
    }
  });

  it('"갈비탕 먹고 근대역사말물관 가고 이성당": 오타를 바로잡고, 갈비탕집을 말한 순서(맨 앞)에 넣는다', () => {
    const { a, r } = run('갈비탕 먹고 근대역사말물관 가고 이성당 가고싶어');
    expect(a.matched.map((m) => m.name)).toEqual(['군산근대역사박물관', '이성당']);
    expect(a.menu).toMatchObject({ text: '갈비탕', pos: 0 });
    for (const x of r.routes) {
      const order = x.stops.filter((s) => s.anchor || s.menu).map((s) => (s.menu ? 'menu' : s.name));
      expect(order).toEqual(['menu', '군산근대역사박물관', '이성당']);
      expect(x.stops.find((s) => s.menu)?.name).toMatch(/갈비/);
    }
  });
});

describe('메뉴 자동 인식(목록에 없어도 식당 이름 데이터로)', () => {
  const menuOf = (q: string) => resolveAnchors(q, data, ui, fest).menu;

  it('목록에 없던 음식도 메뉴로 알아듣고, 그 음식 이름이 들어간 식당 후보를 모은다', () => {
    for (const [q, word] of [
      ['마라탕 먹고 싶어', '마라탕'],
      ['쌀국수 먹으러', '쌀국수'],
      ['곱창 먹고 산책', '곱창'],
      ['추어탕 한그릇', '추어탕'],
    ] as const) {
      const m = menuOf(q);
      expect(m?.text, q).toBe(word);
      expect(m!.pool.length, q).toBeGreaterThan(0);
      expect(m!.pool.every((p) => p.kind === 'food' && m!.words.some((w) => p.name.replace(/\s+/g, '').includes(w))), q).toBe(true);
    }
  });

  it('다른 표기도 함께 찾는다(돈가스 ↔ 돈까스, 아귀찜 ↔ 아구찜)', () => {
    expect(menuOf('돈가스 먹고싶어')?.words).toEqual(expect.arrayContaining(['돈가스', '돈까스']));
    expect(menuOf('아귀찜 먹으러 가자')?.words).toEqual(expect.arrayContaining(['아귀찜', '아구찜']));
  });

  it('동네 이름·가게 이름·일반적인 말은 메뉴가 아니다', () => {
    for (const q of ['수송동 산책', '나운 공원', '은파에서 산책', '맛집 가고 싶어', '이성당 가고 싶어', '고래설렁탕 들렀다가']) {
      expect(menuOf(q), q).toBeNull();
    }
  });

  it('동행·몸 상태 말(엄마, 할머니, 무릎)은 가게 이름에 있어도 메뉴가 아니다(엄마손식당)', () => {
    for (const q of ['엄마가 무릎이 안좋으신데 이성당 들렀다가 바다 보러 가고싶어', '할머니랑 친구랑 산책', '우리 가족 여행']) {
      expect(menuOf(q), q).toBeNull();
    }
  });
});

describe('"축제"를 따로 말했을 때만 축제를 넣는다', () => {
  it('없는 축제 이름(불꽃축제)은 다른 축제로 바꾸지 않고 찾지 못함으로만', () => {
    const a = resolveAnchors('고래설렁탕 들렀다가 메가커피 가고 불꽃축제 가고싶어', data, ui, fest);
    expect(a.unmatched).toEqual(['불꽃축제']);
    expect(a.festivals).toEqual([]);
    expect(resolveAnchors('아이랑 축제 가고 싶어', data, ui, fest).festivals.length).toBeGreaterThan(0);
  });
});
