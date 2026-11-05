// 필터와 정렬(docs/ui_design/jdt-ui-handoff.md 4장). 화면과 단위 시험이 같은 함수를 쓴다.
// "먼저"(first)는 정렬, "만"(only)은 거르기. 계약의 필수 조건(MET)은 반려동물 "동반 가능만"에만 해당한다.
import type { PlaceSummary } from '../data/types';
import { ANCHOR_RANK } from './labels';
import { normalizeQuery } from './search';

export type Mode = '' | 'first' | 'only';
export type TypeFilter = 'all' | 'tour' | 'food' | 'parking';
export type FilterKey = 'q' | 'type' | 'area' | 'pet' | 'acc' | 'parking' | 'bbox';
export type BBox = [number, number, number, number];

export interface FilterState {
  q: string;
  type: TypeFilter;
  cat: string[];
  fs: boolean;
  area: string[];
  areaUnknown: boolean;
  pet: Mode;
  petScope: '' | 'all';
  acc: Mode;
  accItems: string[];
  parking: Mode;
  sort: 'default' | 'name';
  bbox: BBox | null;
  view: 'map' | 'list';
  /** 휴대폰 상세의 "지도에서 보기": 이 장소와 주차 후보만(블루프린트 7.5). 핸드오프 4.4에 더한 값 */
  focus: string;
}

export const DEFAULT_STATE: FilterState = {
  q: '', type: 'all', cat: [], fs: true, area: [], areaUnknown: true, pet: '', petScope: '', acc: '', accItems: [],
  parking: '', sort: 'default', bbox: null, view: 'map', focus: '',
};

/** 지역 목록의 "동 미확인" 선택지. 핸드오프 4.4의 area 값에 더한 값이다. */
export const AREA_UNKNOWN = 'unknown';

const MODES: Mode[] = ['', 'first', 'only'];
const list = (v: string | null) => (v ? v.split(',').map((x) => x.trim()).filter(Boolean) : []);

export function parseState(params: URLSearchParams): FilterState {
  const s: FilterState = { ...DEFAULT_STATE, cat: [], area: [], accItems: [] };
  s.q = params.get('q') ?? '';
  const t = params.get('type');
  if (t === 'tour' || t === 'food' || t === 'parking') s.type = t;
  s.cat = list(params.get('cat'));
  s.fs = params.get('fs') !== '0';
  s.area = list(params.get('area'));
  s.areaUnknown = params.get('area_unknown') !== '0';
  const mode = (k: string): Mode => {
    const v = params.get(k) ?? '';
    return MODES.includes(v as Mode) ? (v as Mode) : '';
  };
  s.pet = mode('pet');
  s.petScope = params.get('pet_scope') === 'all' ? 'all' : '';
  s.acc = mode('acc');
  s.accItems = list(params.get('acc_items'));
  s.parking = mode('parking');
  s.sort = params.get('sort') === 'name' ? 'name' : 'default';
  const b = list(params.get('bbox')).map(Number);
  s.bbox = b.length === 4 && b.every(Number.isFinite) ? (b as BBox) : null;
  s.view = params.get('view') === 'list' ? 'list' : 'map';
  s.focus = params.get('focus') ?? '';
  return s;
}

/** 기본값은 쓰지 않는다. 순서는 핸드오프 4.4 표 순서. */
export function serializeState(s: FilterState): URLSearchParams {
  const p = new URLSearchParams();
  if (s.q) p.set('q', s.q);
  if (s.type !== 'all') p.set('type', s.type);
  if (s.cat.length) p.set('cat', s.cat.join(','));
  if (!s.fs) p.set('fs', '0');
  if (s.area.length) p.set('area', s.area.join(','));
  if (!s.areaUnknown) p.set('area_unknown', '0');
  if (s.pet) p.set('pet', s.pet);
  if (s.pet && s.petScope) p.set('pet_scope', s.petScope);
  if (s.acc) p.set('acc', s.acc);
  if (s.acc && s.accItems.length) p.set('acc_items', s.accItems.join(','));
  if (s.parking) p.set('parking', s.parking);
  if (s.sort !== 'default') p.set('sort', s.sort);
  if (s.bbox) p.set('bbox', s.bbox.map((x) => x.toFixed(5)).join(','));
  if (s.view !== 'map') p.set('view', s.view);
  if (s.focus) p.set('focus', s.focus);
  return p;
}

