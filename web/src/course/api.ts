// 코스 추천 API(scripts/course/api_server.py) 형식과 호출. 개발 서버는 /api 를 Python 서버로 넘긴다(vite.config.ts).
// API 서버가 없으면(Live Server로 web/dist를 띄운 경우 등) 정적 JSON + engine.ts로 같은 결과를 만든다.
import type { FilterState } from '../domain/filters';
import type { PlaceSummary } from '../data/types';
import { recommendLocal, type StaticCourseData } from './engine';
import { resolveAnchors } from './anchors';
import { loadFestivals } from './festival';

export interface CourseStop {
  order: number;
  id: string;
  name: string;
  /** festival = 팝업에서 넣은 축제(festival.ts) */
  kind: 'spot' | 'food' | 'festival';
  category: string;
  addr: string;
  lat: number;
  lng: number;
  scores: { intent: number; acc: number; parking: number; total: number };
  tags: string[];
  acc_has_data: boolean;
  parking: { name: string; distance_m: number; disabled: boolean; lat: number; lng: number; place_id?: string } | null;
  source: string;
  /** 장소 찾기 화면의 장소 id(누르면 왼쪽에 기존 상세). 기존 데이터에 없으면 '' */
  place_id?: string;
  /** 검색어에 이름이 나와 코스에 고정한 장소 */
  anchor?: boolean;
  /** 말한 메뉴로 고른 식당이면 그 메뉴(예: 대패삼겹살) */
  menu?: string;
  /** 머무는 시간(분, 어림) */
  stay_minutes: number;
  /** 이전 경유지에서 이 장소까지 운전 구간. 첫 장소는 null */
  leg: CourseLeg | null;
  /** 축제 경유지일 때만 */
  festival?: { emoji: string; period: string; status: 'ended' | 'ongoing' | 'upcoming' | 'unknown'; venue: string };
}

export interface CourseLeg {
  distance_km: number;
  minutes: number;
}

export interface CourseRoute {
  id: string;
  label: string;
  color: string;
  score: number;
  acc_score: number;
  parking_score: number;
  /** 운전 거리(km). 도로 경로를 받으면 실제 값, 아니면 직선 × 우회 계수 어림 */
  distance_km: number;
  drive_minutes: number;
  stay_minutes: number;
  total_minutes: number;
  stops: CourseStop[];
  /** [lng, lat] 배열. road = 자동차 도로 경로(OSRM), straight = 경유지 사이 직선(도로 경로를 못 받았을 때). */
  polyline: [number, number][];
  polyline_kind: 'straight' | 'road';
}

export interface CourseResponse {
  query: string;
  mode: 'car';
  filters: { type: string; acc: string; parking: string; pet: string };
  intents: { key: string; label: string }[];
  /** 의도를 누가 읽었는지: ai = Gemini(Python 서버) + 단어 목록, keywords = 단어 목록만. 브라우저 계산은 항상 keywords */
  intent_source?: 'ai' | 'keywords';
  /** 검색어에서 찾은 장소(말한 순서)와 데이터에 없어 못 찾은 이름 */
  anchors?: {
    matched: { text: string; name: string; place_id: string }[];
    unmatched: string[];
    source: 'ai' | 'rules';
    /** 말한 메뉴(예: 대패삼겹살) */
    menu?: string;
    /** "축제"만 말해서 경로마다 축제를 넣었는지 */
    festival?: boolean;
  };
  /** Python 서버의 AI가 문장에서 뽑은 장소 이름(말한 순서) */
  ai_places?: string[];
  weights: Record<string, number>;
  candidates: number;
  routes: CourseRoute[];
  /** 누가 계산했는지: Python API 서버 또는 브라우저(정적 실행) */
  engine?: 'api' | 'browser';
}

/** 기존 필터 칩 상태(FilterState)에서 코스 API가 쓰는 값만 뽑는다. 주차장 유형은 코스 대상이 아니라 전체로 본다. */
export function courseParams(s: Pick<FilterState, 'q' | 'type' | 'acc' | 'parking' | 'pet'>, stops?: number): URLSearchParams {
  const p = new URLSearchParams();
  p.set('q', s.q);
  p.set('type', s.type === 'parking' ? 'all' : s.type);
  p.set('acc', s.acc);
  p.set('parking', s.parking);
  p.set('pet', s.pet);
  if (stops) p.set('stops', String(stops)); // 비우면 기본(관광지 4 + 점심 1)
  return p;
}

