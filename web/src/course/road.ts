// 자동차 도로 경로(OSRM). 경로 목록을 먼저 직선으로 보여 주고, 도로 경로를 받는 대로 선·운전 시간을 바꾼다.
// Python(recommender.road_route)과 같은 요청이다. 실패하면 그 경로는 직선·어림값 그대로 둔다.
import { CONFIG } from '../config';
import type { CourseLeg, CourseResponse, CourseRoute } from './api';

interface RoadResult {
  coords: [number, number][];
  legs: CourseLeg[];
}

const cache = new Map<string, RoadResult>();

const r2 = (x: number) => Math.round(x * 100) / 100;
const r6 = (x: number) => Math.round(x * 1e6) / 1e6;

export async function fetchRoad(points: { lat: number; lng: number }[], signal?: AbortSignal): Promise<RoadResult | null> {
  if (points.length < 2) return null;
  const coords = points.map((p) => `${p.lng.toFixed(6)},${p.lat.toFixed(6)}`).join(';');
  const hit = cache.get(coords);
  if (hit) return hit;
  const timeout = AbortSignal.timeout(CONFIG.routing.timeoutMs);
  const both = signal ? AbortSignal.any([signal, timeout]) : timeout;
  try {
    const res = await fetch(`${CONFIG.routing.osrmUrl}/route/v1/driving/${coords}?overview=full&geometries=geojson&steps=false`, { signal: both });
    if (!res.ok) return null;
    const d = (await res.json()) as {
      code?: string;
      routes?: { geometry: { coordinates: [number, number][] }; legs: { distance: number; duration: number }[] }[];
    };
    const r = d.code === 'Ok' ? d.routes?.[0] : undefined;
    if (!r) return null;
    const out: RoadResult = {
      coords: r.geometry.coordinates.map(([x, y]) => [r6(x), r6(y)]),
      legs: r.legs.map((l) => ({ distance_km: r2(l.distance / 1000), minutes: Math.round(l.duration / 60) })),
    };
    cache.set(coords, out);
    return out;
  } catch (e) {
    if (signal?.aborted) throw e;
    return null; // 시간 초과·네트워크 오류 → 직선 유지
  }
}

/** 도로 경로를 붙인 경로. 운전 거리·시간과 구간(leg)을 실제 값으로 바꾼다. */
export function withRoad(route: CourseRoute, road: RoadResult): CourseRoute {
  const drive = road.legs.reduce((a, l) => a + l.minutes, 0);
  const km = road.legs.reduce((a, l) => a + l.distance_km, 0);
  return {
    ...route,
    polyline: road.coords,
    polyline_kind: 'road',
    distance_km: Math.round(km * 10) / 10,
    drive_minutes: drive,
    total_minutes: drive + route.stay_minutes,
    stops: route.stops.map((s, i) => ({ ...s, leg: i > 0 ? road.legs[i - 1] ?? s.leg : null })),
  };
}

/** 직선인 경로만 차례로(공개 서버 부담을 줄이려고 한 번에 하나씩) 도로 경로로 바꾼다. 바뀔 때마다 onUpdate. */
export async function attachRoads(resp: CourseResponse, onUpdate: (r: CourseResponse) => void, signal?: AbortSignal): Promise<void> {
  let cur = resp;
  for (const route of resp.routes) {
    if (route.polyline_kind === 'road') continue;
    const road = await fetchRoad(route.stops, signal);
    if (signal?.aborted) return;
    if (!road) continue;
    cur = { ...cur, routes: cur.routes.map((r) => (r.id === route.id ? withRoad(r, road) : r)) };
    onUpdate(cur);
  }
}