// ─────────────── 판정식(4.1) ───────────────
/** 반려동물: 계약 satisfies_requirement와 같다. ANY_AREA = ALL·PARTIAL, ALL_AREAS = ALL. 적용 대상이 아니면 null. */
export function petOk(p: PlaceSummary, scope: '' | 'all'): boolean | null {
  const c = p.cond.PET_ACCOMPANY;
  if (!c) return null;
  if (c.status !== 'MET') return false;
  return scope === 'all' ? c.qualifier === 'ALL_AREAS' : c.qualifier === 'ALL_AREAS' || c.qualifier === 'PARTIAL_AREAS';
}

/** 무장애: 항목이 MET 또는 (INDETERMINATE + ACC_TEXT_PRESENT). 항목을 고르면 고른 항목 모두. 자료 기준이지 조건 만족이 아니다. */
export function accOk(p: PlaceSummary, items: string[]): boolean | null {
  const a = p.cond.ACCESSIBILITY;
  if (!a) return null;
  const has = new Set([...a.text_items, ...a.met_items]);
  return items.length ? items.every((i) => has.has(i)) : has.size > 0;
}

/** 근처 공영주차장: MET 또는 (INDETERMINATE + PARKING_CANDIDATE_CRS_UNVERIFIED). 근접 후보일 뿐 이용 가능성을 보장하지 않는다. */
export function parkOk(p: PlaceSummary): boolean | null {
  const c = p.cond.PUBLIC_PARKING_WITHIN_300M;
  if (!c) return null;
  return c.status === 'MET' || (c.status === 'INDETERMINATE' && c.reason === 'PARKING_CANDIDATE_CRS_UNVERIFIED');
}

export function matchType(p: PlaceSummary, s: Pick<FilterState, 'type' | 'cat' | 'fs'>): boolean {
  const g = p.category.group;
  if (s.type === 'tour' && !(p.anchor_source === 'tourapi' && g !== 'food')) return false;
  if (s.type === 'food' && (g !== 'food' || (!s.fs && p.anchor_source === 'foodservice'))) return false;
  if (s.type === 'parking' && p.anchor_source !== 'parking') return false;
  if (s.cat.length && !s.cat.includes(p.category.concept)) return false;
  return true;
}

export function matchArea(p: PlaceSummary, s: Pick<FilterState, 'area' | 'areaUnknown'>): boolean {
  if (!s.area.length) return true;
  const g = p.area.group_code;
  if (g) return s.area.includes(g);
  return s.area.includes(AREA_UNKNOWN) || s.areaUnknown;
}

export function matchQuery(p: PlaceSummary, qKey: string): boolean {
  if (!qKey) return true;
  return normalizeQuery(p.name_key || p.name).includes(qKey) || normalizeQuery(p.name).includes(qKey);
}

export function matchBbox(p: PlaceSummary, b: BBox | null): boolean {
  if (!b) return true;
  if (!p.location) return false;
  const lng = Number(p.location.lng);
  const lat = Number(p.location.lat);
  return lng >= b[0] && lng <= b[2] && lat >= b[1] && lat <= b[3];
}

function anyOnly(s: FilterState) {
  return s.pet === 'only' || s.acc === 'only' || s.parking === 'only';
}

/** 조건 필터를 뺀 기본 거르기(검색어·유형·지역·지도 영역). */
function passesBase(p: PlaceSummary, s: FilterState, qKey: string, skip?: FilterKey): boolean {
  if (skip !== 'q' && !matchQuery(p, qKey)) return false;
  if (skip !== 'type' && !matchType(p, s)) return false;
  if (skip !== 'area' && !matchArea(p, s)) return false;
  if (skip !== 'bbox' && !matchBbox(p, s.bbox)) return false;
  return true;
}

function passesConditions(p: PlaceSummary, s: FilterState, skip?: FilterKey): boolean {
  if (skip !== 'pet' && s.pet === 'only' && petOk(p, s.petScope) !== true) return false;
  if (skip !== 'acc' && s.acc === 'only' && accOk(p, s.accItems) !== true) return false;
  if (skip !== 'parking' && s.parking === 'only' && parkOk(p) !== true) return false;
  return true;
}

export function passes(p: PlaceSummary, s: FilterState, qKey = normalizeQuery(s.q), skip?: FilterKey): boolean {
  return passesBase(p, s, qKey, skip) && passesConditions(p, s, skip);
}

