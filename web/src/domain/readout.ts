// 장소 카드·지도 마커의 화면 낭독 문장(핸드오프 6.3 PlaceCard, 6.4 PlaceMarker는 같은 문장).
import type { PlaceSummary } from '../data/types';
import { STATUS_NAME } from './conditions';
import { areaText } from './labels';

export function placeReadout(p: PlaceSummary): string {
  const parts = [`${p.name}, ${p.category.label}, ${areaText(p.area)}.`];
  const c = p.cond;
  if (c.PET_ACCOMPANY) {
    const q = c.PET_ACCOMPANY.status === 'MET' ? (c.PET_ACCOMPANY.qualifier === 'ALL_AREAS' ? ' 전 구역' : ' 일부 구역') : '';
    parts.push(`반려동물 ${STATUS_NAME[c.PET_ACCOMPANY.status]}${q}.`);
  }
  if (c.ACCESSIBILITY) {
    const n = c.ACCESSIBILITY.text_items.length;
    parts.push(`무장애 ${STATUS_NAME[c.ACCESSIBILITY.summary]}${n ? `, 원문 ${n}항목` : ''}.`);
  }
  const pk = c.PUBLIC_PARKING_WITHIN_300M;
  if (pk) {
    const tail = pk.status === 'NOT_COLLECTED' ? '좌표가 없어 찾지 않음' : pk.candidate_count ? `300m 안 후보 ${pk.candidate_count}곳` : '300m 안 후보 없음';
    parts.push(`주차 ${STATUS_NAME[pk.status]}, ${tail}.`);
  }
  if (p.anchor_source === 'parking') parts.push(`근접 후보로 연결된 장소 ${p.parking_of_count ?? 0}곳.`);
  if (!p.location) parts.push('지도 위치 없음.');
  return parts.join(' ');
}
