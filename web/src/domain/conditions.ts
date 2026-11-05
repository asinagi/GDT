// 조건 표시 규칙(docs/ui_design/jdt-ui-handoff.md 3장)의 단일 원본. 카드·상세·근거·표시 기준 페이지가 모두 여기서 문구를 찾는다.
// 표에 없는 조합이 오면 문구를 지어내지 않고 "표시 규칙 없음"을 돌려준다(개발 빌드에서는 콘솔 오류).
import type { AccSummary, ParkingSummary, PetSummary, Status } from '../data/types';

export const STATUSES: Status[] = ['MET', 'NOT_MET', 'INDETERMINATE', 'NO_INFORMATION', 'NOT_COLLECTED'];

export const STATUS_NAME: Record<Status, string> = {
  MET: '충족',
  NOT_MET: '미충족',
  INDETERMINATE: '판정 불가',
  NO_INFORMATION: '정보 없음',
  NOT_COLLECTED: '미수집',
};

/** 홈 3절·표시 기준 1절의 뜻 문구. */
export const STATUS_MEANING: Record<Status, string> = {
  MET: '원천에 조건을 충족한다는 기록이 있습니다',
  NOT_MET: '원천에 충족하지 않는다는 기록이 있습니다',
  INDETERMINATE: '자료는 있지만 충족 여부를 정할 수 없습니다',
  NO_INFORMATION: '조회했지만 해당 정보가 없습니다',
  NOT_COLLECTED: '아직 조회하지 않았거나 원천이 없습니다',
};

/** 판정 불가의 사유별 부제(블루프린트 8.1). */
export const INDETERMINATE_SUBTITLE: Record<string, string> = {
  ACC_TEXT_PRESENT: '원문 있음 · 판정 전',
  PET_SOURCE_MEANING_UNVERIFIED: '원천 표기 의미 확인 전',
  PET_TEXT_UNCLASSIFIED: '문구 분류 전',
  PARKING_CANDIDATE_CRS_UNVERIFIED: '좌표계 확인 전',
  CONFLICTING_OBSERVATIONS: '원천끼리 엇갈림',
  HOURS_SOURCE_UNIFORM_UNVERIFIED: '확인 전',
};

export const CONDITION_NAME: Record<string, string> = {
  PET_ACCOMPANY: '반려동물',
  ACCESSIBILITY: '무장애',
  PUBLIC_PARKING_WITHIN_300M: '근처 공영주차장',
  OPERATING_HOURS: '운영시간',
};

export interface Copy {
  /** 카드의 짧은 문구(ConditionBadge) */
  card: string;
  /** 상세 조건 행의 문장 */
  detail: string;
  /** 규칙이 없을 때 true */
  missing?: boolean;
}

export function missingRule(status: string, reason: string): Copy {
  const text = `표시 규칙 없음: ${status}/${reason}`;
  if (import.meta.env?.DEV) console.error(text);
  return { card: text, detail: text, missing: true };
}

function fill(template: string, vars: Record<string, string | number>): string {
  return template.replace(/\{(\w+)\}/g, (_, k: string) => String(vars[k] ?? `{${k}}`));
}