/** 정적 코스 데이터 위치(data/export/course/v1/places.json → 개발 서버·빌드 모두 /course/v1/). */
export const STATIC_COURSE_URL = '/course/v1/places.json';

let staticData: Promise<StaticCourseData> | null = null;
function loadStatic(): Promise<StaticCourseData> {
  staticData ??= fetch(STATIC_COURSE_URL, { headers: { Accept: 'application/json' } }).then(async (r) => {
    const ct = r.headers.get('content-type') ?? '';
    if (!r.ok || !ct.includes('json')) throw new Error('코스 데이터 파일이 없습니다(web에서 npm run build 또는 npm run dev)');
    return (await r.json()) as StaticCourseData;
  });
  staticData.catch(() => (staticData = null));
  return staticData;
}

/** Python API를 부를지: 개발 서버(npm run dev, /api 프록시가 있음)이거나 빌드 때 VITE_COURSE_API=1이면.
 * 빌드 결과(web/dist)를 Live Server로 띄우면 /api 가 없으니 요청하지 않는다(콘솔 오류 0 유지). */
const USE_API = import.meta.env.DEV || import.meta.env.VITE_COURSE_API === '1';

async function fromApi(params: URLSearchParams, signal?: AbortSignal): Promise<CourseResponse | null> {
  if (!USE_API) return null;
  try {
    const res = await fetch(`/api/course/recommend?${params}`, { signal, headers: { Accept: 'application/json' } });
    // Live Server·preview는 /api 가 없어 404나 index.html(HTML)을 돌려준다 → 브라우저 계산으로 넘어간다.
    if (!res.ok || !(res.headers.get('content-type') ?? '').includes('json')) return null;
    return { ...((await res.json()) as CourseResponse), engine: 'api' };
  } catch (e) {
    if (signal?.aborted) throw e;
    return null;
  }
}

/** Python API가 있으면 쓰고, 없으면(정적 실행) 같은 규칙의 브라우저 계산으로 만든다.
 * 검색어에 장소 이름이 있으면(예: "고래설렁탕 들렀다가 메가커피") 그 장소를 말한 순서대로 고정하고 근처로 채운다.
 * 이 고정 코스는 브라우저 엔진이 만들고, Python 서버가 켜져 있으면 그쪽 AI가 읽은 의도만 받아 쓴다. */
export async function fetchCourses(
  params: URLSearchParams,
  signal?: AbortSignal,
  ctx: { places?: PlaceSummary[] } = {},
): Promise<CourseResponse> {
  const q = params.get('q') ?? '';
  const [data, fest] = await Promise.all([loadStatic(), loadFestivals().catch(() => null)]);
  signal?.throwIfAborted();
  // Python 서버가 켜져 있으면 AI가 의도와 장소 이름을 먼저 읽고, 그 이름을 여기서 공공데이터 장소와 맞춘다.
  const api = await fromApi(params, signal);
  const anchors = resolveAnchors(q, data, ctx.places, fest, api?.ai_places);
  const anchorInfo = {
    matched: anchors.matched,
    unmatched: anchors.unmatched,
    source: anchors.source,
    menu: anchors.menu?.text,
    festival: anchors.festivals.length > 0,
  };
  const needLocal = anchors.places.length > 0 || !!anchors.menu || anchors.festivals.length > 0;
  if (api && !needLocal) return { ...api, anchors: anchorInfo };
  const f = { type: params.get('type') ?? '', acc: params.get('acc') ?? '', parking: params.get('parking') ?? '', pet: params.get('pet') ?? '' };
  const local = recommendLocal(data, q, f, Number(params.get('stops')) || undefined, 3, {
    anchors: anchors.places,
    festivals: anchors.festivals,
    menu: anchors.menu,
    intentKeys: api?.intent_source === 'ai' ? api.intents.map((i) => i.key) : [],
  });
  return { ...local, engine: 'browser', intent_source: api?.intent_source ?? 'keywords', anchors: anchorInfo };
}
