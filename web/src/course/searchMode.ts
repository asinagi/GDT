// 장소 찾기 검색창 하나로 "장소 이름 찾기"와 "여행 문장 → 코스 추천"을 가른다(데스크톱).
// - 맞는 장소 이름이 없으면 → 코스
// - 띄어 쓴 여러 낱말에 여행 의도 단어(부모님·역사·산책…)가 있고, 어떤 장소 이름과도 거의 같지 않으면 → 코스
//   예: "역사 박물관"은 '군산근대역사박물관'의 일부지만 문장으로 본다. "은파호수공원"·"경암동 철길마을"은 이름 찾기.
// 의도 단어는 recommender.py --export 가 내보내는 작은 파일(/course/v1/intents.json)에서 읽는다.
import type { PlaceSummary } from '../data/types';
import { normalizeQuery } from '../domain/search';

let triggers: string[] | null = null;
let loading: Promise<void> | null = null;

/** 의도 단어를 미리 받아 둔다(몇 KB). 못 받으면 "맞는 이름이 없을 때만 코스"로 동작한다. */
export function preloadIntents(): Promise<void> {
  loading ??= fetch('/course/v1/intents.json', { headers: { Accept: 'application/json' } })
    .then(async (r) => {
      if (r.ok && (r.headers.get('content-type') ?? '').includes('json')) triggers = ((await r.json()) as { triggers: string[] }).triggers;
    })
    .catch(() => undefined);
  return loading;
}

export function hasTripWords(q: string): boolean {
  const k = q.replace(/\s+/g, '');
  return !!triggers?.some((t) => k.includes(t));
}

/** 'course'면 코스 추천, 'name'이면 기존 장소 이름 찾기. */
export function searchMode(q: string, places: PlaceSummary[] | undefined): 'course' | 'name' {
  const key = normalizeQuery(q);
  if (!key || !places) return 'name';
  const names = places.map((p) => normalizeQuery(p.name_key || p.name));
  const hits = names.filter((n) => n.includes(key));
  if (!hits.length) return 'course';
  const sentence = /\s/.test(q.trim()) && hasTripWords(q);
  const nearExact = hits.some((n) => key.length >= n.length * 0.7);
  return sentence && !nearExact ? 'course' : 'name';
}

/** 시험·미리 받은 값으로 의도 단어를 넣는다. */
export function setIntentTriggers(list: string[]): void {
  triggers = list;
}