// ─────────────── 정렬(4.5) ───────────────
const collator = new Intl.Collator('ko', { ignorePunctuation: true, numeric: true });

/** "먼저"로 고른 조건 중 맞는 개수. */
export function firstScore(p: PlaceSummary, s: FilterState): number {
  let n = 0;
  if (s.pet === 'first' && petOk(p, s.petScope)) n++;
  if (s.acc === 'first' && accOk(p, s.accItems)) n++;
  if (s.parking === 'first' && parkOk(p)) n++;
  return n;
}

export function hasFirst(s: FilterState): boolean {
  return s.pet === 'first' || s.acc === 'first' || s.parking === 'first';
}

export function compareName(a: PlaceSummary, b: PlaceSummary): number {
  return collator.compare(a.name, b.name) || (a.place_id < b.place_id ? -1 : a.place_id > b.place_id ? 1 : 0);
}

export function sortPlaces(list: PlaceSummary[], s: FilterState): PlaceSummary[] {
  if (s.sort === 'name') return [...list].sort(compareName);
  const score = new Map(list.map((p) => [p.place_id, firstScore(p, s)]));
  return [...list].sort(
    (a, b) =>
      (score.get(b.place_id) ?? 0) - (score.get(a.place_id) ?? 0) ||
      ANCHOR_RANK[a.anchor_source] - ANCHOR_RANK[b.anchor_source] ||
      compareName(a, b),
  );
}

// ─────────────── 결과·건수·완화 제안 ───────────────
export interface FilterResult {
  results: PlaceSummary[];
  /** 조건 "만" 때문에 빠진 주차장 수(다른 필터는 적용한 상태, 4.2) */
  excludedParking: number;
  /** 결과 중 좌표 없는 곳 */
  noLocation: PlaceSummary[];
  /** 지도 영역으로 걸러 빠진 좌표 없는 곳 */
  bboxDroppedNoLocation: number;
}

export function applyFilters(places: PlaceSummary[], s: FilterState): FilterResult {
  const qKey = normalizeQuery(s.q);
  const out: PlaceSummary[] = [];
  let excludedParking = 0;
  let bboxDroppedNoLocation = 0;
  const only = anyOnly(s);
  for (const p of places) {
    if (!passesBase(p, s, qKey)) {
      if (s.bbox && !p.location && passesBase(p, s, qKey, 'bbox')) bboxDroppedNoLocation++;
      continue;
    }
    if (!passesConditions(p, s)) {
      if (only && p.anchor_source === 'parking') excludedParking++;
      continue;
    }
    out.push(p);
  }
  const results = sortPlaces(out, s);
  return { results, excludedParking, noLocation: results.filter((p) => !p.location), bboxDroppedNoLocation };
}

export interface Facets {
  type: Record<TypeFilter, number>;
  cat: Record<string, number>;
  fsOff: number;
  area: Record<string, number>;
  pet: { any: number; only: number; onlyAll: number };
  acc: { any: number; only: number; items: Record<string, number> };
  parking: { any: number; only: number };
}

/** 선택지 옆 건수 = 그 필터를 뺀 나머지 필터와 검색어를 적용한 집합에서 그 선택지를 골랐을 때의 수(4.3). */
export function computeFacets(places: PlaceSummary[], s: FilterState, accFields: string[]): Facets {
  const qKey = normalizeQuery(s.q);
  const f: Facets = {
    type: { all: 0, tour: 0, food: 0, parking: 0 },
    cat: {},
    fsOff: 0,
    area: {},
    pet: { any: 0, only: 0, onlyAll: 0 },
    acc: { any: 0, only: 0, items: Object.fromEntries(accFields.map((k) => [k, 0])) },
    parking: { any: 0, only: 0 },
  };
  // 적용 대상이 아닌 주차장은 다른 조건 "만"이 걸려 있으면 passesConditions에서 이미 빠진다.
  for (const p of places) {
    // 유형·분류
    if (passesBase(p, s, qKey, 'type') && passesConditions(p, s)) {
      f.type.all++;
      for (const t of ['tour', 'food', 'parking'] as const) if (matchType(p, { type: t, cat: [], fs: s.fs })) f.type[t]++;
      if (matchType(p, { type: s.type, cat: [], fs: s.fs })) f.cat[p.category.concept] = (f.cat[p.category.concept] ?? 0) + 1;
      if (s.type === 'food' && matchType(p, { type: 'food', cat: s.cat, fs: false })) f.fsOff++;
    }
    // 지역
    if (passesBase(p, s, qKey, 'area') && passesConditions(p, s)) {
      const g = p.area.group_code ?? AREA_UNKNOWN;
      f.area[g] = (f.area[g] ?? 0) + 1;
    }
    if (!passesBase(p, s, qKey)) continue;
    // 반려동물
    if (passesConditions(p, s, 'pet')) {
      f.pet.any++;
      if (petOk(p, '')) f.pet.only++;
      if (petOk(p, 'all')) f.pet.onlyAll++;
    }
    // 무장애
    if (passesConditions(p, s, 'acc')) {
      f.acc.any++;
      if (accOk(p, [])) f.acc.only++;
      for (const k of accFields) if (accOk(p, Array.from(new Set([...s.accItems, k])))) f.acc.items[k]++;
    }
    // 주차
    if (passesConditions(p, s, 'parking')) {
      f.parking.any++;
      if (parkOk(p)) f.parking.only++;
    }
  }
  return f;
}

