// 브라우저 코스 추천(자차 당일치기, 서버 없이 정적으로 띄운 경우: Live Server·vite preview).
// scripts/course/recommender.py 의 score_intent·weights_for·score_all·build_routes·route_polyline 을 그대로 옮겼다.
// 지저분한 원천 파싱과 무장애·주차 점수는 Python이 미리 계산해 /course/v1/places.json 으로 내보낸다.
// 두 구현이 같은 결과를 내는지는 places.json의 golden(파이썬 결과)으로 단위 시험한다(tests/unit/course.test.ts).
import type { CourseLeg, CourseResponse, CourseRoute, CourseStop } from './api';

export interface StaticIntent {
  key: string;
  label: string;
  triggers: string[];
  name_kw: string[];
  lcls_prefix: string[];
  categories: string[];
}

export interface StaticPlace {
  id: string;
  name: string;
  /** festival = 검색어에 나온 축제를 고정 장소로 넣을 때만 */
  kind: 'spot' | 'food' | 'festival';
  category: string;
  lat: number;
  lng: number;
  addr: string;
  lcls: string;
  acc: number;
  acc_tags: string[];
  acc_has_data: boolean;
  pet: boolean | null;
  source: string;
  parking: number;
  parking_tags: string[];
  parking_info: CourseStop['parking'];
  place_id: string;
  festival?: CourseStop['festival'];
}

/** 공영주차장(recommender.py export의 lots). 검색어에 나온 장소의 근처 주차장 계산에 쓴다. */
export interface StaticLot {
  id: string;
  name: string;
  lat: number;
  lng: number;
  disabled: boolean | null;
  place_id: string;
}

/** 자차 당일치기 설정(recommender.py CAR). */
export interface CarConfig {
  parking_weight: number;
  leg_max_km: number;
  leg_max_km_acc: number;
  /** 이보다 적게 묶이는 동네는 코스로 내지 않는다 */
  min_stops: number;
  /** 코스의 모든 장소를 출발 장소에서 직선 이 거리 안에서 고른다 */
  cluster_km: number;
  km_penalty: number;
  food_km_penalty: number;
  seed_gap_km: number;
  detour: number;
  speed_kmh: number;
  stay_min: Record<string, number>;
  default_stops: number;
}

export interface StaticCourseData {
  schema: string;
  intents: StaticIntent[];
  stopwords: string[];
  car: CarConfig;
  lots?: StaticLot[];
  places: StaticPlace[];
  golden: { q: string; filters: Record<string, string>; intents: string[]; candidates: number; routes: string[][]; drive_minutes: number[] }[];
}

export interface CourseFilters {
  type: string;
  acc: string;
  parking: string;
  pet: string;
}

const SCHEMA = 'jdt-course-v1';
const ROUTE_COLOR = '#16a34a';

/** Python round(x, n)과 같게(동률은 거의 없어 반올림 방식 차이는 무시한다). */
const round = (x: number, n: number) => {
  const f = 10 ** n;
  return Math.round(x * f) / f;
};

type Pt = [number, number]; // [lat, lng]

export function haversineKm(a: Pt, b: Pt): number {
  const r = Math.PI / 180;
  const [lat1, lng1, lat2, lng2] = [a[0] * r, a[1] * r, b[0] * r, b[1] * r];
  const h = Math.sin((lat2 - lat1) / 2) ** 2 + Math.cos(lat1) * Math.cos(lat2) * Math.sin((lng2 - lng1) / 2) ** 2;
  return 2 * 6371.0088 * Math.asin(Math.sqrt(h));
}

const clean = (v: unknown) => {
  const s = v == null ? '' : String(v).trim();
  return ['nan', 'none', 'null', '-', 'n/a'].includes(s.toLowerCase()) ? '' : s;
};

export function filtersFrom(m: Partial<Record<keyof CourseFilters, string>>): CourseFilters {
  const mode = (v?: string) => (v === 'first' || v === 'only' ? v : '');
  const t = clean(m.type) || 'all';
  return { type: ['all', 'tour', 'food'].includes(t) ? t : 'all', acc: mode(m.acc), parking: mode(m.parking), pet: mode(m.pet) };
}

