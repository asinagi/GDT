// 공급자 중립 지도 래퍼(핸드오프 6.4·8장). MapLibre GL JS + 설정의 스타일 URL.
// - 목록이 먼저 그려지도록 MapLibre는 동적으로 불러온다. 지도를 못 불러와도 목록·필터는 그대로 쓴다.
// - 6,481점은 supercluster로 브라우저에서 묶고, 화면 안 묶음·장소만 HTML 버튼 마커로 그린다(초점 가능).
// - 고른 장소·동일 장소 후보·주차 후보는 묶지 않는다. 반경 300m 측지 원은 점선, 장소와 주차장을 잇는 선은 그리지 않는다.
// - 타일을 미리 받거나 한꺼번에 받지 않는다. 화면에 보이는 만큼만 지도 라이브러리가 요청한다.
import { useEffect, useRef, useState } from 'react';
import type { GeoJSONSource, Map as MLMap, Marker as MLMarker, StyleSpecification } from 'maplibre-gl';
import Supercluster from 'supercluster';
import { LocateFixed, Minus, Plus } from 'lucide-react';
import { CONFIG } from '../config';
import type { NearbyParking, PlaceSummary } from '../data/types';
import type { BBox } from '../domain/filters';
import { geodesicCircle, lngLat } from './geo';
import { candidateMarkerEl, clusterMarkerEl, placeMarkerEl } from './markers';

export type MapStatus = 'loading' | 'ready' | 'error';

export interface MapViewProps {
  places: PlaceSummary[];
  /** "먼저" 필터에 맞지 않아 흐리게 그릴 장소 */
  dimIds: Set<string> | null;
  selected: PlaceSummary | null;
  candidates: NearbyParking[];
  lookup: Map<string, PlaceSummary>;
  identityIds: string[];
  hoveredId: string | null;
  fitToken: string;
  readout: (p: PlaceSummary) => string;
  reducedMotion: boolean;
  onSelect: (id: string) => void;
  onHover: (id: string | null) => void;
  onUserMove: (bbox: BBox) => void;
  onStatus?: (s: MapStatus) => void;
  onBackgroundClick?: () => void;
  /** 휴대폰 미리보기 카드처럼 지도 아래를 가리는 높이 */
  bottomInset?: number;
  /** 지도가 준비되면 알려 준다(코스 추천 겹침 화면이 같은 지도에 경로 선을 그릴 때만 쓴다). */
  onMapReady?: (map: MLMap, lib: ML) => void;
}

export type ML = typeof import('maplibre-gl');
type PointProps = { id: string; match: number };

const RADIUS_SOURCE = 'jdt-radius';