export interface Relaxation {
  kind: 'to_first' | 'remove';
  key: FilterKey;
  count: number;
  next: FilterState;
  text: string;
}

const FILTER_OBJECT: Record<FilterKey, string> = {
  q: '검색어를', type: '유형을', area: '지역을', pet: '반려동물을', acc: '무장애를', parking: '주차를', bbox: '지도 영역을',
};
const FILTER_SUBJECT: Record<FilterKey, string> = {
  q: '검색어', type: '유형', area: '지역', pet: '반려동물', acc: '무장애', parking: '주차', bbox: '지도 영역',
};
export const FIRST_LABEL: Record<'pet' | 'acc' | 'parking', string> = {
  pet: '동반 가능 먼저',
  acc: '안내 원문 있는 곳 먼저',
  parking: '공영주차장 후보 있는 곳 먼저',
};

/** 결과 0곳일 때 완화 제안: 걸린 필터를 하나씩 풀거나 only를 first로 바꿔 세고, 가장 많이 늘어나는 하나(4.3).
 * 같으면 더 작은 변경(only → first)을 먼저, 그다음 반려동물·무장애·주차·지역·유형·지도 영역 순. */
export function suggestRelaxation(places: PlaceSummary[], s: FilterState): Relaxation | null {
  const cands: Omit<Relaxation, 'count'>[] = [];
  for (const k of ['pet', 'acc', 'parking'] as const) {
    if (s[k] === 'only') {
      cands.push({ kind: 'to_first', key: k, next: { ...s, [k]: 'first' }, text: `${FILTER_OBJECT[k]} ‘${FIRST_LABEL[k]}’로 바꾸면` });
    }
  }
  for (const k of ['pet', 'acc', 'parking'] as const) {
    if (s[k]) cands.push({ kind: 'remove', key: k, next: { ...s, [k]: '' }, text: `${FILTER_SUBJECT[k]} 조건을 풀면` });
  }
  if (s.area.length) cands.push({ kind: 'remove', key: 'area', next: { ...s, area: [] }, text: '지역 조건을 풀면' });
  if (s.type !== 'all' || s.cat.length || !s.fs)
    cands.push({ kind: 'remove', key: 'type', next: { ...s, type: 'all', cat: [], fs: true }, text: '유형 조건을 풀면' });
  if (s.bbox) cands.push({ kind: 'remove', key: 'bbox', next: { ...s, bbox: null }, text: '지도 영역 조건을 풀면' });
  let best: Relaxation | null = null;
  for (const c of cands) {
    const count = applyFilters(places, c.next).results.length;
    if (count > 0 && (!best || count > best.count)) best = { ...c, count };
  }
  return best;
}

export function activeFilterCount(s: FilterState): number {
  return (
    (s.type !== 'all' || s.cat.length || !s.fs ? 1 : 0) +
    (s.area.length ? 1 : 0) +
    (s.pet ? 1 : 0) +
    (s.acc ? 1 : 0) +
    (s.parking ? 1 : 0)
  );
}

/** 초기화: 필터만 지운다. 검색어·정렬·보기는 그대로(블루프린트 7.2). */
export function clearFilters(s: FilterState): FilterState {
  return { ...DEFAULT_STATE, q: s.q, sort: s.sort, view: s.view, cat: [], area: [], accItems: [] };
}
