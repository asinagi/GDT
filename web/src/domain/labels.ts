// 화면 말(블루프린트 10.2 용어집, 8.3~8.5).
import type { AnchorSource, Area, SourceCode } from '../data/types';

export const SOURCE_LABEL: Record<SourceCode, string> = {
  tourapi: '관광정보',
  accessibility: '무장애',
  pettour: '반려동물',
  foodservice: '식품접객업',
  parking: '공영주차장',
};

export const SOURCE_LONG: Record<SourceCode, string> = {
  tourapi: '관광정보(한국관광공사 TourAPI)',
  accessibility: '무장애 여행 정보',
  pettour: '반려동물 동반여행 정보',
  foodservice: '식품접객업 인허가(식약처)',
  parking: '군산시 공영주차장',
};

export const SOURCE_ORDER: SourceCode[] = ['tourapi', 'accessibility', 'pettour', 'foodservice', 'parking'];
export const ANCHOR_RANK: Record<AnchorSource, number> = { tourapi: 0, foodservice: 1, parking: 2 };

export const CRS_LABEL: Record<string, string> = {
  declared_wgs84: '원천이 밝힌 좌표계(WGS84)',
  assumed_wgs84_unverified: '좌표계 가정(확인 전)',
  crs_unverified: '좌표계 미확인',
  '': '좌표 없음',
};

export const ADDR_TYPE_LABEL: Record<string, string> = {
  road: '도로명 주소',
  jibun: '지번 주소',
  admin_only: '행정구역까지만',
  sigungu_only: '시군구까지만',
  unknown: '종류 미상',
  missing: '주소 없음',
};

export const ADDR_VALIDATION_LABEL: Record<string, string> = {
  not_validated: '공식 주소 검증 전',
  validated: '공식 주소 검증됨',
  failed: '공식 주소 검증 실패',
};

export const LEVEL_LABEL: Record<string, string> = {
  ri: '리 수준',
  dong: '동 수준',
  eupmyeon: '읍·면 수준',
  sigungu: '시군구 수준만(동 미확인)',
  sido: '시도 수준만',
  '': '지역 코드 없음',
};

export const UNKNOWN_AREA = '군산시(동 미확인)';

/** 카드·제목의 지역 이름. 동이 없으면 "군산시(동 미확인)". */
export function areaText(area: Area): string {
  if (area.label) return area.label;
  return area.level === '' ? '지역 미확인' : UNKNOWN_AREA;
}

/** 주소 검색 버튼은 도로명·지번 주소일 때만(블루프린트 6.3). */
export function addressSearchable(type: string): boolean {
  return type === 'road' || type === 'jibun';
}

export const LINK_STATE_LABEL: Record<string, string> = {
  ANCHOR: '기준 원천',
  SHARED_CONTENT_ID: '같은 콘텐츠 ID로 연결(확정)',
  IDENTITY_CANDIDATE: '같은 장소일 수 있음 · 미검토',
  SPATIAL_NEARBY: '300m 안 후보 · 좌표계 미확인',
  NOT_EVALUATED: '대조하지 않음',
  NO_CANDIDATE: '기준을 넘는 후보 없음(다르다는 판정이 아님)',
  EVALUATED: '평가함',
  CANDIDATE_FOUND: '후보 있음',
};

export const RESOLUTION_LABEL: Record<string, string> = {
  NO_OBSERVATION: '관측 없음 · 기본 규칙',
  SINGLE_OBSERVATION: '관측 1개',
  AGREEING_OBSERVATIONS: '관측 여러 개 일치',
  MOST_RESTRICTIVE_QUALIFIER: '관측끼리 범위가 달라 가장 좁은 범위',
  CONFLICT_MET_VS_NOT_MET: '관측끼리 충돌',
  MOST_INFORMATIVE_NON_DECISIVE: '판정 관측 없음 · 정보가 가장 많은 상태',
};

export const LICENSE_TYPE_LABEL: Record<string, string> = {
  Type1: '공공누리 제1유형(출처표시)',
  Type3: '공공누리 제3유형(출처표시·변경금지)',
};

export function fmt(n: number): string {
  return n.toLocaleString('ko-KR');
}

/** "5,975곳"처럼 숫자와 단위를 붙여 쓴다. */
export function places(n: number): string {
  return `${fmt(n)}곳`;
}
