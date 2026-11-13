// 핸드오프 7.2 표본 필터 결과표. 표본 16곳(XML·JSON-LD 표본과 같은 장소)에 화면 필터를 적용한 기대값이다.
import { describe, expect, it } from 'vitest';
import {
  AREA_UNKNOWN, DEFAULT_STATE, applyFilters, computeFacets, parseState, serializeState, suggestRelaxation, type FilterState,
} from '../../src/domain/filters';
import { normalizeQuery, suggest } from '../../src/domain/search';
import { sampleIndex, sampleMeta } from './data';

const places = sampleIndex().places;
const meta = sampleMeta();
const accFields = meta.acc_groups.flatMap((g) => g.items.map((i) => i.field));
const run = (patch: Partial<FilterState>) => applyFilters(places, { ...DEFAULT_STATE, cat: [], area: [], accItems: [], ...patch });
const names = (patch: Partial<FilterState>) => run(patch).results.map((p) => p.name);

describe('표본 필터 결과(핸드오프 7.2)', () => {
  it('필터 없음 16곳, 지도 마커 15곳(충남옥 제외)', () => {
    const r = run({});
    expect(r.results).toHaveLength(16);
    expect(r.results.filter((p) => p.location)).toHaveLength(15);
    expect(r.noLocation.map((p) => p.name)).toEqual(['충남옥']);
  });
  it('유형 관광지 5', () => {
    expect(names({ type: 'tour' }).sort()).toEqual(
      ['경암동 철길마을', '금강습지생태공원', '금강호 관광지', '동국사(군산)', '[군산 구불길] 구불1길 비단강길'].sort(),
    );
  });
  it('유형 음식점 8, 식품접객업 제외 3', () => {
    expect(run({ type: 'food' }).results).toHaveLength(8);
    expect(names({ type: 'food', fs: false }).sort()).toEqual(['등대로', '새만금횟집', '해송'].sort());
  });
  it('유형 주차장 3', () => expect(run({ type: 'parking' }).results).toHaveLength(3));
  it('지역 동 미확인만 7', () => expect(run({ area: [AREA_UNKNOWN] }).results).toHaveLength(7));
  it('반려동물 동반 가능만 2, 주차장 3곳 적용 대상 제외 안내', () => {
    const r = run({ pet: 'only' });
    expect(r.results.map((p) => p.name).sort()).toEqual(['경암동 철길마을', '금강습지생태공원']);
    expect(r.excludedParking).toBe(3);
  });
  it('반려동물 전 구역만 1(일부 구역은 통과하지 않음)', () => {
    expect(names({ pet: 'only', petScope: 'all' })).toEqual(['경암동 철길마을']);
  });
  it('무장애 원문 있는 곳만 4, 항목 접근로 4·화장실 2·엘리베이터 1', () => {
    expect(names({ acc: 'only' }).sort()).toEqual(['경암동 철길마을', '금강습지생태공원', '금강호 관광지', '새만금횟집'].sort());
    expect(run({ acc: 'only', accItems: ['route'] }).results).toHaveLength(4);
    expect(names({ acc: 'only', accItems: ['restroom'] }).sort()).toEqual(['경암동 철길마을', '금강호 관광지']);
    expect(run({ acc: 'only', accItems: ['elevator'] }).results.map((p) => p.place_id)).toEqual(['P-tourapi-2568786']);
  });
  it('주차 후보 있는 곳만 5', () => {
    expect(run({ parking: 'only' }).results.map((p) => p.place_id).sort()).toEqual(
      ['P-foodservice-1989001002173857', 'P-foodservice-1999001002176924', 'P-foodservice-2008001002180707', 'P-tourapi-129509', 'P-tourapi-2569129'].sort(),
    );
  });
  it('반려동물 동반 가능만 + 무장애 원문 있는 곳만 2', () => {
    expect(names({ pet: 'only', acc: 'only' }).sort()).toEqual(['경암동 철길마을', '금강습지생태공원']);
  });
  it('위 + 주차 후보 있는 곳만 0 → 완화 제안: 주차를 먼저로 바꾸면 2곳', () => {
    const s = { ...DEFAULT_STATE, cat: [], area: [], accItems: [], pet: 'only', acc: 'only', parking: 'only' } as FilterState;
    expect(applyFilters(places, s).results).toHaveLength(0);
    const r = suggestRelaxation(places, s);
    expect(r?.kind).toBe('to_first');
    expect(r?.key).toBe('parking');
    expect(r?.count).toBe(2);
    expect(r?.text).toContain('주차를 ‘공영주차장 후보 있는 곳 먼저’로 바꾸면');
  });
  it('반려동물 먼저(거르지 않음) 16: 동반 가능 2곳이 맨 앞, 주차장 3곳이 맨 뒤', () => {
    const r = run({ pet: 'first' }).results;
    expect(r).toHaveLength(16);
    expect(r.slice(0, 2).map((p) => p.name).sort()).toEqual(['경암동 철길마을', '금강습지생태공원']);
    expect(r.slice(-3).every((p) => p.anchor_source === 'parking')).toBe(true);
  });
});

