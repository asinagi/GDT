// 핸드오프 3.6 승격 금지 확인과, 실제 화면 데이터의 모든 상태·사유 조합에 표시 규칙이 있는지.
import { describe, expect, it } from 'vitest';
import {
  ACC_FIXED_NOTE, PARKING_COPY, PARKING_LIST_NOTE, accCopy, allStatusCopy, hoursCopy, parkingCopy, petCopy,
} from '../../src/domain/conditions';
import { petOk } from '../../src/domain/filters';
import { RESOLUTION_LABEL } from '../../src/domain/labels';
import type { PlaceSummary } from '../../src/data/types';
import { fullIndex, sampleDetail } from './data';

// 판정어로 쓰지 않은 허용 구절: 상태 이름 "판정 불가", 분류하지 않았다는 메타 문장, 근접 주차 면책 문장, 원문 자리표시.
const ALLOWED = ['판정 불가', '가능·불가로 분류하지 않았습니다', '실제 거리, 걸어서 갈 수 있는지, 이용 가능 여부를 보장하지 않습니다', '{raw}', '“', '”'];
const strip = (s: string) => ALLOWED.reduce((t, a) => t.split(a).join(''), s);

describe('승격 금지(핸드오프 3.6)', () => {
  it('판정 불가·정보 없음·미수집 문구에 "가능·충족·불가·있음"이 없다(원문 인용 밖)', () => {
    const bad = allStatusCopy()
      .filter((c) => c.status === 'INDETERMINATE' || c.status === 'NO_INFORMATION' || c.status === 'NOT_COLLECTED')
      .flatMap((c) => [c.card, c.detail].map((t) => ({ key: `${c.condition} ${c.key}`, t: strip(t) })))
      .filter(({ t }) => /가능|충족|불가|있음/.test(t));
    expect(bad).toEqual([]);
  });
  it('일부 구역(PARTIAL_AREAS)은 "전 구역만"을 통과하지 않는다', () => {
    const partial = { cond: { PET_ACCOMPANY: { status: 'MET', qualifier: 'PARTIAL_AREAS', reason: 'PET_EXPLICIT_ALLOWED' } } } as unknown as PlaceSummary;
    expect(petOk(partial, '')).toBe(true);
    expect(petOk(partial, 'all')).toBe(false);
  });
  it('근접 주차 문구에 "도보·n분·가까운·이용 가능"이 없다(면책 문장 밖)', () => {
    const texts = [...Object.values(PARKING_COPY).flatMap((c) => [c.card, c.detail]), PARKING_LIST_NOTE].map(strip);
    for (const t of texts) {
      expect(t).not.toMatch(/도보|가까운|이용 가능|\d+\s*분/);
    }
  });
  it('기본 판정의 근거 문구는 "관측 없음 · 기본 규칙"', () => {
    expect(RESOLUTION_LABEL.NO_OBSERVATION).toBe('관측 없음 · 기본 규칙');
    const kyung = sampleDetail('P-tourapi-2605528');
    const hours = kyung.conditions.find((c) => c.condition === 'OPERATING_HOURS');
    expect(hours?.derived).toBe('default');
    expect(RESOLUTION_LABEL[hours!.resolution_rule]).toBe('관측 없음 · 기본 규칙');
  });
  it('무장애 고정 문장은 판정이 아님을 밝힌다', () => {
    expect(ACC_FIXED_NOTE).toBe('원문은 시설 안내를 옮긴 것이며, 조건 충족을 판정한 것이 아닙니다.');
  });
});

describe('실제 데이터의 모든 조합에 표시 규칙이 있다', () => {
  it('6,481곳 목록 요약의 반려동물·무장애·주차·운영시간', () => {
    const missing = new Set<string>();
    for (const p of fullIndex().places) {
      const c = p.cond;
      if (c.PET_ACCOMPANY && petCopy(c.PET_ACCOMPANY).missing) missing.add(`pet ${c.PET_ACCOMPANY.status}/${c.PET_ACCOMPANY.reason}`);
      if (c.ACCESSIBILITY && accCopy(c.ACCESSIBILITY).missing) missing.add(`acc ${c.ACCESSIBILITY.summary}/${c.ACCESSIBILITY.reason}`);
      if (c.PUBLIC_PARKING_WITHIN_300M && parkingCopy(c.PUBLIC_PARKING_WITHIN_300M).missing) missing.add(`park ${c.PUBLIC_PARKING_WITHIN_300M.status}`);
      if (hoursCopy(c.OPERATING_HOURS).missing) missing.add(`hours ${c.OPERATING_HOURS.status}/${c.OPERATING_HOURS.reason}`);
    }
    expect([...missing]).toEqual([]);
  });
  it('발렌타인: 원천 표기 "N"을 "불가"로 바꾸지 않는다', () => {
    const v = sampleDetail('P-foodservice-1989001002173857');
    const pet = v.conditions.find((c) => c.condition === 'PET_ACCOMPANY')!;
    const raw = pet.observations?.[0].raw_value ?? '';
    const copy = petCopy({ status: pet.status, reason: pet.reason, qualifier: pet.qualifier ?? '' }, raw);
    expect(raw).toBe('N');
    expect(copy.card).toBe('반려동물 판정 불가');
    expect(copy.detail).toContain('“N”');
    expect(strip(copy.detail)).not.toMatch(/불가|가능/);
  });
});
