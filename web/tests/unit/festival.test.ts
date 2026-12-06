// 축제 팝업 → 경로에 추가: 기간 표시·상태, URL 값, 끼워 넣기(가장 덜 늘어나는 자리)와 합계 재계산.
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import { recommendLocal, type StaticCourseData } from '../../src/course/engine';
import {
  applyFestivals, festivalPeriod, festivalStatus, parsePicks, serializePicks, type FestivalData,
} from '../../src/course/festival';

const read = <T,>(name: string) =>
  JSON.parse(readFileSync(fileURLToPath(new URL(`../../../data/export/course/v1/${name}`, import.meta.url)), 'utf-8')) as T;
const places = read<StaticCourseData>('places.json');
const fest = read<FestivalData>('festivals.json');
const byId = (id: string) => fest.festivals.find((f) => f.id === `fest:${id}`)!;

describe('축제 목록', () => {
  // 2026-12-04: 그래프는 축제 기간을 진술하지 않는다(ISS-01). 2026-12-06: 기간·장소는 공식 원천
  // TourAPI detailIntro2(data/festivals/festival_dates_tourapi.csv)에서 받아 코스 DTO에만 채운다. 설명은 비운다.
  it('축제 기간·장소는 TourAPI 공식 값 — 이름·좌표는 유지, 설명은 비움', () => {
    const official = Object.fromEntries(
      readFileSync(fileURLToPath(new URL('../../../data/festivals/festival_dates_tourapi.csv', import.meta.url)), 'utf-8')
        .trim().split('\n').slice(1).map((l) => l.split(',')).map(([id, , , start, end]) => [id, { start, end }]),
    );
    for (const f of fest.festivals) {
      const o = official[f.id.replace('fest:', '')];
      expect(f.start).toBe(o?.start ?? '');
      expect(f.end).toBe(o?.end ?? '');
      expect(f.desc).toBe('');
      if (o) expect(festivalPeriod(f)).not.toBe('기간 미확인');
    }
    expect(byId('jjamppong').start).toBe('2026-10-09');
    expect(byId('jjamppong').lat).toBeGreaterThan(35);
  });

  it('기간 계산 규칙: 지난 축제는 종료, 기간이 없으면 일정 미확인', () => {
    const sample = byId('jjamppong'); // 2026-10-09 ~ 10-11 (TourAPI)
    expect(festivalPeriod(sample)).toBe('10.09(금) ~ 10.11(일)');
    expect(festivalStatus(sample, new Date(2026, 10, 30))).toBe('ended');
    expect(festivalStatus(sample, new Date(2026, 9, 10))).toBe('ongoing');
    expect(festivalStatus(sample, new Date(2026, 8, 1))).toBe('upcoming');
    expect(festivalStatus({ ...sample, start: '', end: '' })).toBe('unknown');
    expect(festivalPeriod({ ...sample, start: '', end: '' })).toBe('기간 미확인');
  });

  it('URL 값 ?fest=time_travel,jjamppong 을 읽고 쓴다(예전 1:형식은 번호를 버리고, 잘못된 값·중복은 버린다)', () => {
    const p = parsePicks('time_travel,2:jjamppong,1:time_travel,x:bad,3:,a b');
    expect(p).toEqual(['time_travel', 'jjamppong']);
    expect(serializePicks(p)).toBe('time_travel,jjamppong');
  });
});

describe('경로에 축제 넣기', () => {
  const base = recommendLocal(places, '근대 역사 맛집', {});

  it('경로 1~3 모두에 한 번씩 들어가고, 순서 번호·구간·합계가 다시 계산된다', () => {
    const out = applyFestivals(base, ['jjamppong', 'jjamppong'], fest);
    for (const [i, r] of out.routes.entries()) {
      expect(r.stops.filter((s) => s.kind === 'festival').length).toBe(1);
      expect(r.stops.length).toBe(base.routes[i].stops.length + 1);
    }
    const r = out.routes[0];
    expect(r.stops.length).toBe(base.routes[0].stops.length + 1);
    expect(r.stops.filter((s) => s.kind === 'festival').map((s) => s.name)).toEqual(['군산짬뽕페스티벌']);
    expect(r.stops.map((s) => s.order)).toEqual(r.stops.map((_, i) => i + 1));
    expect(r.stops[0].leg).toBeNull();
    expect(r.stops.slice(1).every((s) => s.leg)).toBe(true);
    expect(r.stay_minutes).toBe(base.routes[0].stay_minutes + fest.stay_minutes);
    expect(r.total_minutes).toBe(r.drive_minutes + r.stay_minutes);
    expect(r.polyline_kind).toBe('straight'); // 도로 경로는 road.ts가 다시 받는다
  });

  it('운전이 가장 덜 늘어나는 자리에 넣는다', () => {
    const r = applyFestivals(base, ['time_travel'], fest).routes[0];
    const pos = r.stops.findIndex((s) => s.kind === 'festival');
    const others = r.stops.filter((s) => s.kind !== 'festival');
    const km = (st: { lat: number; lng: number }[]) =>
      st.slice(1).reduce((d, s, i) => d + Math.hypot(s.lat - st[i].lat, (s.lng - st[i].lng) * Math.cos((36 * Math.PI) / 180)), 0);
    const f = r.stops[pos];
    for (let i = 0; i <= others.length; i++) {
      const alt = [...others.slice(0, i), f, ...others.slice(i)];
      expect(km(r.stops)).toBeLessThanOrEqual(km(alt) + 1e-9);
    }
  });

  it('없는 축제는 무시한다', () => {
    expect(applyFestivals(base, ['nope'], fest)).toEqual(base);
  });
});