export function detectIntents(data: StaticCourseData, query: string): StaticIntent[] {
  const q = clean(query).replace(/\s+/g, '');
  return data.intents.filter((it) => it.triggers.some((t) => q.includes(t)));
}

export function queryTokens(data: StaticCourseData, query: string): string[] {
  const stop = new Set([...data.intents.flatMap((it) => it.triggers), ...data.stopwords]);
  const toks = clean(query).match(/[가-힣A-Za-z0-9]{2,}/g) ?? [];
  const out: string[] = [];
  for (const t of toks) {
    const t2 = t.replace(/(에서|으로|와|과|이랑|랑|하고|을|를|이|가|은|는|도|에)$/, '');
    // 의도 단어가 섞인 짧은 단어("산책길")는 빼고, 긴 고유 이름("은파호수공원")은 남긴다.
    // 의도 단어의 조각("고양이"→"고양", "바닷가"→"바닷")도 뺀다.
    const words = [...stop];
    if (t2.length >= 2 && !stop.has(t2) && !words.some((s) => s.includes(t2)) && !(t2.length <= 3 && words.some((s) => t2.includes(s)))) out.push(t2);
  }
  return out;
}

function scoreIntent(p: StaticPlace, intents: StaticIntent[], tokens: string[]): number {
  const topical = intents.filter((it) => !['barrier_free', 'parking', 'pet'].includes(it.key));
  let s = 0;
  if (topical.length) {
    const per = 1 / topical.length;
    for (const it of topical) {
      let hit = 0;
      if (it.key === 'food') hit = p.kind === 'food' ? 1 : 0;
      else {
        // 거의 모든 이름에 붙는 '군산'은 빼고 본다(recommender.score_intent와 같다)
        if (it.name_kw.some((k) => p.name.replaceAll('군산', '').includes(k))) hit += 0.6;
        if (p.lcls && it.lcls_prefix.some((c) => p.lcls.startsWith(c))) hit += 0.4;
        if (it.categories.includes(p.category)) hit += 0.25;
        if (it.key === 'kids' && (p.acc_tags.includes('유모차') || p.acc_tags.includes('수유실'))) hit += 0.3;
      }
      s += per * Math.min(hit, 1);
    }
  } else {
    s = p.kind === 'spot' && (p.category === '관광지' || p.category === '문화시설') ? 0.35 : 0.2;
  }
  if (tokens.length && tokens.some((t) => p.name.includes(t) || p.addr.includes(t))) s += 0.5;
  return Math.min(s, 1);
}

function weightsFor(intents: StaticIntent[], f: CourseFilters, car: CarConfig): Record<string, number> {
  const keys = new Set(intents.map((i) => i.key));
  // 문장 의도가 코스를 가른다. 무장애는 문장·칩에서 원할 때만 크게(recommender.weights_for와 같다).
  const w: Record<string, number> = { intent: 0.6, acc: 0.15, parking: car.parking_weight };
  if (keys.has('barrier_free') || f.acc === 'first') w.acc += 0.45;
  if (keys.has('parking') || keys.has('barrier_free') || f.parking === 'first') w.parking += 0.15;
  if (keys.has('pet') || f.pet === 'first') w.pet = 0.25;
  const total = Object.values(w).reduce((a, b) => a + b, 0);
  return Object.fromEntries(Object.entries(w).map(([k, v]) => [k, v / total]));
}

interface Scored {
  p: StaticPlace;
  intent: number;
  acc: number;
  parking: number;
  total: number;
  tags: string[];
  /** 검색어에 이름이 나와 코스에 고정한 장소 */
  anchor?: boolean;
  /** 말한 메뉴로 고른 식당이면 그 메뉴 */
  menu?: string;
}

