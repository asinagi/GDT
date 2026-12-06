// 시간 제한과 시간표. 추천 결과(경로 1~3)를 받아 ① 정한 시간 안에 끝나게 경유지를 줄이고 ② 출발 시각부터 도착·출발 시각을 매긴다.
// 서버(Python)·브라우저 어느 쪽 추천이든 같은 결과 형식(CourseResponse)에 적용한다.
import type { CourseLeg, CourseResponse, CourseRoute, CourseStop } from './api';
import { haversineKm } from './engine';

/** 시간 제한 선택지(분). 0 = 제한 없음 */
export const BUDGET_OPTIONS = [0, 120, 180, 240, 360] as const;
/** 경유지 수 선택지 */
export const STOP_OPTIONS = [3, 4, 5, 6] as const;
export const DEFAULT_STOPS = 5;
export const DEFAULT_START = '10:00';

/** 3시간 이하로 정하면 '짧게 둘러보기' 기준으로 머무는 시간을 줄인다(기본은 곳당 60분, 축제 90분). */
export const SHORT_STAY: Record<CourseStop['kind'], number> = { spot: 40, food: 50, festival: 60 };
const SHORT_LIMIT = 180;
// 도로 경로를 받기 전 어림(recommender.py CAR와 같은 값)
const DETOUR = 1.35;
const SPEED_KMH = 35;

export interface PlanOptions {
  /** 총 시간 제한(분). 0이면 제한 없음 */
  budget: number;
}

const at = (s: CourseStop): [number, number] => [s.lat, s.lng];

function estimateLegs(stops: CourseStop[]): CourseLeg[] {
  return stops.slice(1).map((s, i) => {
    const km = haversineKm(at(stops[i]), at(s)) * DETOUR;
    return { distance_km: Math.round(km * 100) / 100, minutes: Math.round((km / SPEED_KMH) * 60) };
  });
}

/** 말한 장소·메뉴·축제는 빼지 않는다 */
const required = (s: CourseStop) => !!s.anchor || !!s.menu || s.kind === 'festival';

function rebuild(route: CourseRoute, stops: CourseStop[], changed: boolean): CourseRoute {
  const legs = changed ? estimateLegs(stops) : stops.slice(1).map((s) => s.leg!).filter(Boolean);
  const next = stops.map((s, i) => ({ ...s, order: i + 1, leg: i > 0 ? legs[i - 1] ?? null : null }));
  const drive = legs.reduce((a, l) => a + l.minutes, 0);
  const stay = next.reduce((a, s) => a + s.stay_minutes, 0);
  return {
    ...route,
    stops: next,
    distance_km: Math.round(legs.reduce((a, l) => a + l.distance_km, 0) * 10) / 10,
    drive_minutes: drive,
    stay_minutes: stay,
    total_minutes: drive + stay,
    // 경유지가 바뀌면 도로 경로를 다시 받는다(road.ts)
    ...(changed ? { polyline: next.map((s) => [s.lng, s.lat] as [number, number]), polyline_kind: 'straight' as const } : {}),
  };
}

/** 정한 시간 안에 끝나도록 경로마다 경유지를 줄인다. 점수가 낮은 곳부터 빼고, 말한 장소·메뉴·축제는 남긴다. */
export function fitBudget(resp: CourseResponse, opts: PlanOptions): CourseResponse {
  if (!opts.budget) return resp;
  const short = opts.budget <= SHORT_LIMIT;
  return {
    ...resp,
    routes: resp.routes.map((r) => {
      let stops = short ? r.stops.map((s) => ({ ...s, stay_minutes: Math.min(s.stay_minutes, SHORT_STAY[s.kind]) })) : r.stops;
      let changed = false;
      let cur = rebuild(r, stops, false);
      while (cur.total_minutes > opts.budget && stops.length > 1) {
        const removable = stops.map((s, i) => ({ s, i })).filter(({ s, i }) => i > 0 && !required(s));
        if (!removable.length) break; // 꼭 들를 곳만 남았으면 더 줄이지 않는다(시간 초과로 표시)
        const drop = removable.reduce((a, b) => (b.s.scores.total < a.s.scores.total ? b : a));
        stops = stops.filter((_, i) => i !== drop.i);
        changed = true;
        cur = rebuild(r, stops, true);
      }
      return changed ? cur : rebuild(r, stops, false);
    }),
  };
}

/** "10:00" → 600(분) */
export function parseClock(v: string | null | undefined): number {
  const m = /^(\d{1,2}):(\d{2})$/.exec(v ?? '');
  if (!m) return parseClock(DEFAULT_START);
  return Math.min(23, Number(m[1])) * 60 + Math.min(59, Number(m[2]));
}

/** 600 → "10:00" (자정 넘으면 '다음날' 없이 24시간제로만) */
export function clock(min: number): string {
  const t = ((Math.round(min) % 1440) + 1440) % 1440;
  return `${String(Math.floor(t / 60)).padStart(2, '0')}:${String(t % 60).padStart(2, '0')}`;
}

export interface StopTime {
  arrive: number;
  depart: number;
}

/** 출발 시각부터 경유지마다 도착·출발 시각(분). 첫 장소 도착 = 출발 시각. */
export function schedule(route: CourseRoute, startMin: number): { stops: StopTime[]; end: number } {
  let t = startMin;
  const stops = route.stops.map((s, i) => {
    if (i > 0) t += s.leg?.minutes ?? 0;
    const arrive = t;
    t += s.stay_minutes;
    return { arrive, depart: t };
  });
  return { stops, end: t };
}
