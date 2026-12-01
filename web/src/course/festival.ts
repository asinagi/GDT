// 축제 팝업 → "경로에 추가하기". 축제 목록은 data/festivals/gunsan_festivals.csv(사람이 고친다)를
// recommender.py --export 가 좌표·근처 주차장을 붙여 /course/v1/festivals.json 으로 내보낸다.
// 고른 축제는 그 경로에서 운전이 가장 덜 늘어나는 자리에 끼워 넣고, 도로 경로는 road.ts가 다시 받는다.
import type { CourseLeg, CourseResponse, CourseRoute, CourseStop } from './api';
import { haversineKm } from './engine';

export interface Festival {
  id: string; // fest:time_travel
  content_id: string;
  name: string;
  emoji: string;
  start: string; // YYYY-MM-DD, 모르면 ''
  end: string;
  venue: string;
  addr: string;
  desc: string;
  lat: number;
  lng: number;
  parking: CourseStop['parking'];
  place_id: string;
}

export interface FestivalData {
  schema: string;
  stay_minutes: number;
  detour: number;
  speed_kmh: number;
  festivals: Festival[];
}

/** 코스에 넣기로 고른 축제 id(time_travel, fest: 접두어 없이). 추천 경로 1~3 모두에 들어간다. URL ?fest=time_travel,jjamppong */
export type FestivalPick = string;

export const FESTIVAL_URL = '/course/v1/festivals.json';

let cache: Promise<FestivalData> | null = null;
export function loadFestivals(): Promise<FestivalData> {
  cache ??= fetch(FESTIVAL_URL, { headers: { Accept: 'application/json' } }).then(async (r) => {
    if (!r.ok || !(r.headers.get('content-type') ?? '').includes('json')) throw new Error('축제 데이터 파일이 없습니다');
    return (await r.json()) as FestivalData;
  });
  cache.catch(() => (cache = null));
  return cache;
}

export const shortId = (id: string) => id.replace(/^fest:/, '');

/** ?fest=time_travel,jjamppong 을 읽는다. 예전 형식(1:jjamppong)의 경로 번호는 버린다. 잘못된 값·중복은 버린다. */
export function parsePicks(v: string | null): FestivalPick[] {
  if (!v) return [];
  const out: FestivalPick[] = [];
  for (const part of v.split(',')) {
    const m = /^(?:\d+:)?([A-Za-z0-9_-]+)$/.exec(part.trim());
    if (m && !out.includes(m[1])) out.push(m[1]);
  }
  return out;
}

export const serializePicks = (p: FestivalPick[]) => p.join(',');

export type FestivalStatus = 'ended' | 'ongoing' | 'upcoming' | 'unknown';

export function festivalStatus(f: Festival, today = new Date()): FestivalStatus {
  if (!f.start) return 'unknown';
  const d = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}-${String(today.getDate()).padStart(2, '0')}`;
  if (d < f.start) return 'upcoming';
  if (d > (f.end || f.start)) return 'ended';
  return 'ongoing';
}

export const STATUS_LABEL: Record<FestivalStatus, string> = { ended: '종료', ongoing: '진행 중', upcoming: '예정', unknown: '일정 미확인' };

const DOW = ['일', '월', '화', '수', '목', '금', '토'];
function md(iso: string): string {
  const [y, m, d] = iso.split('-').map(Number);
  return `${String(m).padStart(2, '0')}.${String(d).padStart(2, '0')}(${DOW[new Date(y, m - 1, d).getDay()]})`;
}

/** 10.09(금) ~ 10.11(일). 기간을 모르면 '기간 미확인'. */
export function festivalPeriod(f: Festival): string {
  if (!f.start) return '기간 미확인';
  return f.end && f.end !== f.start ? `${md(f.start)} ~ ${md(f.end)}` : md(f.start);
}

function festivalStop(f: Festival, data: FestivalData): CourseStop {
  const st = festivalStatus(f);
  return {
    order: 0,
    id: f.id,
    name: f.name,
    kind: 'festival',
    category: '축제',
    addr: f.addr,
    lat: f.lat,
    lng: f.lng,
    scores: { intent: 0, acc: 0, parking: f.parking ? 1 : 0, total: 0 },
    tags: [`${f.emoji} 축제`, `${festivalPeriod(f)} · ${STATUS_LABEL[st]}`],
    acc_has_data: false,
    parking: f.parking,
    source: 'TourAPI 행사·축제',
    place_id: f.place_id,
    stay_minutes: data.stay_minutes,
    leg: null,
    festival: { emoji: f.emoji, period: festivalPeriod(f), status: st, venue: f.venue },
  };
}

const at = (s: CourseStop): [number, number] => [s.lat, s.lng];
const cost = (stops: CourseStop[]) => stops.slice(1).reduce((d, s, i) => d + haversineKm(at(stops[i]), at(s)), 0);

/** 축제를 운전이 가장 덜 늘어나는 자리에 넣고, 구간·합계를 어림값으로 다시 계산한다(도로 경로는 나중에 다시 받는다). */
export function insertFestival(route: CourseRoute, f: Festival, data: FestivalData): CourseRoute {
  if (route.stops.some((s) => s.id === f.id)) return route;
  const stop = festivalStop(f, data);
  let best = 0;
  let bestV = Infinity;
  for (let i = 0; i <= route.stops.length; i++) {
    const v = cost([...route.stops.slice(0, i), stop, ...route.stops.slice(i)]);
    if (v < bestV - 1e-9) {
      best = i;
      bestV = v;
    }
  }
  const stops = [...route.stops.slice(0, best), stop, ...route.stops.slice(best)];
  const legs: CourseLeg[] = stops.slice(1).map((s, i) => {
    const km = haversineKm(at(stops[i]), at(s)) * data.detour;
    return { distance_km: Math.round(km * 100) / 100, minutes: Math.round((km / data.speed_kmh) * 60) };
  });
  const drive = legs.reduce((a, l) => a + l.minutes, 0);
  const stay = stops.reduce((a, s) => a + s.stay_minutes, 0);
  return {
    ...route,
    stops: stops.map((s, i) => ({ ...s, order: i + 1, leg: i > 0 ? legs[i - 1] : null })),
    polyline: stops.map((s) => [s.lng, s.lat] as [number, number]),
    polyline_kind: 'straight',
    distance_km: Math.round(legs.reduce((a, l) => a + l.distance_km, 0) * 10) / 10,
    drive_minutes: drive,
    stay_minutes: stay,
    total_minutes: drive + stay,
  };
}

/** 추천 결과의 경로 1~3 모두에 고른 축제들을 넣는다. 없는 축제는 건너뛴다. */
export function applyFestivals(resp: CourseResponse, picks: FestivalPick[], data: FestivalData | null): CourseResponse {
  if (!data || !picks.length) return resp;
  const byId = new Map(data.festivals.map((f) => [shortId(f.id), f]));
  return {
    ...resp,
    routes: resp.routes.map((r) => {
      let out = r;
      for (const id of picks) {
        const f = byId.get(id);
        if (f) out = insertFestival(out, f, data);
      }
      return out;
    }),
  };
}
