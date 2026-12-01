// 장소 찾기의 기존 지도(MapView) 위에 코스 경로를 겹쳐 그린다.
// 고른 경로: 흰 테두리 + 초록 선(#16a34a), 다른 경로: 흐린 회색, 경유지 순서 마커(1, 2, 3…).
// 기존 지도 코드는 바꾸지 않고, MapView가 onMapReady로 넘겨준 지도에 레이어·마커만 더한다.
import { useEffect, useRef } from 'react';
import type { GeoJSONSource, Map as MLMap, Marker as MLMarker } from 'maplibre-gl';
import type { ML } from '../map/MapView';
import type { CourseRoute } from './api';

export const ROUTE_GREEN = '#16a34a';
const SRC = 'course-routes';
const LAYERS = ['course-other', 'course-casing', 'course-selected'] as const;

export interface MapHandle {
  map: MLMap;
  lib: ML;
}

function ensureLayers(m: MLMap, onPickOther: (id: string) => void) {
  if (m.getSource(SRC)) return;
  m.addSource(SRC, { type: 'geojson', data: { type: 'FeatureCollection', features: [] } });
  m.addLayer({
    id: 'course-other', type: 'line', source: SRC, filter: ['==', ['get', 'selected'], false],
    layout: { 'line-join': 'round', 'line-cap': 'round' },
    paint: { 'line-color': '#64748b', 'line-opacity': 0.35, 'line-width': 3 },
  });
  m.addLayer({
    id: 'course-casing', type: 'line', source: SRC, filter: ['==', ['get', 'selected'], true],
    layout: { 'line-join': 'round', 'line-cap': 'round' },
    paint: { 'line-color': '#ffffff', 'line-width': 10 },
  });
  m.addLayer({
    id: 'course-selected', type: 'line', source: SRC, filter: ['==', ['get', 'selected'], true],
    layout: { 'line-join': 'round', 'line-cap': 'round' },
    paint: { 'line-color': ROUTE_GREEN, 'line-width': 6 },
  });
  m.on('click', 'course-other', (e) => {
    const id = e.features?.[0]?.properties?.id as string | undefined;
    if (id) onPickOther(id);
  });
  m.on('mouseenter', 'course-other', () => (m.getCanvas().style.cursor = 'pointer'));
  m.on('mouseleave', 'course-other', () => (m.getCanvas().style.cursor = ''));
}

function removeLayers(m: MLMap) {
  try {
    for (const id of LAYERS) if (m.getLayer(id)) m.removeLayer(id);
    if (m.getSource(SRC)) m.removeSource(SRC);
  } catch {
    /* 지도가 이미 없어졌다 */
  }
}

export function useCourseLayer(opts: {
  handle: MapHandle | null;
  routes: CourseRoute[];
  selectedId: string | null;
  hoveredStop: string | null;
  onSelectRoute: (id: string) => void;
  onHoverStop: (id: string | null) => void;
  /** 지도 순서 마커를 누르면 왼쪽에 기존 장소 상세 */
  onOpenPlace: (placeId: string) => void;
  /** 오른쪽 경로 패널 폭(화면 맞춤 때마다 잰다) */
  rightInset: () => number;
  reducedMotion: boolean;
}) {
  const latest = useRef(opts);
  latest.current = opts;
  const markers = useRef<{ id: string; m: MLMarker; el: HTMLElement }[]>([]);
  const fitted = useRef('');
  const { handle, routes, selectedId } = opts;

  // 겹침을 닫으면 레이어·마커를 지운다.
  useEffect(() => {
    if (!handle) return;
    ensureLayers(handle.map, (id) => latest.current.onSelectRoute(id));
    return () => {
      markers.current.forEach((x) => x.m.remove());
      markers.current = [];
      removeLayers(handle.map);
    };
  }, [handle]);

  useEffect(() => {
    if (!handle) return;
    const { map: m, lib: L } = handle;
    (m.getSource(SRC) as GeoJSONSource | undefined)?.setData({
      type: 'FeatureCollection',
      features: routes.map((r) => ({
        type: 'Feature',
        properties: { id: r.id, selected: r.id === selectedId },
        geometry: { type: 'LineString', coordinates: r.polyline },
      })),
    });
    markers.current.forEach((x) => x.m.remove());
    markers.current = [];
    const sel = routes.find((r) => r.id === selectedId);
    if (!sel) return;
    for (const s of sel.stops) {
      const el = document.createElement('button');
      el.type = 'button';
      el.className = `cmk${s.kind === 'food' ? ' cmk--food' : s.kind === 'festival' ? ' cmk--fest' : ''}`;
      el.textContent = String(s.order);
      el.setAttribute('aria-label', `${sel.label} ${s.order}번째 경유지 ${s.name}`);
      el.title = s.name;
      el.addEventListener('mouseenter', () => latest.current.onHoverStop(s.id));
      el.addEventListener('mouseleave', () => latest.current.onHoverStop(null));
      el.addEventListener('click', (e) => {
        e.stopPropagation();
        document.getElementById(`stop-${s.id}`)?.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
        if (s.place_id) latest.current.onOpenPlace(s.place_id);
      });
      markers.current.push({ id: s.id, el, m: new L.Marker({ element: el }).setLngLat([s.lng, s.lat]).addTo(m) });
    }
    // 경로를 바꾸거나 경유지가 달라졌을 때만 화면을 맞춘다(도로 선만 바뀌면 그대로).
    const key = `${sel.id}|${sel.stops.map((s) => s.id).join(',')}`;
    if (fitted.current === key) return;
    fitted.current = key;
    const pts = sel.stops.map((s) => [s.lng, s.lat] as [number, number]);
    const b = new L.LngLatBounds(pts[0], pts[0]);
    for (const p of [...pts, ...sel.polyline]) b.extend(p);
    m.fitBounds(b, {
      padding: { top: 56, bottom: 56, left: 56, right: latest.current.rightInset() + 40 },
      maxZoom: 16,
      duration: latest.current.reducedMotion ? 0 : 600,
    });
  }, [handle, routes, selectedId]);

  useEffect(() => {
    for (const x of markers.current) x.el.classList.toggle('is-hovered', x.id === opts.hoveredStop);
  }, [opts.hoveredStop]);
}
