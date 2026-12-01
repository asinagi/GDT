// 코스 추천: 브라우저 계산(engine.ts)이 Python(recommender.py)과 같은 경로를 내는지, 응답 형식이 지도에 맞는지.
// 기준값(golden)은 Python이 places.json을 만들 때 함께 적는다. npm test 앞의 pretest가 없으면 만든다.
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import { detectIntents, queryTokens, recommendLocal, type StaticCourseData } from '../../src/course/engine';

const data = JSON.parse(
  readFileSync(fileURLToPath(new URL('../../../data/export/course/v1/places.json', import.meta.url)), 'utf-8'),
) as StaticCourseData;

describe('코스 추천 브라우저 계산', () => {
  it('Python과 같은 의도·후보 수·경로(경유지 순서까지)', () => {
    expect(data.golden.length).toBeGreaterThan(0);
    for (const g of data.golden) {
      const r = recommendLocal(data, g.q, g.filters);
      expect(r.intents.map((i) => i.key), g.q).toEqual(g.intents);
      expect(r.candidates, g.q).toBe(g.candidates);
      expect(r.routes.map((x) => x.stops.map((s) => s.id)), g.q).toEqual(g.routes);
      expect(r.routes.map((x) => x.drive_minutes), g.q).toEqual(g.drive_minutes);
    }
  });

  it('자차 당일치기: 기본 경유지 5곳(관광지 4 + 점심 1), 점심은 첫 자리가 아니고, 구간마다 운전 시간', () => {
    const r = recommendLocal(data, '바다 보고 근대 역사 맛집', {});
    for (const route of r.routes) {
      expect(route.stops.length).toBe(data.car.default_stops);
      expect(route.stops.filter((s) => s.kind === 'food').length).toBe(1);
      expect(route.stops[0].kind).toBe('spot');
      expect(route.stops[0].leg).toBeNull();
      for (const s of route.stops.slice(1)) expect(s.leg!.minutes).toBeGreaterThanOrEqual(0);
      expect(route.total_minutes).toBe(route.drive_minutes + route.stay_minutes);
    }
  });

  it('경로는 1~3개, 초록색, 폴리라인은 [lng, lat]이고 첫·끝 점이 첫·끝 경유지', () => {
    const r = recommendLocal(data, '장애가 있는 아이와 산책하고 싶어요', { acc: 'first' });
    expect(r.routes.length).toBeGreaterThanOrEqual(1);
    expect(r.routes.length).toBeLessThanOrEqual(3);
    for (const route of r.routes) {
      expect(route.color).toBe('#16a34a');
      expect(route.stops.map((s) => s.order)).toEqual(route.stops.map((_, i) => i + 1));
      const [first, last] = [route.stops[0], route.stops[route.stops.length - 1]];
      expect(route.polyline[0]).toEqual([expect.closeTo(first.lng, 5), expect.closeTo(first.lat, 5)]);
      expect(route.polyline.at(-1)).toEqual([expect.closeTo(last.lng, 5), expect.closeTo(last.lat, 5)]);
    }
  });

  it('‘만’ 조건은 거른다: 무장애만 → 모든 경유지에 무장애 자료, 주차만 → 주차 점수 0.5 이상', () => {
    for (const s of recommendLocal(data, '', { acc: 'only' }).routes.flatMap((x) => x.stops)) expect(s.acc_has_data).toBe(true);
    for (const s of recommendLocal(data, '', { parking: 'only' }).routes.flatMap((x) => x.stops)) expect(s.scores.parking).toBeGreaterThanOrEqual(0.5);
  });

  it('검색 문장 해석: 의도 단어와 장소 이름 단어', () => {
    expect(detectIntents(data, '휠체어로 근대 역사 거리').map((i) => i.key)).toEqual(['barrier_free', 'history']);
    expect(queryTokens(data, '은파호수공원에서 쉬고 싶어요')).toContain('은파호수공원');
    // 비슷한 말(사전 확장)
    const keys = (q: string) => detectIntents(data, q).map((i) => i.key);
    expect(keys('멍멍이랑 바람 쐬기')).toEqual(['walk', 'pet']);
    expect(keys('손주 데리고 바닷가 드라이브')).toEqual(['sea', 'kids']); // 바다·섬은 산책과 따로
    expect(keys('휠체어 탄 할머니랑 짬뽕 먹으러')).toEqual(['barrier_free', 'food']);
    expect(keys('코스 소개를 해줘')).toEqual([]); // '개'가 들어 있어도 반려동물이 아니다
    // 흔한 말·의도 단어 조각은 장소 이름 매칭에 쓰지 않는다('여행'→시간여행마을 가점 방지)
    expect(queryTokens(data, '고양이랑 바닷가 여행')).toEqual([]);
  });
});