/** recommender.py nearest_parking·score_parking과 같은 규칙: 600m 안 가장 가까운 공영주차장(장애인 구역이면 100m까지 양보). */
export function parkingFor(at: { lat: number; lng: number }, lots: StaticLot[], ownDisabled: boolean) {
  let best: StaticLot | null = null;
  let bestD: number | null = null;
  for (const lot of lots) {
    const d = haversineKm([at.lat, at.lng], [lot.lat, lot.lng]);
    if (d <= 0.6 && (bestD === null || d < bestD || (!!lot.disabled && !best!.disabled && d - bestD < 0.1))) {
      best = lot;
      bestD = d;
    }
  }
  const info: CourseStop['parking'] =
    best && bestD !== null
      ? { name: best.name, distance_m: Math.round(bestD * 1000), disabled: !!best.disabled, lat: best.lat, lng: best.lng, place_id: best.place_id }
      : null;
  if (ownDisabled) return { score: 1, tags: [] as string[], info };
  if (!best || bestD === null || !info) return { score: 0, tags: [] as string[], info: null };
  if (bestD <= 0.3 && best.disabled) return { score: 0.85, tags: [`장애인 주차 공영주차장 ${info.distance_m}m`], info };
  if (bestD <= 0.3) return { score: 0.55, tags: [`공영주차장 ${info.distance_m}m`], info };
  return { score: 0.3, tags: [`공영주차장 ${info.distance_m}m`], info };
}

const pt = (s: Scored): Pt => [s.p.lat, s.p.lng];

function scoreAll(data: StaticCourseData, query: string, f: CourseFilters, extraIntents: string[] = []) {
  // extraIntents: Python 서버의 AI가 읽은 의도(단어 목록 결과와 합친다, recommender.score_all과 같다)
  const found = new Set([...detectIntents(data, query).map((i) => i.key), ...extraIntents]);
  const intents = data.intents.filter((it) => found.has(it.key));
  const tokens = queryTokens(data, query);
  const w = weightsFor(intents, f, data.car);
  const needAcc = f.acc === 'only' || intents.some((i) => i.key === 'barrier_free');
  const topical = intents.filter((i) => !['barrier_free', 'parking', 'pet'].includes(i.key)).length > 0;
  const out: Scored[] = [];
  for (const p of data.places) {
    if (f.type === 'tour' && p.kind !== 'spot') continue;
    if (f.type === 'food' && p.kind !== 'food') continue;
    if (f.acc === 'only' && !p.acc_has_data) continue;
    if (f.pet === 'only' && p.pet !== true) continue;
    const si = scoreIntent(p, intents, tokens);
    const sp = p.parking;
    if (f.parking === 'only' && sp < 0.5) continue;
    let total = w.intent * si + w.acc * p.acc + w.parking * sp + (w.pet ?? 0) * (p.pet ? 1 : 0);
    // 주제 의도가 있는데 거의 맞지 않는 곳은 크게 깎는다(늘 같은 시내 코스가 나오지 않게)
    if (topical && si < 0.2) total *= 0.4;
    if (needAcc && !p.acc_has_data) total *= 0.45;
    if (p.category === '쇼핑' && si < 0.3) total *= 0.7;
    const tags = [...new Set([...p.acc_tags, ...p.parking_tags, ...(p.pet ? ['반려동물 동반'] : [])])];
    out.push({ p, intent: round(si, 3), acc: round(p.acc, 3), parking: round(sp, 3), total: round(total, 4), tags });
  }
  out.sort((a, b) => b.total - a.total || (a.p.name < b.p.name ? -1 : a.p.name > b.p.name ? 1 : 0));
  return { scored: out, intents, w };
}

const routeCost = (r: Scored[]) => r.slice(1).reduce((d, s, i) => d + haversineKm(pt(r[i]), pt(s)), 0);

function orderNearest(stops: Scored[]): Scored[] {
  if (stops.length <= 2) return stops;
  const rest = stops.slice(1);
  let route = [stops[0]];
  while (rest.length) {
    let bi = 0;
    for (let i = 1; i < rest.length; i++) {
      if (haversineKm(pt(route[route.length - 1]), pt(rest[i])) < haversineKm(pt(route[route.length - 1]), pt(rest[bi]))) bi = i;
    }
    route.push(rest.splice(bi, 1)[0]);
  }
  let improved = true;
  while (improved) {
    improved = false;
    for (let i = 1; i < route.length - 1; i++) {
      for (let j = i + 1; j < route.length; j++) {
        const cand = [...route.slice(0, i), ...route.slice(i, j + 1).reverse(), ...route.slice(j + 1)];
        if (routeCost(cand) + 1e-9 < routeCost(route)) {
          route = cand;
          improved = true;
        }
      }
    }
  }
  return route;
}

