// 장소 이름 검색(블루프린트 7.1). 비교 키: NFC 정리 + 공백 제거 + 소문자.
// 목록의 name_key는 정제본 name_comparison_key(NFC·공백 제거)이고, 대소문자는 여기서 맞춘다.
import type { PlaceSummary } from '../data/types';
import { ANCHOR_RANK } from './labels';

export function normalizeQuery(s: string): string {
  return s.normalize('NFC').replace(/\s+/g, '').toLowerCase();
}

const GROUP_ORDER = { tour: 0, food: 1, parking: 2 } as const;
const collator = new Intl.Collator('ko', { ignorePunctuation: true, numeric: true });

export interface Suggestion {
  place: PlaceSummary;
  match: 'name' | 'address';
}

/** 제안 최대 8개. 이름 일치를 유형별로 묶고, 이름 일치가 8개보다 적으면 주소 일치를 따로 덧붙인다. */
export function suggest(places: PlaceSummary[], query: string, max = 8): Suggestion[] {
  const q = normalizeQuery(query);
  if (!q) return [];
  const byName = places.filter((p) => normalizeQuery(p.name_key || p.name).includes(q) || normalizeQuery(p.name).includes(q));
  const order = (a: PlaceSummary, b: PlaceSummary) => {
    const ka = normalizeQuery(a.name).startsWith(q) ? 0 : 1;
    const kb = normalizeQuery(b.name).startsWith(q) ? 0 : 1;
    return (
      GROUP_ORDER[a.category.group] - GROUP_ORDER[b.category.group] ||
      ka - kb ||
      ANCHOR_RANK[a.anchor_source] - ANCHOR_RANK[b.anchor_source] ||
      collator.compare(a.name, b.name) ||
      (a.place_id < b.place_id ? -1 : 1)
    );
  };
  const names = byName.sort(order).slice(0, max).map((place) => ({ place, match: 'name' as const }));
  if (names.length >= max) return names;
  const taken = new Set(names.map((n) => n.place.place_id));
  const byAddr = places
    .filter((p) => !taken.has(p.place_id) && normalizeQuery(p.address.text).includes(q) && q.length >= 2)
    .sort(order)
    .slice(0, max - names.length)
    .map((place) => ({ place, match: 'address' as const }));
  return [...names, ...byAddr];
}

/** 이름에서 검색어와 일치하는 부분(굵기 500)을 나눈다. 공백 때문에 못 찾으면 나누지 않는다. */
export function splitMatch(name: string, query: string): [string, string, string] | null {
  const q = query.trim();
  if (!q) return null;
  const i = name.toLowerCase().indexOf(q.toLowerCase());
  if (i < 0) return null;
  return [name.slice(0, i), name.slice(i, i + q.length), name.slice(i + q.length)];
}