// ─────────────── 반려동물(3.2) ───────────────
export const PET_COPY: Record<string, { card: string; detail: string; evidence: string }> = {
  'MET|PET_EXPLICIT_ALLOWED|ALL_AREAS': {
    card: '반려동물 전 구역',
    detail: '반려동물과 함께 들어갈 수 있습니다(전 구역).',
    evidence: 'record',
  },
  'MET|PET_EXPLICIT_ALLOWED|PARTIAL_AREAS': {
    card: '반려동물 일부 구역',
    detail: '일부 구역만 반려동물과 함께 들어갈 수 있습니다. 전 구역 동반을 원하면 조건에 맞지 않습니다.',
    evidence: 'record',
  },
  'NOT_MET|PET_EXPLICIT_NOT_ALLOWED|': {
    card: '반려동물 동반 불가',
    detail: '원천에 반려동물 동반 불가로 기록되어 있습니다.',
    evidence: 'record',
  },
  'INDETERMINATE|PET_TEXT_UNCLASSIFIED|': {
    card: '반려동물 판정 불가',
    detail: '동반 안내 문구가 있지만 가능·불가로 분류하지 않았습니다.',
    evidence: 'raw',
  },
  'INDETERMINATE|PET_SOURCE_MEANING_UNVERIFIED|': {
    card: '반려동물 판정 불가',
    detail: '인허가 자료에 “{raw}”로 적혀 있지만 이 값의 공식 뜻을 확인하지 않아 판정하지 않습니다.',
    evidence: 'record',
  },
  'INDETERMINATE|CONFLICTING_OBSERVATIONS|': {
    card: '반려동물 판정 불가',
    detail: '원천끼리 내용이 엇갈려 판정하지 않습니다.',
    evidence: 'all',
  },
  'NO_INFORMATION|PET_NO_DATA|': {
    card: '반려동물 정보 없음',
    detail: '반려동물 동반 정보를 조회했지만 자료가 없습니다. 동반할 수 없다는 뜻이 아닙니다.',
    evidence: 'record',
  },
  'NO_INFORMATION|PET_FIELD_EMPTY|': {
    card: '반려동물 정보 없음',
    detail: '인허가 자료의 반려동물 칸이 비어 있습니다.',
    evidence: 'record',
  },
  'NOT_COLLECTED|PET_NOT_QUERIED|': {
    card: '반려동물 미수집',
    detail: '이 장소는 반려동물 동반 정보를 조회하지 않았습니다.',
    evidence: 'default',
  },
};

export function petCopy(p: Pick<PetSummary, 'status' | 'reason' | 'qualifier'>, raw = ''): Copy {
  const c = PET_COPY[`${p.status}|${p.reason}|${p.status === 'MET' ? p.qualifier : ''}`];
  if (!c) return missingRule(p.status, p.reason);
  return { card: c.card, detail: fill(c.detail, { raw }) };
}

// ─────────────── 무장애(3.3) ───────────────
/** 화면 요약(계약 판정이 아니다). */
export const ACC_SUMMARY_COPY: Record<string, { card: string; detail: string }> = {
  'MET|': { card: '무장애 충족 {n}항목', detail: '무장애 항목 {n}개가 충족으로 기록되어 있습니다.' },
  'INDETERMINATE|ACC_TEXT_PRESENT': { card: '무장애 원문 {n}항목', detail: '무장애 안내 원문 {n}항목 · 판정 전' },
  'NO_INFORMATION|ACC_FIELD_EMPTY_AFTER_FETCH': {
    card: '무장애 정보 없음',
    detail: '무장애 상세를 받았지만 항목에 적힌 내용이 없습니다.',
  },
  'NOT_COLLECTED|ACC_DETAIL_NOT_COLLECTED': {
    card: '무장애 미수집',
    detail: '무장애 목록에는 있지만 상세를 받지 않았습니다.',
  },
  'NOT_COLLECTED|ACC_NOT_IN_SOURCE': { card: '무장애 미수집', detail: '무장애 여행 정보에 이 장소가 없습니다.' },
};

export function accCopy(a: Pick<AccSummary, 'summary' | 'reason' | 'text_items' | 'met_items'>): Copy {
  const key = a.summary === 'MET' ? 'MET|' : `${a.summary}|${a.reason}`;
  const c = ACC_SUMMARY_COPY[key];
  if (!c) return missingRule(a.summary, a.reason);
  const n = a.summary === 'MET' ? a.met_items.length : a.text_items.length;
  return { card: fill(c.card, { n }), detail: fill(c.detail, { n }) };
}

/** 항목별 표시(AccessibilityList) */
export const ACC_ITEM_RULE: Record<string, 'text' | 'empty' | 'group-detail-missing' | 'group-not-in-source' | 'met'> = {
  'INDETERMINATE|ACC_TEXT_PRESENT': 'text',
  'NO_INFORMATION|ACC_FIELD_EMPTY_AFTER_FETCH': 'empty',
  'NOT_COLLECTED|ACC_DETAIL_NOT_COLLECTED': 'group-detail-missing',
  'NOT_COLLECTED|ACC_NOT_IN_SOURCE': 'group-not-in-source',
};

export const ACC_FIXED_NOTE = '원문은 시설 안내를 옮긴 것이며, 조건 충족을 판정한 것이 아닙니다.';