/** 점심을 첫 장소 뒤에 넣는다: 늘어나는 이동 거리 + 코스 가운데에서 벗어난 정도(자리당 0.5km)가 가장 작은 자리. */
function insertLunch(spots: Scored[], food: Scored): Scored[] {
  const mid = spots.length / 2;
  let best = 1;
  let bestV = Infinity;
  for (let i = 1; i <= spots.length; i++) {
    const v = routeCost([...spots.slice(0, i), food, ...spots.slice(i)]) + 0.5 * Math.abs(i - mid);
    if (v < bestV) {
      best = i;
      bestV = v;
    }
  }
  return [...spots.slice(0, best), food, ...spots.slice(best)];
}

function buildRoutes(
  scored: Scored[],
  car: CarConfig,
  o: { maxRoutes: number; stops: number; legMaxKm: number; wantFood: boolean; type: string },
): Scored[][] {
  const spots = o.type !== 'food' ? scored.filter((s) => s.p.kind === 'spot') : [];
  const foods = scored.filter((s) => s.p.kind === 'food');
  const main = spots.length ? spots : foods;
  const used = new Set<string>();
  const seeds: Scored[] = [];
  const routes: Scored[][] = [];
  const nFood = o.wantFood && spots.length && foods.length && o.type === 'all' ? 1 : 0;
  const nMain = o.stops - nFood;
  for (const seed of main.slice(0, 60)) {
    if (routes.length >= o.maxRoutes) break;
    if (used.has(seed.p.id)) continue;
    if (seeds.some((s) => haversineKm(pt(seed), pt(s)) < car.seed_gap_km)) continue;
    const chosen = [seed];
    const pool = main.filter((s) => !used.has(s.p.id) && s.p.id !== seed.p.id);
    while (chosen.length < nMain) {
      const last = pt(chosen[chosen.length - 1]);
      let best: Scored | null = null;
      let bestV = -1e9;
      for (const c of pool) {
        const d = haversineKm(last, pt(c));
        if (d > o.legMaxKm || haversineKm(pt(seed), pt(c)) > car.cluster_km || chosen.some((x) => x.p.name === c.p.name)) continue;
        const v = c.total - car.km_penalty * d;
        if (v > bestV) {
          best = c;
          bestV = v;
        }
      }
      if (!best) break;
      chosen.push(best);
      pool.splice(pool.indexOf(best), 1);
    }
    let food: Scored | null = null;
    if (nFood) {
      const c: Pt = [chosen.reduce((a, s) => a + s.p.lat, 0) / chosen.length, chosen.reduce((a, s) => a + s.p.lng, 0) / chosen.length];
      const cands = foods.slice(0, 200).filter((f) => !used.has(f.p.id) && haversineKm(c, pt(f)) <= Math.min(o.legMaxKm, car.cluster_km));
      if (cands.length) {
        const val = (f: Scored) => f.total - car.food_km_penalty * haversineKm(c, pt(f));
        food = cands[0];
        for (const f of cands) if (val(f) > val(food)) food = f;
      }
    }
    // 한 동네에 장소가 너무 적으면(3곳 미만) 이 출발지는 건너뛰고 다음 후보로(recommender.build_routes와 같다)
    if (chosen.length + (food ? 1 : 0) < Math.min(car.min_stops, o.stops)) continue;
    let ordered = orderNearest(chosen);
    if (food) ordered = insertLunch(ordered, food); // 점심은 코스 중간
    routes.push(ordered);
    seeds.push(seed);
    for (const s of ordered) used.add(s.p.id);
  }
  return routes;
}

function interpolate(a: Pt, b: Pt, stepKm = 0.25): [number, number][] {
  const n = Math.max(1, Math.trunc(haversineKm(a, b) / stepKm));
  return Array.from({ length: n + 1 }, (_, i) => [round(a[1] + ((b[1] - a[1]) * i) / n, 6), round(a[0] + ((b[0] - a[0]) * i) / n, 6)]);
}

function routePolyline(r: Scored[]): [number, number][] {
  const line: [number, number][] = [];
  for (let i = 1; i < r.length; i++) {
    const seg = interpolate(pt(r[i - 1]), pt(r[i]));
    line.push(...(line.length ? seg.slice(1) : seg));
  }
  if (!line.length && r.length) line.push([r[0].p.lng, r[0].p.lat]);
  return line;
}

