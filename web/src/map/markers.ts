// 지도 마커 DOM(핸드오프 6.4). 버튼이라 키보드 초점을 받고, aria-label은 장소 카드의 낭독 문장과 같다.
import { createElement, Bed, Footprints, Landmark, Library, Route, ShoppingBag, Ticket, Utensils, type IconNode } from 'lucide';
import type { PlaceSummary } from '../data/types';

const CONCEPT_ICON: Record<string, IconNode> = {
  'JDT:tourist_attraction': Landmark,
  'JDT:leisure_sports': Footprints,
  'JDT:cultural_facility': Library,
  'JDT:event': Ticket,
  'JDT:travel_course': Route,
  'JDT:accommodation': Bed,
  'JDT:shopping': ShoppingBag,
  'JDT:food': Utensils,
  'JDT:cafe_or_snack': Utensils,
  'JDT:bakery': Utensils,
};

function icon(concept: string): SVGElement {
  const el = createElement(CONCEPT_ICON[concept] ?? Landmark);
  el.setAttribute('width', '16');
  el.setAttribute('height', '16');
  el.setAttribute('aria-hidden', 'true');
  el.setAttribute('focusable', 'false');
  return el;
}

export function placeMarkerEl(p: PlaceSummary, label: string): HTMLButtonElement {
  const el = document.createElement('button');
  el.type = 'button';
  const parking = p.anchor_source === 'parking';
  el.className = [
    'pmk',
    parking ? 'pmk--parking' : `pmk--${p.category.group}`,
    p.location?.crs === 'declared_wgs84' ? 'pmk--solid' : 'pmk--dashed',
  ].join(' ');
  el.setAttribute('aria-label', label);
  el.dataset.placeId = p.place_id;
  const face = document.createElement('span');
  face.className = 'pmk__face';
  if (parking) {
    face.textContent = 'P';
  } else {
    face.append(icon(p.category.concept));
  }
  const tip = document.createElement('span');
  tip.className = 'pmk__tip';
  tip.setAttribute('aria-hidden', 'true');
  tip.textContent = p.name;
  el.append(face, tip);
  return el;
}

export function clusterMarkerEl(count: number, dim: boolean): HTMLButtonElement {
  const el = document.createElement('button');
  el.type = 'button';
  el.className = `pcl${count >= 1000 ? ' pcl--xl' : count >= 100 ? ' pcl--lg' : ''}${dim ? ' is-dim' : ''}`;
  el.setAttribute('aria-label', `장소 ${count.toLocaleString('ko-KR')}곳 묶음. 누르면 확대합니다.`);
  // 숫자는 화면에 쓰지 않는다(지도가 숫자로 어수선해 보여 코스 추천 작업 때 뺐다). 묶음 크기는 점 크기로만, 장소 수는 낭독 문장에 남긴다.
  el.textContent = '';
  return el;
}

export function candidateMarkerEl(rank: number, name: string, distanceNote: string): HTMLButtonElement {
  const el = document.createElement('button');
  el.type = 'button';
  el.className = 'pmk-cand';
  el.setAttribute('aria-label', `근처 공영주차장 후보 ${rank}: ${name}. ${distanceNote}`);
  el.textContent = `P${rank}`;
  return el;
}