describe('정렬·검색·URL', () => {
  it('이름순은 문장부호를 무시한다([군산 구불길]이 맨 앞에 오지 않음)', () => {
    const r = names({ sort: 'name' });
    expect(r[0]).not.toBe('[군산 구불길] 구불1길 비단강길');
    expect(r.indexOf('[군산 구불길] 구불1길 비단강길')).toBeGreaterThan(r.indexOf('경암동 철길마을'));
  });
  it('기본순: 관광정보 → 식품접객업 → 주차장', () => {
    const order = run({}).results.map((p) => p.anchor_source);
    expect(order.indexOf('foodservice')).toBeGreaterThan(order.lastIndexOf('tourapi'));
    expect(order.indexOf('parking')).toBeGreaterThan(order.lastIndexOf('foodservice'));
  });
  it('이름이 같은 다른 장소(해송 TourAPI·식품접객업)는 둘 다 나온다', () => {
    const s = suggest(places, '해송');
    expect(s.map((x) => x.place.anchor_source).sort()).toEqual(['foodservice', 'tourapi']);
  });
  it('검색 비교 키: NFC·공백 제거·소문자', () => {
    expect(normalizeQuery(' C&Y  Company ')).toBe('c&ycompany');
    expect(suggest(places, 'c&y company').map((x) => x.place.name)).toEqual(['씨앤와이컴퍼니(C&Y COMPANY)']);
    expect(names({ q: '철길' })).toEqual(['경암동 철길마을']);
  });
  it('URL 파라미터 왕복(핸드오프 4.4)', () => {
    const q = 'type=food&fs=0&area=52130136,unknown&area_unknown=0&pet=only&pet_scope=all&acc=first&acc_items=route,exit&parking=only&sort=name&view=list';
    const s = parseState(new URLSearchParams(q));
    expect(s).toMatchObject({ type: 'food', fs: false, area: ['52130136', 'unknown'], areaUnknown: false, pet: 'only', petScope: 'all', acc: 'first', accItems: ['route', 'exit'], parking: 'only', sort: 'name', view: 'list' });
    expect(serializeState(s).toString()).toBe(new URLSearchParams(q).toString());
    expect(serializeState(DEFAULT_STATE).toString()).toBe('');
  });
});

describe('선택지 건수(핸드오프 4.3)', () => {
  it('표본: 반려동물 동반 가능 2·전 구역 1, 무장애 항목 접근로 4·화장실 2·엘리베이터 1, 주차 후보 5', () => {
    const f = computeFacets(places, { ...DEFAULT_STATE, cat: [], area: [], accItems: [] }, accFields);
    expect(f.type).toEqual({ all: 16, tour: 5, food: 8, parking: 3 });
    expect(f.pet).toEqual({ any: 16, only: 2, onlyAll: 1 });
    expect(f.acc.only).toBe(4);
    expect([f.acc.items.route, f.acc.items.restroom, f.acc.items.elevator]).toEqual([4, 2, 1]);
    expect(f.parking.only).toBe(5);
    expect(f.area[AREA_UNKNOWN]).toBe(7);
  });
  it('다른 필터를 적용한 상태에서 센다: 반려동물 동반 가능만일 때 무장애 원문 있는 곳 2', () => {
    const f = computeFacets(places, { ...DEFAULT_STATE, cat: [], area: [], accItems: [], pet: 'only' }, accFields);
    expect(f.acc.only).toBe(2);
    expect(f.type.parking).toBe(0);
  });
});