/** 도로 경로를 받기 전 어림: 직선 × 우회 계수, 평균 시속(recommender.estimate_legs). */
function estimateLegs(r: Scored[], car: CarConfig): CourseLeg[] {
  return r.slice(1).map((s, i) => {
    const km = haversineKm(pt(r[i]), pt(s)) * car.detour;
    return { distance_km: round(km, 2), minutes: Math.round((km / car.speed_kmh) * 60) };
  });
}

/** Python recommend_courses(road=False)와 같은 응답을 브라우저에서 만든다. 도로 경로는 road.ts가 이어서 붙인다. */
/** 검색어에 나온 장소(anchors)를 말한 순서대로 고정하고, 남은 자리를 근처 추천 장소로 채운다.
 * 채우는 장소는 경로마다 다르게(앞 경로에서 쓴 곳은 빼고) 고르고, 첫 고정 장소 뒤의 가장 덜 돌아가는 자리에 넣는다. */
function buildAnchored(
  scored: Scored[],
  anchors: Scored[],
  car: CarConfig,
  o: { maxRoutes: number; stops: number; legMaxKm: number; wantFood: boolean; type: string },
): Scored[][] {
  const sameAs = (a: StaticPlace, b: StaticPlace) =>
    a.id === b.id || (!!a.place_id && a.place_id === b.place_id) || (a.name === b.name && haversineKm([a.lat, a.lng], [b.lat, b.lng]) < 0.2);
  const nFill = Math.max(0, o.stops - anchors.length);
  if (!nFill) return [anchors];
  const hasFood = anchors.some((a) => a.p.kind === 'food');
  const needFood = o.wantFood && o.type === 'all' && !hasFood;
  const free = scored.filter((s) => !anchors.some((a) => sameAs(a.p, s.p)));
  const used = new Set<string>();
  const routes: Scored[][] = [];
  for (let k = 0; k < o.maxRoutes; k++) {
    let route = [...anchors];
    let added = 0;
    for (let i = 0; i < nFill; i++) {
      const wantKind = o.type === 'food' ? 'food' : needFood && i === nFill - 1 ? 'food' : 'spot';
      let best: Scored | null = null;
      let bestV = -1e9;
      for (const c of free) {
        if (c.p.kind !== wantKind || used.has(c.p.id) || route.includes(c) || route.some((r) => r.p.name === c.p.name)) continue;
        const d = Math.min(...route.map((r) => haversineKm(pt(r), pt(c))));
        if (d > o.legMaxKm) continue;
        const v = c.total - car.km_penalty * d;
        if (v > bestV) {
          best = c;
          bestV = v;
        }
      }
      if (!best) continue;
      // 첫 고정 장소 뒤에서 이동이 가장 덜 늘어나는 자리(고정 장소끼리의 순서는 그대로)
      let at = 1;
      let atV = Infinity;
      for (let j = 1; j <= route.length; j++) {
        const v = routeCost([...route.slice(0, j), best, ...route.slice(j)]);
        if (v < atV - 1e-9) {
          at = j;
          atV = v;
        }
      }
      route = [...route.slice(0, at), best, ...route.slice(at)];
      added++;
    }
    if (!added && routes.length) break; // 더 채울 곳이 없으면 같은 경로를 반복하지 않는다
    for (const s of route) if (!s.anchor) used.add(s.p.id);
    routes.push(route);
  }
  return routes;
}

export interface RecommendOptions {
  /** 검색어에서 찾은 장소(anchors.ts). 있으면 말한 순서대로 코스에 고정한다. */
  anchors?: StaticPlace[];
  /** Python 서버의 AI가 읽은 의도 key */
  intentKeys?: string[];
  /** "축제"만 말했을 때 경로마다 한 곳씩 넣을 축제(앞에서부터) */
  festivals?: StaticPlace[];
  /** 메뉴만 말했을 때(예: 대패삼겹살) 점심으로 넣을 식당 후보. pos = 그 앞에 말한 장소 수(말한 순서대로 넣는다) */
  menu?: { text: string; words: string[]; pool: StaticPlace[]; pos: number | null } | null;
}