export default function MapView(props: MapViewProps) {
  const box = useRef<HTMLDivElement>(null);
  const map = useRef<MLMap | null>(null);
  const lib = useRef<ML | null>(null);
  const markers = useRef(new Map<string, { m: MLMarker; el: HTMLElement }>());
  const pinned = useRef(new Map<string, { m: MLMarker; el: HTMLElement }>());
  const index = useRef<Supercluster<PointProps> | null>(null);
  const latest = useRef(props);
  latest.current = props;
  const lastFit = useRef<string | null>(null);
  const [status, setStatus] = useState<MapStatus>('loading');
  const [attempt, setAttempt] = useState(0);
  const [locError, setLocError] = useState('');

  const report = (s: MapStatus) => {
    setStatus(s);
    latest.current.onStatus?.(s);
  };

  // 지도 만들기
  useEffect(() => {
    let alive = true;
    let timer = 0;
    report('loading');
    (async () => {
      let maplibre: ML;
      try {
        // MapLibre 6은 번들된 청크 옆에서 워커를 찾는다. 워커 파일(의존성 없음)을 자산으로 내보내고 주소를 알려 준다.
        const [lib, worker] = await Promise.all([
          import('maplibre-gl'),
          import('maplibre-gl/dist/maplibre-gl-worker.mjs?url'),
          import('maplibre-gl/dist/maplibre-gl.css'),
        ]);
        maplibre = lib;
        maplibre.setWorkerUrl(worker.default);
      } catch {
        if (alive) report('error');
        return;
      }
      if (!alive || !box.current) return;
      lib.current = maplibre;
      const m = new maplibre.Map({
        container: box.current,
        style: CONFIG.map.styleUrl,
        center: CONFIG.map.center,
        zoom: CONFIG.map.zoom,
        minZoom: CONFIG.map.minZoom,
        maxZoom: CONFIG.map.maxZoom,
        attributionControl: { compact: true },
        localIdeographFontFamily: "'IBM Plex Sans KR', 'Malgun Gothic', 'Apple SD Gothic Neo', sans-serif",
        fadeDuration: latest.current.reducedMotion ? 0 : 200,
        dragRotate: false,
        pitchWithRotate: false,
        touchPitch: false,
      });
      m.touchZoomRotate.disableRotation();
      map.current = m;
      let loaded = false;
      timer = window.setTimeout(() => {
        if (!loaded && alive) report('error');
      }, CONFIG.map.loadTimeoutMs);
      m.on('error', () => {
        // 스타일을 받기 전 오류만 실패로 본다. 타일 몇 장 실패는 지도 라이브러리가 다시 시도한다.
        if (!loaded && alive) report('error');
      });
      m.on('load', () => {
        if (!alive) return;
        loaded = true;
        window.clearTimeout(timer);
        localize(m);
        m.addSource(RADIUS_SOURCE, { type: 'geojson', data: { type: 'FeatureCollection', features: [] } });
        m.addLayer({
          id: 'jdt-radius-line',
          type: 'line',
          source: RADIUS_SOURCE,
          paint: { 'line-color': 'rgba(31,48,56,0.4)', 'line-width': 1.5, 'line-dasharray': [2, 2] },
        });
        report('ready');
        latest.current.onMapReady?.(m, maplibre);
        rebuild();
        lastFit.current = latest.current.fitToken;
        // 처음 열 때 고른 장소가 있으면 그 장소로, 없으면 결과 전체로 맞춘다.
        if (latest.current.selected?.location) syncSelection(false);
        else fit(true);
      });
      m.on('moveend', (e) => {
        refresh();
        if ((e as { originalEvent?: Event }).originalEvent) {
          const b = m.getBounds();
          latest.current.onUserMove([b.getWest(), b.getSouth(), b.getEast(), b.getNorth()]);
        }
      });
      m.on('click', (e) => {
        const t = (e.originalEvent?.target as HTMLElement | null) ?? null;
        if (t && t.closest('.pmk, .pcl, .pmk-cand')) return;
        latest.current.onBackgroundClick?.();
      });
    })();
    return () => {
      alive = false;
      window.clearTimeout(timer);
      markers.current.forEach((x) => x.m.remove());
      markers.current.clear();
      pinned.current.forEach((x) => x.m.remove());
      pinned.current.clear();
      map.current?.remove();
      map.current = null;
    };
  }, [attempt]);

  /** 지도 레이블을 한국어로, 공급자 관심 지점(POI)은 숨긴다(핸드오프 8장). */
  function localize(m: MLMap) {
    const style = m.getStyle() as StyleSpecification;
    for (const layer of style.layers ?? []) {
      if (layer.type !== 'symbol') continue;
      const src = (layer as { 'source-layer'?: string })['source-layer'];
      if (src === 'poi') {
        m.setLayoutProperty(layer.id, 'visibility', 'none');
        continue;
      }
      const tf = layer.layout?.['text-field'];
      if (tf !== undefined && JSON.stringify(tf).includes('"name')) {
        m.setLayoutProperty(layer.id, 'text-field', CONFIG.map.labelField as never);
      }
    }
  }

  function pinnedIds(): Set<string> {
    const p = latest.current;
    const ids = new Set<string>(p.identityIds);
    if (p.selected) ids.add(p.selected.place_id);
    for (const c of p.candidates) ids.add(c.parking_place_id);
    return ids;
  }

  /** 묶음 색인을 다시 만든다(고른 장소·후보는 빼고 따로 그린다). */
  function rebuild() {
    const p = latest.current;
    const skip = pinnedIds();
    const pts = p.places
      .filter((x) => x.location && !skip.has(x.place_id))
      .map((x) => ({
        type: 'Feature' as const,
        geometry: { type: 'Point' as const, coordinates: lngLat(x)! },
        properties: { id: x.place_id, match: p.dimIds && p.dimIds.has(x.place_id) ? 0 : 1 },
      }));
    const sc = new Supercluster<PointProps>({
      radius: CONFIG.map.clusterRadius,
      maxZoom: CONFIG.map.clusterMaxZoom,
      map: (props) => ({ id: props.id, match: props.match }),
      reduce: (acc, props) => {
        acc.match = (acc.match ?? 0) + props.match;
      },
    });
    sc.load(pts);
    index.current = sc;
    refresh();
    syncPinned();
  }

  /** 화면 안 묶음·장소 마커를 맞춘다. */
  function refresh() {
    const m = map.current;
    const L = lib.current;
    const sc = index.current;
    if (!m || !L || !sc) return;
    const p = latest.current;
    const b = m.getBounds();
    const feats = sc.getClusters([b.getWest(), b.getSouth(), b.getEast(), b.getNorth()], Math.floor(m.getZoom()));
    const want = new Set<string>();
    const dimActive = !!p.dimIds;
    for (const f of feats) {
      const [lng, lat] = f.geometry.coordinates as [number, number];
      const props = f.properties as PointProps & { cluster?: boolean; cluster_id?: number; point_count?: number };
      if (props.cluster) {
        const key = `c${props.cluster_id}`;
        want.add(key);
        if (!markers.current.has(key)) {
          const el = clusterMarkerEl(props.point_count ?? 0, dimActive && (props.match ?? 0) === 0);
          el.addEventListener('click', () => {
            const z = sc.getClusterExpansionZoom(props.cluster_id!);
            m.easeTo({ center: [lng, lat], zoom: Math.min(z, CONFIG.map.maxZoom), duration: latest.current.reducedMotion ? 0 : 500 });
          });
          markers.current.set(key, { m: new L.Marker({ element: el }).setLngLat([lng, lat]).addTo(m), el });
        }
      } else {
        const key = `p${props.id}`;
        want.add(key);
        if (!markers.current.has(key)) {
          const place = p.lookup.get(props.id);
          if (!place) continue;
          const el = placeMarkerEl(place, p.readout(place));
          wirePlace(el, place.place_id);
          markers.current.set(key, { m: new L.Marker({ element: el }).setLngLat([lng, lat]).addTo(m), el });
        }
        const rec = markers.current.get(key)!;
        rec.el.classList.toggle('is-dim', dimActive && props.match === 0);
        rec.el.classList.toggle('is-hovered', p.hoveredId === props.id);
      }
    }
    for (const [key, rec] of markers.current) {
      if (!want.has(key)) {
        rec.m.remove();
        markers.current.delete(key);
      }
    }
  }

  function wirePlace(el: HTMLElement, id: string) {
    el.addEventListener('click', (e) => {
      e.stopPropagation();
      latest.current.onSelect(id);
    });
    el.addEventListener('mouseenter', () => latest.current.onHover(id));
    el.addEventListener('mouseleave', () => latest.current.onHover(null));
    el.addEventListener('focus', () => latest.current.onHover(id));
    el.addEventListener('blur', () => latest.current.onHover(null));
  }

  /** 고른 장소·동일 장소 후보·주차 후보 마커와 300m 점선 원. */
  function syncPinned() {
    const m = map.current;
    const L = lib.current;
    if (!m || !L) return;
    const p = latest.current;
    const want = new Map<string, () => HTMLElement>();
    const where = new Map<string, [number, number]>();
    if (p.selected?.location) {
      const sel = p.selected;
      want.set(`s${sel.place_id}`, () => {
        const el = placeMarkerEl(sel, p.readout(sel));
        el.classList.add('is-selected');
        wirePlace(el, sel.place_id);
        return el;
      });
      where.set(`s${sel.place_id}`, lngLat(sel)!);
    }
    for (const id of p.identityIds) {
      const o = p.lookup.get(id);
      if (!o?.location) continue;
      want.set(`i${id}`, () => {
        const el = placeMarkerEl(o, p.readout(o));
        el.classList.add('is-identity');
        wirePlace(el, id);
        return el;
      });
      where.set(`i${id}`, lngLat(o)!);
    }
    for (const c of p.candidates) {
      const o = p.lookup.get(c.parking_place_id);
      if (!o?.location) continue; // 표본 밖 주차장은 목록에서 "불러오지 못했습니다"로 알린다
      want.set(`k${c.parking_place_id}`, () => {
        const el = candidateMarkerEl(c.rank, o.name, `좌표 간 직선 ${c.distance_m}m(좌표계 미확인)`);
        el.addEventListener('click', (e) => {
          e.stopPropagation();
          latest.current.onSelect(c.parking_place_id);
        });
        return el;
      });
      where.set(`k${c.parking_place_id}`, lngLat(o)!);
    }
    for (const [key, rec] of pinned.current) {
      if (!want.has(key)) {
        rec.m.remove();
        pinned.current.delete(key);
      }
    }
    for (const [key, make] of want) {
      if (!pinned.current.has(key)) {
        const el = make();
        const mk = new L.Marker({ element: el }).setLngLat(where.get(key)!).addTo(m);
        pinned.current.set(key, { m: mk, el });
      }
    }
    const src = m.getSource(RADIUS_SOURCE) as GeoJSONSource | undefined;
    const sel = p.selected;
    const ring = sel?.location && p.candidates.length > 0 ? geodesicCircle(...lngLat(sel)!, 300) : null;
    src?.setData({
      type: 'FeatureCollection',
      features: ring ? [{ type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: ring } }] : [],
    });
  }

  /** 결과 전체가 보이게 맞춘다(좌표 없는 장소는 뺀다). */
  function fit(initial = false) {
    const m = map.current;
    const L = lib.current;
    if (!m || !L) return;
    const pts = latest.current.places.map(lngLat).filter((x): x is [number, number] => !!x);
    if (!pts.length) return;
    const b = new L.LngLatBounds(pts[0], pts[0]);
    for (const pt of pts) b.extend(pt);
    m.fitBounds(b, {
      padding: { top: 48, right: 64, bottom: 48 + (latest.current.bottomInset ?? 0), left: 48 },
      maxZoom: 15,
      duration: initial || latest.current.reducedMotion ? 0 : 600,
    });
  }

  /** 고른 장소가 가리거나 화면 밖이면 보이는 자리로 옮긴다. 이미 보이면 움직이지 않는다(블루프린트 7.5).
   * 근처 공영주차장 후보가 있으면 300m 원 전체가 보이게 맞춘다(확대 15에서는 51.6m 떨어진 P1이 선택 마커에 가린다). */
  function syncSelection(animate = true) {
    const m = map.current;
    const L = lib.current;
    const sel = latest.current.selected;
    if (!m || !L || !sel?.location) return;
    const pt = lngLat(sel)!;
    const proj = m.project(pt);
    const c = m.getContainer();
    const margin = 40;
    const inset = latest.current.bottomInset ?? 0;
    if (latest.current.candidates.length > 0) {
      const ring = geodesicCircle(pt[0], pt[1], 330, 32);
      const inView = ring.every((q) => {
        const pp = m.project(q);
        return pp.x > 0 && pp.y > 0 && pp.x < c.clientWidth && pp.y < c.clientHeight - inset;
      });
      if (inView && m.getZoom() >= CONFIG.map.selectZoom) return;
      const b = new L.LngLatBounds(ring[0], ring[0]);
      for (const q of ring) b.extend(q);
      m.fitBounds(b, { padding: { top: 32, bottom: 32 + inset, left: 32, right: 72 }, maxZoom: 17.5, duration: animate && !latest.current.reducedMotion ? 600 : 0 });
      return;
    }
    const visible = proj.x > margin && proj.y > margin && proj.x < c.clientWidth - margin && proj.y < c.clientHeight - margin - inset;
    if (visible && m.getZoom() >= CONFIG.map.selectMinZoom) return;
    m.easeTo({
      center: pt,
      zoom: m.getZoom() < CONFIG.map.selectMinZoom ? CONFIG.map.selectZoom : m.getZoom(),
      duration: animate && !latest.current.reducedMotion ? 600 : 0,
      offset: [0, -inset / 2],
    });
  }

  useEffect(() => {
    if (status === 'ready') rebuild();
  }, [props.places, props.dimIds, props.selected?.place_id, props.candidates, props.identityIds, status]);

  useEffect(() => {
    // 필터·검색이 실제로 바뀌었을 때만 결과 전체로 다시 맞춘다(지도를 움직일 때마다 목록이 바뀌지 않게, 7.4).
    if (status !== 'ready' || lastFit.current === props.fitToken) return;
    lastFit.current = props.fitToken;
    fit(false);
  }, [props.fitToken, status]);

  useEffect(() => {
    if (status === 'ready') syncSelection(true);
  }, [props.selected?.place_id, props.candidates.length, status]);

  useEffect(() => {
    for (const [key, rec] of markers.current) {
      if (key.startsWith('p')) rec.el.classList.toggle('is-hovered', key.slice(1) === props.hoveredId);
    }
  }, [props.hoveredId]);

  useEffect(() => {
    map.current?.resize();
  });

  const zoom = (d: number) => map.current?.easeTo({ zoom: (map.current?.getZoom() ?? 10) + d, duration: props.reducedMotion ? 0 : 300 });
  const locate = () => {
    setLocError('');
    if (!navigator.geolocation) {
      setLocError('이 브라우저는 현재 위치를 지원하지 않습니다.');
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => map.current?.easeTo({ center: [pos.coords.longitude, pos.coords.latitude], zoom: 15, duration: props.reducedMotion ? 0 : 600 }),
      () => setLocError('현재 위치를 받지 못했습니다.'),
      { enableHighAccuracy: false, timeout: 10000 },
    );
  };

  return (
    <div className="mapview" data-map-status={status}>
      <div ref={box} className="mapview__canvas" role="region" aria-label="장소 지도. 목록과 같은 장소를 보여 줍니다." />
      {status === 'ready' && (
        <div className="mapview__controls" role="group" aria-label="지도 조작">
          <button type="button" className="mapctl" onClick={() => zoom(1)} aria-label="확대">
            <Plus size={20} aria-hidden />
          </button>
          <button type="button" className="mapctl" onClick={() => zoom(-1)} aria-label="축소">
            <Minus size={20} aria-hidden />
          </button>
          <button type="button" className="mapctl" onClick={locate} aria-label="현재 위치로 이동">
            <LocateFixed size={20} aria-hidden />
          </button>
        </div>
      )}
      {locError && (
        <p className="mapview__toast" role="status">
          {locError}
        </p>
      )}
      {status === 'loading' && <p className="mapview__state">지도를 불러오는 중입니다.</p>}
      {status === 'error' && (
        <div className="mapview__state mapview__state--error" role="alert">
          <p>지도를 불러오지 못했습니다. 목록은 그대로 쓸 수 있습니다.</p>
          <button type="button" className="btn btn--outline" onClick={() => setAttempt((a) => a + 1)}>
            다시 시도
          </button>
        </div>
      )}
    </div>
  );
}