// ─────────────── 300m 안 공영주차장(3.4) ───────────────
export const PARKING_COPY: Record<string, { card: string; detail: string }> = {
  'MET|PARKING_CANDIDATE_CRS_DECLARED': {
    card: '주차 후보 {n}곳',
    detail: '좌표 기준 반경 300m 안에 공영주차장이 {n}곳 있습니다. 이 장소의 전용 주차장은 아닙니다.',
  },
  'INDETERMINATE|PARKING_CANDIDATE_CRS_UNVERIFIED': {
    card: '주차 후보 {n}곳',
    detail:
      '좌표 기준 반경 300m 안에서 공영주차장 후보 {n}곳을 찾았습니다. 좌표계가 확인되지 않아 실제 거리, 걸어서 갈 수 있는지, 이용 가능 여부를 보장하지 않습니다.',
  },
  'NO_INFORMATION|PARKING_NO_CANDIDATE': {
    card: '주차 후보 없음',
    detail: '반경 300m 안에서 공영주차장 후보를 찾지 못했습니다. 민영·건물 주차장 정보는 없습니다.',
  },
  'NOT_COLLECTED|PARKING_NOT_ROUTABLE': {
    card: '주차 미수집',
    detail: '이 장소는 좌표가 없어 주차장 후보를 찾지 않았습니다.',
  },
};

export const PARKING_LIST_NOTE =
  '좌표 기준 반경 300m 안에서 찾은 후보입니다. 좌표계가 확인되지 않아 실제 거리, 걸어서 갈 수 있는지, 이용 가능 여부를 보장하지 않습니다.';

export function parkingCopy(p: Pick<ParkingSummary, 'status' | 'reason' | 'candidate_count'>): Copy {
  const c = PARKING_COPY[`${p.status}|${p.reason}`];
  if (!c) return missingRule(p.status, p.reason);
  return { card: fill(c.card, { n: p.candidate_count }), detail: fill(c.detail, { n: p.candidate_count }) };
}

/** 근거 펼침의 거리 문장. 숫자는 원천 값 그대로(반올림하지 않음). */
export function parkingDistanceText(distance: string, rank: number): string {
  return `좌표 간 직선 ${distance}m(좌표계 미확인) · 직선거리 ${rank}위(장소당 최대 3곳)`;
}

// ─────────────── 운영시간(3.5) ───────────────
export const HOURS_COPY: Record<string, { card: string; detail: string }> = {
  'NOT_COLLECTED|HOURS_NO_SOURCE_FIELD': {
    card: '운영시간 미수집',
    detail: '운영시간 미수집 · 원천 자료에 운영시간 항목이 없습니다.',
  },
  'INDETERMINATE|HOURS_SOURCE_UNIFORM_UNVERIFIED': {
    card: '운영시간 확인 전',
    detail: '운영시간이 {raw}로 기록되어 있습니다. 모든 공영주차장이 같은 값이라 실제 운영시간인지 확인하지 않았습니다.',
  },
};

export function hoursCopy(h: { status: Status; reason: string }, raw = ''): Copy {
  const c = HOURS_COPY[`${h.status}|${h.reason}`];
  if (!c) return missingRule(h.status, h.reason);
  return { card: c.card, detail: fill(c.detail, { raw }) };
}

/** 표시 기준 페이지와 단위 시험이 함께 쓰는 문구 목록(문구를 두 번 쓰지 않는다). */
export function allStatusCopy(): { condition: string; key: string; status: Status; card: string; detail: string }[] {
  const out: { condition: string; key: string; status: Status; card: string; detail: string }[] = [];
  for (const [k, v] of Object.entries(PET_COPY)) out.push({ condition: 'PET_ACCOMPANY', key: k, status: k.split('|')[0] as Status, ...v });
  for (const [k, v] of Object.entries(ACC_SUMMARY_COPY)) out.push({ condition: 'ACCESSIBILITY', key: k, status: k.split('|')[0] as Status, ...v });
  for (const [k, v] of Object.entries(PARKING_COPY)) out.push({ condition: 'PUBLIC_PARKING_WITHIN_300M', key: k, status: k.split('|')[0] as Status, ...v });
  for (const [k, v] of Object.entries(HOURS_COPY)) out.push({ condition: 'OPERATING_HOURS', key: k, status: k.split('|')[0] as Status, ...v });
  return out;
}
