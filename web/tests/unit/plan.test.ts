// 시간 제한(정한 시간 안에 끝나게 줄이기)과 시간표(도착·출발 시각).
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import { resolveAnchors } from '../../src/course/anchors';
import { recommendLocal, type StaticCourseData } from '../../src/course/engine';
import type { FestivalData } from '../../src/course/festival';
import { clock, fitBudget, parseClock, schedule, SHORT_STAY } from '../../src/course/plan';
import { fullIndex } from './data';

const read = <T,>(name: string) =>
  JSON.parse(readFileSync(fileURLToPath(new URL(`../../../data/export/course/v1/${name}`, import.meta.url)), 'utf-8')) as T;
const data = read<StaticCourseData>('places.json');
const fest = read<FestivalData>('festivals.json');
const ui = fullIndex().places;

describe('시간 제한', () => {
  const base = recommendLocal(data, '커피 마시고 산책', {});

  it('2시간이면 짧게 둘러보기 기준으로 줄여 2시간 안에 끝낸다', () => {
    const r = fitBudget(base, { budget: 120 });
    for (const route of r.routes) {
      expect(route.total_minutes).toBeLessThanOrEqual(120);
      expect(route.stops.length).toBeGreaterThanOrEqual(1);
      for (const s of route.stops) expect(s.stay_minutes).toBeLessThanOrEqual(SHORT_STAY[s.kind]);
      expect(route.stops.map((s) => s.order)).toEqual(route.stops.map((_, i) => i + 1));
    }
  });

  it('6시간이면 머무는 시간은 그대로, 넘을 때만 줄인다', () => {
    const r = fitBudget(base, { budget: 360 });
    for (const [i, route] of r.routes.entries()) {
      expect(route.total_minutes).toBeLessThanOrEqual(360);
      if (base.routes[i].total_minutes <= 360) expect(route.stops.map((s) => s.id)).toEqual(base.routes[i].stops.map((s) => s.id));
    }
  });

  it('말한 장소·메뉴는 빼지 않는다', () => {
    const q = '갈비탕 먹고 근대역사박물관 가고 이성당 가고싶어';
    const a = resolveAnchors(q, data, ui, fest);
    const r = fitBudget(recommendLocal(data, q, {}, undefined, 3, { anchors: a.places, menu: a.menu }), { budget: 120 });
    for (const route of r.routes) {
      expect(route.stops.some((s) => s.menu)).toBe(true);
      expect(route.stops.filter((s) => s.anchor).map((s) => s.name)).toEqual(['군산근대역사박물관', '이성당']);
    }
  });
});

describe('시간표', () => {
  it('출발 시각부터 운전·머무는 시간을 더해 도착·출발 시각을 매긴다', () => {
    const route = recommendLocal(data, '근대 역사 맛집', {}).routes[0];
    const t = schedule(route, parseClock('10:00'));
    expect(t.stops[0].arrive).toBe(600);
    expect(t.stops[0].depart).toBe(600 + route.stops[0].stay_minutes);
    expect(t.stops[1].arrive).toBe(t.stops[0].depart + route.stops[1].leg!.minutes);
    expect(t.end).toBe(600 + route.total_minutes);
    expect(clock(t.stops[0].arrive)).toBe('10:00');
  });

  it('시각 읽기·쓰기', () => {
    expect(parseClock('09:30')).toBe(570);
    expect(parseClock('잘못된 값')).toBe(600); // 기본 10:00
    expect(clock(125)).toBe('02:05');
  });
});