export function recommendLocal(
  data: StaticCourseData,
  query: string,
  filters: Partial<CourseFilters>,
  stops?: number,
  maxRoutes = 3,
  opts: RecommendOptions = {},
): CourseResponse {
  if (data.schema !== SCHEMA) throw new Error(`코스 데이터 형식이 다릅니다(${data.schema})`);
  const car = data.car;
  const f = filtersFrom(filters);
  const nStops = Math.max(2, Math.min(Math.trunc(stops ?? 0) || car.default_stops, 7));
  const nRoutes = Math.max(1, Math.min(Math.trunc(maxRoutes) || 3, 3));
  const { scored, intents, w } = scoreAll(data, query, f, opts.intentKeys ?? []);
  const keys = new Set(intents.map((i) => i.key));
  const legMax = keys.has('barrier_free') || f.acc ? car.leg_max_km_acc : car.leg_max_km;
  const routeOpts = { maxRoutes: nRoutes, stops: nStops, legMaxKm: legMax, wantFood: keys.has('food') || f.type === 'all', type: f.type };
  const anchorPlaces = opts.anchors ?? [];
  let routes: Scored[][];
  const makeAnchor = (p: StaticPlace, extra: Partial<Scored> = {}): Scored => {
      // 추천 후보에 있던 장소는 미리 계산한 주차 점수를, 아니면 공영주차장 목록으로 새로 계산한다.
      const pk = p.parking_info ? { score: p.parking, tags: p.parking_tags, info: p.parking_info } : parkingFor(p, data.lots ?? [], p.acc_tags.includes('장애인 주차'));
      const total = w.intent * 1 + w.acc * p.acc + w.parking * pk.score + (w.pet ?? 0) * (p.pet ? 1 : 0);
      const place: StaticPlace = { ...p, parking: pk.score, parking_tags: pk.tags, parking_info: pk.info };
      return {
        p: place,
        intent: 1,
        acc: round(p.acc, 3),
        parking: round(pk.score, 3),
        total: round(total, 4),
        anchor: true,
        tags: [...new Set([...p.acc_tags, ...pk.tags, ...(p.pet ? ['반려동물 동반'] : [])])],
        ...extra,
      };
  };
  const anchors = anchorPlaces.map((p) => makeAnchor(p));
  const fests = opts.festivals ?? [];
  if (fests.length && !anchorPlaces.some((p) => p.kind === 'festival')) {
    // "축제"만 말했으면 경로마다 다른 축제 하나를 먼저 넣고 그 근처로 채운다
    routes = fests
      .slice(0, nRoutes)
      .map((f) => buildAnchored(scored, [makeAnchor(f), ...anchors], car, { ...routeOpts, maxRoutes: 1 })[0])
      .filter(Boolean);
  } else if (anchors.length) {
    routes = buildAnchored(scored, anchors, car, routeOpts);
  } else {
    routes = buildRoutes(scored, car, routeOpts);
  }
  // 메뉴를 말했으면(예: 대패삼겹살) 경로마다 가장 가까운 그 메뉴 식당을 점심 자리에(없으면 넣는다)
  const menu = opts.menu;
  if (menu?.pool.length) {
    routes = routes.map((route) => {
      let r = route;
      if (r.some((s) => s.menu)) return r;
      // 말한 자리가 있으면(갈비탕 먹고 → 박물관) 그 앞뒤 고정 장소 근처에서, 아니면 코스 중심 근처에서 고른다
      const anchorIdx = r.map((s, i) => (s.anchor ? i : -1)).filter((i) => i >= 0);
      // 가게 이름을 직접 말한 경우에만 말한 순서 자리에 넣는다(축제만 말했으면 중간 점심 자리로)
      const menuAt = menu.pos !== null && anchorPlaces.length && anchorIdx.length ? Math.min(menu.pos, anchorIdx.length) : null;
      const near = menuAt === null ? null : r[anchorIdx[Math.min(menuAt, anchorIdx.length - 1)]];
      const c: Pt = near
        ? [near.p.lat, near.p.lng]
        : [r.reduce((a, s) => a + s.p.lat, 0) / r.length, r.reduce((a, s) => a + s.p.lng, 0) / r.length];
      const rank = (p: StaticPlace) => {
        const i = menu.words.findIndex((w) => p.name.replace(/\s+/g, '').toLowerCase().includes(w));
        return i < 0 ? 99 : i;
      };
      // 동네(3km) 안에서 이름이 가장 잘 맞는 집(대패삼겹살 → 대패 → 삼겹살 순), 그중 가장 가까운 곳.
      // 3km 안에 하나도 없으면 8km까지 넓혀 같은 순서로.
      const dist = (p: StaticPlace) => haversineKm(c, [p.lat, p.lng]);
      const pick = (maxKm: number) =>
        [...menu.pool].filter((p) => dist(p) <= maxKm && rank(p) < 99).sort((a, b) => rank(a) - rank(b) || dist(a) - dist(b))[0];
      const best = pick(car.cluster_km) ?? pick(8);
      if (!best) return r;
      const m = makeAnchor(best, { anchor: false, menu: menu.text });
      if (menuAt !== null) {
        // 말한 순서 자리에 넣고, 채워 넣었던 다른 식당은 뺀다(점심이 두 번이 되지 않게)
        const rest = r.filter((s) => !(s.p.kind === 'food' && !s.anchor));
        const idx = rest.map((s, i) => (s.anchor ? i : -1)).filter((i) => i >= 0);
        const at = menuAt < idx.length ? idx[menuAt] : idx[idx.length - 1] + 1;
        return [...rest.slice(0, at), m, ...rest.slice(at)];
      }
      // 채워 넣었던 다른 식당은 빼고(점심 한 번), 메뉴 식당을 동선이 가장 덜 늘어나는 자리에(첫 장소 뒤)
      r = r.filter((s) => !(s.p.kind === 'food' && !s.anchor));
      let pos = 1;
      let posV = Infinity;
      for (let j = 1; j <= r.length; j++) {
        const v = routeCost([...r.slice(0, j), m, ...r.slice(j)]);
        if (v < posV - 1e-9) {
          pos = j;
          posV = v;
        }
      }
      return [...r.slice(0, pos), m, ...r.slice(pos)];
    });
  }
  const avg = (r: Scored[], k: 'total' | 'acc' | 'parking') => round(r.reduce((a, s) => a + s[k], 0) / r.length, 3);
  const stayOf = (s: Scored) => car.stay_min[s.p.kind] ?? (s.p.kind === 'festival' ? 90 : 60); // 축제는 festivals.json stay_minutes와 같게
  const out: CourseRoute[] = routes.map((r, i) => {
    const legs = estimateLegs(r, car);
    const drive = legs.reduce((a, l) => a + l.minutes, 0);
    const stay = r.reduce((a, s) => a + stayOf(s), 0);
    return {
      id: `route-${i + 1}`,
      label: `경로 ${i + 1}`,
      color: ROUTE_COLOR,
      score: avg(r, 'total'),
      acc_score: avg(r, 'acc'),
      parking_score: avg(r, 'parking'),
      distance_km: round(legs.reduce((a, l) => a + l.distance_km, 0), 1),
      drive_minutes: drive,
      stay_minutes: stay,
      total_minutes: drive + stay,
      stops: r.map((s, k) => ({
        order: k + 1,
        id: s.p.id,
        name: s.p.name,
        kind: s.p.kind,
        category: s.p.category,
        addr: s.p.addr,
        lat: s.p.lat,
        lng: s.p.lng,
        scores: { intent: s.intent, acc: s.acc, parking: s.parking, total: s.total },
        tags: s.tags,
        acc_has_data: s.p.acc_has_data,
        parking: s.p.parking_info,
        source: s.p.source,
        place_id: s.p.place_id,
        anchor: !!s.anchor,
        menu: s.menu,
        festival: s.p.festival,
        stay_minutes: stayOf(s),
        leg: k > 0 ? legs[k - 1] : null,
      })),
      polyline: routePolyline(r),
      polyline_kind: 'straight',
    };
  });
  return {
    query,
    mode: 'car',
    filters: f,
    intents: intents.map((i) => ({ key: i.key, label: i.label })),
    weights: Object.fromEntries(Object.entries(w).map(([k, v]) => [k, round(v, 3)])),
    candidates: scored.length,
    routes: out,
  };
}
