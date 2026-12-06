// 장소 찾기 /places와 장소 상세 /places/{place_id}(블루프린트 6.2·6.3·7장, 핸드오프 5.2·5.3).
// 같은 URL을 화면 폭에 따라 다르게 배치한다: 1024 이상은 목록 패널 + 지도(상세는 패널 자리), 그 아래는 상세 전체 화면.
import { Suspense, lazy, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useLocation, useNavigate, useParams, useSearchParams } from 'react-router';
import { ChevronLeft, List, Map as MapIcon, X } from 'lucide-react';
import { api } from '../data/client';
import { DESKTOP, PHONE, useMedia, useMeta, usePlaces, useReducedMotion, useResource } from '../data/hooks';
import type { Meta, PlaceDetail, PlaceSummary } from '../data/types';
import {
  activeFilterCount, applyFilters, clearFilters, computeFacets, firstScore, hasFirst, parseState, serializeState, suggestRelaxation,
  type BBox, type FilterState,
} from '../domain/filters';
import { fmt } from '../domain/labels';
import { placeReadout } from '../domain/readout';
import { Header, SampleBanner, SkipLinks } from '../components/AppShell';
import { ErrorState, LoadingState, NotFoundState } from '../components/Common';
import { PlaceDetailBody } from '../components/Detail';
import { ActiveFilterChips, FilterBar, FilterButton, FilterSheet, ScopeNotice, SortMenu, TypeSegment } from '../components/Filters';
import { PlaceList, PlaceStatusLines } from '../components/PlaceCard';
import type { MapStatus } from '../map/MapView';
import { parsePicks, serializePicks } from '../course/festival';
import { DEFAULT_START, DEFAULT_STOPS } from '../course/plan';
import type { MapHandle } from '../course/courseLayer';
import { preloadIntents, searchMode } from '../course/searchMode';
import { hiddenToday } from '../course/popupPref';

const MapView = lazy(() => import('../map/MapView'));
// 코스 추천 패널은 문장 검색을 할 때만 불러온다(기존 화면의 첫 로딩에 더하지 않는다).
const CoursePanel = lazy(() => import('../course/CoursePanel'));
// 군산 축제 팝업: 장소 찾기에 들어오면 뜬다(데스크톱, "오늘 하루 보지 않기"면 생략).
const FestivalEntry = lazy(() => import('../course/FestivalPopup'));

type NavState = { fromList?: boolean; back?: { id: string; name: string } } | null;

/** 한글 받침에 따라 과/와. */
function gwa(word: string): string {
  const c = word.charCodeAt(word.length - 1);
  if (c >= 0xac00 && c <= 0xd7a3) return (c - 0xac00) % 28 ? '과' : '와';
  return '과(와)';
}

export function ExploreRoute() {
  const desktop = useMedia(DESKTOP);
  const { placeId } = useParams();
  if (placeId && !desktop) return <PlaceDetailPage placeId={placeId} />;
  return <ExplorePage placeId={placeId ?? null} />;
}

function useExploreState() {
  const [params, setParams] = useSearchParams();
  const state = useMemo(() => parseState(params), [params]);
  const qs = useMemo(() => {
    const p = serializeState({ ...state, focus: '' }).toString();
    return p ? `?${p}` : '';
  }, [state]);
  const update = useCallback(
    (patch: Partial<FilterState>, replace = false) => {
      const next = serializeState({ ...state, ...patch });
      // 코스 추천 값(검색 문장·고른 경로·축제)은 필터를 바꿔도 남긴다.
      for (const k of COURSE_PARAMS) {
        const v = params.get(k);
        if (v) next.set(k, v);
      }
      setParams(next, { replace });
    },
    [state, params, setParams],
  );
  /** 코스 추천 값만 바꾼다(빈 값이면 지운다). */
  const setCourse = useCallback(
    (patch: Partial<Record<(typeof COURSE_PARAMS)[number], string>>, extra?: Partial<FilterState>) => {
      const next = extra ? serializeState({ ...state, ...extra }) : new URLSearchParams(params);
      if (extra) for (const k of COURSE_PARAMS) if (params.get(k)) next.set(k, params.get(k)!);
      for (const [k, v] of Object.entries(patch)) {
        if (v) next.set(k, v);
        else next.delete(k);
      }
      setParams(next, { replace: false });
    },
    [state, params, setParams],
  );
  return { state, qs, update, params, setCourse };
}

/** 코스 추천 URL 값: cq = 검색창에 넣은 여행 문장, route = 고른 경로, fest = 넣은 축제(1:jjamppong). */
const COURSE_PARAMS = ['cq', 'route', 'fest', 'cs', 'tb', 'ts'] as const; // cs = 경유지 수, tb = 시간 제한(분), ts = 출발 시각

export function ExplorePage({ placeId }: { placeId: string | null }) {
  const { state, qs, update, params, setCourse } = useExploreState();
  const navigate = useNavigate();
  const location = useLocation();
  const desktop = useMedia(DESKTOP);
  const phone = useMedia(PHONE);
  const reduced = useReducedMotion();
  const meta = useMeta();
  const places = usePlaces();
  const [hovered, setHovered] = useState<string | null>(null);
  const [markerHover, setMarkerHover] = useState<string | null>(null);
  const [moved, setMoved] = useState<BBox | null>(null);
  const [sheet, setSheet] = useState(false);
  const [preview, setPreview] = useState<string | null>(null);
  const [split, setSplit] = useState<'split' | 'list' | 'map'>('split');
  const [mapStatus, setMapStatus] = useState<MapStatus>('loading');
  // 코스 추천(데스크톱): 위쪽 검색창에 여행 문장을 넣으면 지도 오른쪽에 경로 1~3 패널이 뜬다.
  const [mapHandle, setMapHandle] = useState<MapHandle | null>(null);
  const [courseHasRoutes, setCourseHasRoutes] = useState(false);
  const cq = params.get('cq') ?? '';
  const courseOpen = desktop && !!cq;
  const picks = useMemo(() => parsePicks(params.get('fest')), [params]);
  const [festOpen, setFestOpen] = useState(() => !hiddenToday());
  useEffect(() => {
    if (desktop) preloadIntents();
  }, [desktop]);

  const all = places.data;
  const accFields = useMemo(() => meta.data?.acc_groups.flatMap((g) => g.items.map((i) => i.field)) ?? [], [meta.data]);
  const lookup = useMemo(() => new Map((all ?? []).map((p) => [p.place_id, p])), [all]);
  const focusPlace = state.focus ? lookup.get(state.focus) ?? null : null;
  const result = useMemo(() => (all ? applyFilters(all, state) : null), [all, state]);
  const facets = useMemo(() => (all ? computeFacets(all, state, accFields) : null), [all, state, accFields]);
  const shown = focusPlace ? [focusPlace] : result?.results ?? [];
  const dimIds = useMemo(() => {
    if (!hasFirst(state) || !result) return null;
    return new Set(result.results.filter((p) => firstScore(p, state) === 0).map((p) => p.place_id));
  }, [state, result]);
  const relax = useMemo(() => (all && result && result.results.length === 0 ? suggestRelaxation(all, state) : null), [all, result, state]);

  // 데스크톱 상세 패널(또는 휴대폰 "지도에서 보기")의 장소
  const detailId = desktop ? placeId : state.focus || null;
  const detail = useResource<PlaceDetail>(detailId ? `place:${detailId}` : null, () => api.place(detailId!));
  const selected = (detailId && lookup.get(detailId)) || (phone && preview ? lookup.get(preview) ?? null : null);
  const candidates = detail.data && detail.data.place_id === detailId ? detail.data.nearby_parking : [];
  const identityIds = detail.data && detail.data.place_id === detailId ? detail.data.identity.map((c) => c.other_place_id) : [];

  const linkFor = useCallback((id: string) => `/places/${encodeURIComponent(id)}${qs}`, [qs]);
  const openPlace = useCallback(
    (id: string, from?: NavState) => navigate(linkFor(id), { state: from ?? { fromList: true } }),
    [navigate, linkFor],
  );
  const navState = location.state as NavState;
  const closeDetail = useCallback(() => {
    if (navState?.fromList || navState?.back) navigate(-1);
    else navigate(`/places${qs}`);
  }, [navState, navigate, qs]);

  // Esc: 데스크톱 상세 닫기
  useEffect(() => {
    if (!desktop || !placeId) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && !e.defaultPrevented && !document.querySelector('.fpanel, .sheet')) closeDetail();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [desktop, placeId, closeDetail]);

  // 상세를 닫으면 눌렀던 카드로 초점(블루프린트 7.6)
  const lastOpen = useRef<string | null>(null);
  useEffect(() => {
    if (placeId) lastOpen.current = placeId;
    else if (lastOpen.current) {
      const id = lastOpen.current;
      lastOpen.current = null;
      window.setTimeout(() => document.querySelector<HTMLElement>(`.pcard[data-place-id="${CSS.escape(id)}"]`)?.focus(), 50);
    }
  }, [placeId]);

  const fitToken = useMemo(() => JSON.stringify([state.q, state.type, state.cat, state.fs, state.area, state.areaUnknown, state.pet, state.petScope, state.acc, state.accItems, state.parking, state.focus, !!all]), [state, all]);

  if (meta.status === 'error') return <FullError error={meta.error} retry={meta.retry} />;
  if (places.status === 'error') return <FullError error={places.error} retry={places.retry} />;
  const m = meta.data;
  const ready = !!(m && all && result && facets);
  const count = focusPlace ? 1 : result?.results.length ?? 0;
  const onUserMove = (b: BBox) => setMoved(b);
  const onMapSelect = (id: string) => {
    if (phone) setPreview(id);
    else openPlace(id);
  };

  /** 검색창: 장소 이름이면 기존처럼 이름 찾기, 여행 문장이면 코스 추천으로 연다(데스크톱, course/searchMode.ts). */
  const searchOrCourse = (q: string) => {
    if (!desktop || searchMode(q, all) === 'name') {
      if (cq) setCourse({ cq: '', route: '' }, { q, focus: '' });
      else update({ q });
      return;
    }
    // 장소 목록은 이름으로 거르지 않고(q 비움) 코스만 새로 만든다. 고른 축제는 남긴다.
    setCourse({ cq: q, route: '' }, { q: '', focus: '' });
  };

  const mapEl = (
    <div className={`explore__map${courseOpen ? ' has-course' : ''}`} id="map-area">
      <Suspense fallback={<div className="mapview"><p className="mapview__state">지도를 불러오는 중입니다.</p></div>}>
        {ready && (
          <MapView
            onMapReady={(map, lib) => setMapHandle({ map, lib })}
            places={courseOpen && courseHasRoutes ? [] : shown}
            dimIds={focusPlace ? null : dimIds}
            selected={selected ?? null}
            candidates={candidates}
            lookup={lookup}
            identityIds={identityIds}
            hoveredId={hovered}
            fitToken={fitToken}
            readout={placeReadout}
            reducedMotion={reduced}
            onSelect={onMapSelect}
            onHover={setMarkerHover}
            onUserMove={onUserMove}
            onStatus={setMapStatus}
            onBackgroundClick={() => setPreview(null)}
            bottomInset={phone && preview ? 200 : 0}
          />
        )}
      </Suspense>
      {phone && ready && (
        <p className="mapcount" aria-live="polite">
          장소 {fmt(count)}곳
        </p>
      )}
      {moved && !focusPlace && mapStatus === 'ready' && (
        <button
          type="button"
          className="btn btn--solid areabtn"
          onClick={() => {
            update({ bbox: moved });
            setMoved(null);
          }}
        >
          이 지역 장소 보기
        </button>
      )}
      {mapStatus === 'ready' && <MapLegend selected={!!selected} candidates={candidates.length > 0} identity={identityIds.length > 0} />}
      {phone && preview && lookup.get(preview) && <MapPreviewCard p={lookup.get(preview)!} onOpen={() => openPlace(preview)} onClose={() => setPreview(null)} />}
      {desktop && ready && !courseOpen && (
        <button type="button" className="festbtn" onClick={() => setFestOpen(true)} aria-haspopup="dialog">
          <span aria-hidden>🎉</span> 군산 축제{picks.length ? ` ${picks.length}` : ''}
        </button>
      )}
      {desktop && ready && festOpen && (
        <Suspense fallback={null}>
          <FestivalEntry
            picks={picks}
            courseOpen={courseOpen}
            onToggle={(id, add) => setCourse({ fest: serializePicks(add ? [...picks, id] : picks.filter((x) => x !== id)) })}
            onClose={() => setFestOpen(false)}
          />
        </Suspense>
      )}
      {courseOpen && ready && (
        <Suspense fallback={null}>
          <CoursePanel
            query={cq}
            filters={state}
            places={all}
            picks={picks}
            routeId={params.get('route')}
            onRoute={(id) => setCourse({ route: id })}
            onPicks={(p) => setCourse({ fest: serializePicks(p) })}
            onClose={() => setCourse({ cq: '', route: '' })}
            onOpenFestivals={() => setFestOpen(true)}
            stops={Number(params.get('cs')) || DEFAULT_STOPS}
            budget={Number(params.get('tb')) || 0}
            start={params.get('ts') || DEFAULT_START}
            onPlan={(p) =>
              setCourse({
                ...(p.stops !== undefined ? { cs: p.stops === DEFAULT_STOPS ? '' : String(p.stops) } : {}),
                ...(p.budget !== undefined ? { tb: p.budget ? String(p.budget) : '' } : {}),
                ...(p.start !== undefined ? { ts: p.start === DEFAULT_START ? '' : p.start } : {}),
              })
            }
            openPlaceId={placeId}
            onOpenPlace={(id) => navigate(`/places/${encodeURIComponent(id)}${location.search}`, { state: { fromList: true } })}
            onHasRoutes={setCourseHasRoutes}
            map={mapStatus === 'ready' ? mapHandle : null}
            reducedMotion={reduced}
          />
        </Suspense>
      )}
      <span id="after-map" tabIndex={-1} className="sr-only">
        지도 끝
      </span>
    </div>
  );

  const listEl = (
    <div className="explore__list">
      {!ready ? (
        <LoadingState label="장소 자료를 불러오는 중입니다." />
      ) : (
        <>
          <ResultHeader m={m} state={state} count={count} excluded={result.excludedParking} bboxDropped={result.bboxDroppedNoLocation} update={update} />
          {phone && <ActiveFilterChips s={state} meta={m} patch={update} />}
          {focusPlace && <FocusChip name={focusPlace.name} onClear={() => update({ focus: '' })} />}
          {count === 0 ? (
            <NoResults state={state} relax={relax} update={update} />
          ) : (
            <PlaceList
              results={focusPlace ? [focusPlace] : result.results}
              noLocation={focusPlace ? [] : result.noLocation}
              linkFor={linkFor}
              linkState={{ fromList: true }}
              selectedId={placeId}
              highlightedId={markerHover}
              onHover={setHovered}
              memoryKey={qs}
            />
          )}
        </>
      )}
    </div>
  );

  const skip = <SkipLinks links={[{ href: '#place-list', label: '목록으로 건너뛰기' }, { href: '#after-map', label: '지도 건너뛰기' }]} />;

  if (desktop) {
    return (
      <div className="explore explore--desktop">
        {skip}
        <Header
          variant="explore"
          query={cq || state.q}
          placeholder="장소 이름 또는 여행 문장(예: 아이와 산책)"
          onSearch={(q) => {
            if (!placeId) return searchOrCourse(q);
            const s = serializeState({ ...state, q, focus: '' }).toString();
            navigate(`/places${s ? `?${s}` : ''}`);
          }}
        />
        <SampleBanner />
        {ready && <FilterBar s={state} patch={(p) => update(p)} f={facets} meta={m} />}
        <div className="explore__body">
          <aside className="explore__panel" aria-label={placeId ? '장소 상세' : '장소 목록'}>
            {placeId && <DetailPanel id={placeId} meta={m} lookup={lookup} linkFor={linkFor} onClose={closeDetail} back={navState?.back} ready={ready} />}
            <div className="explore__listwrap" hidden={!!placeId}>
              {listEl}
            </div>
          </aside>
          {mapEl}
        </div>
      </div>
    );
  }

  if (phone) {
    const view = state.view;
    return (
      <div className="explore explore--phone">
        {skip}
        <Header variant="explore" query={state.q} onSearch={(q) => update({ q })} />
        <SampleBanner />
        <div className="mtoolbar">
          <FilterButton count={activeFilterCount(state)} onClick={() => setSheet(true)} />
          <div className="segment" role="radiogroup" aria-label="보기">
            <button type="button" role="radio" aria-checked={view === 'map'} className={`segment__opt${view === 'map' ? ' is-on' : ''}`} onClick={() => update({ view: 'map' }, true)}>
              <MapIcon size={16} aria-hidden /> 지도
            </button>
            <button type="button" role="radio" aria-checked={view === 'list'} className={`segment__opt${view === 'list' ? ' is-on' : ''}`} onClick={() => update({ view: 'list' }, true)}>
              <List size={16} aria-hidden /> 목록
            </button>
          </div>
        </div>
        {view === 'map' ? mapEl : listEl}
        {view === 'map' && focusPlace && <FocusChip name={focusPlace.name} onClear={() => update({ focus: '' })} floating />}
        {sheet && ready && (
          <FilterSheet
            s={state}
            meta={m}
            places={all}
            accFields={accFields}
            onClose={() => setSheet(false)}
            onApply={(s) => {
              setSheet(false);
              update(s);
            }}
          />
        )}
      </div>
    );
  }

  // 태블릿 세로(640~1023): 위 지도 45%, 아래 목록 55%
  return (
    <div className={`explore explore--tablet is-${split}`}>
      {skip}
      <Header variant="explore" query={state.q} onSearch={(q) => update({ q })} />
      <SampleBanner />
      <div className="mtoolbar">
        {ready && <TypeSegment value={state.type} counts={facets.type} onChange={(t) => update({ type: t, cat: [] })} />}
        <FilterButton count={activeFilterCount(state)} onClick={() => setSheet(true)} />
      </div>
      {split !== 'list' && mapEl}
      <div className="explore__tabletlist">
        <div className="splitctl" role="group" aria-label="화면 나누기">
          <button type="button" className="linkbtn" aria-pressed={split === 'list'} onClick={() => setSplit(split === 'list' ? 'split' : 'list')}>
            {split === 'list' ? '나눠 보기' : '목록 크게'}
          </button>
          <button type="button" className="linkbtn" aria-pressed={split === 'map'} onClick={() => setSplit(split === 'map' ? 'split' : 'map')}>
            {split === 'map' ? '나눠 보기' : '지도 크게'}
          </button>
        </div>
        {split !== 'map' && listEl}
      </div>
      {sheet && ready && (
        <FilterSheet
          s={state}
          meta={m}
          places={all}
          accFields={accFields}
          onClose={() => setSheet(false)}
          onApply={(s) => {
            setSheet(false);
            update(s);
          }}
        />
      )}
    </div>
  );
}

function FullError({ error, retry }: { error: Parameters<typeof ErrorState>[0]['error']; retry: () => void }) {
  return (
    <div className="explore">
      <Header variant="explore" />
      <main className="wrap wrap--doc">
        <ErrorState error={error} onRetry={retry} />
      </main>
    </div>
  );
}

function ResultHeader({ m, state, count, excluded, bboxDropped, update }: { m: Meta; state: FilterState; count: number; excluded: number; bboxDropped: number; update: (p: Partial<FilterState>) => void }) {
  return (
    <div className="resulthead">
      <div className="resultbar">
        <p className="resultbar__count" aria-live="polite" role="status">
          장소 {fmt(count)}곳
        </p>
        {state.bbox && (
          <button type="button" className="activechip" onClick={() => update({ bbox: null })} aria-label="지도 영역 조건 지우기">
            <span>지도 영역</span>
            <X size={14} aria-hidden />
          </button>
        )}
        <SortMenu value={state.sort} onChange={(v) => update({ sort: v })} />
      </div>
      <ScopeNotice meta={m} />
      {excluded > 0 && <p className="resultbar__note">주차장 {fmt(excluded)}곳은 이 조건의 적용 대상이 아니라 빠졌습니다.</p>}
      {state.bbox && bboxDropped > 0 && <p className="resultbar__note">지도 영역으로 걸러 위치 없는 {fmt(bboxDropped)}곳이 빠졌습니다.</p>}
    </div>
  );
}

function NoResults({ state, relax, update }: { state: FilterState; relax: ReturnType<typeof suggestRelaxation>; update: (p: Partial<FilterState>) => void }) {
  const n = activeFilterCount(state) + (state.bbox ? 1 : 0);
  if (state.q && n > 0) {
    return (
      <div className="state" role="status">
        <p className="state__title">‘{state.q}’{gwa(state.q)} 일치하는 장소가 없습니다.</p>
        <button type="button" className="btn btn--outline" onClick={() => update({ ...clearFilters(state), bbox: null })}>
          필터 {n}개를 끄고 찾기
        </button>
      </div>
    );
  }
  if (state.q) {
    return (
      <div className="state" role="status">
        <p className="state__title">‘{state.q}’{gwa(state.q)} 일치하는 장소가 없습니다.</p>
      </div>
    );
  }
  return (
    <div className="state" role="status">
      <p className="state__title">조건에 맞는 장소가 없습니다.</p>
      {relax && (
        <button type="button" className="btn btn--outline" onClick={() => update(relax.next)}>
          {relax.text} {fmt(relax.count)}곳
        </button>
      )}
    </div>
  );
}

function FocusChip({ name, onClear, floating }: { name: string; onClear: () => void; floating?: boolean }) {
  return (
    <div className={`focuschip${floating ? ' focuschip--float' : ''}`}>
      <span>{name} 주변</span>
      <button type="button" className="linkbtn" onClick={onClear}>
        전체 보기
      </button>
    </div>
  );
}

function MapLegend({ selected, candidates, identity }: { selected: boolean; candidates: boolean; identity: boolean }) {
  return (
    <details className="legend">
      <summary>범례</summary>
      <ul>
        <li><span className="lg lg--solid" aria-hidden /> 실선 테두리: 원천이 좌표계(WGS84)를 밝힘</li>
        <li><span className="lg lg--dashed" aria-hidden /> 점선 테두리: 좌표계 가정(확인 전)</li>
        <li><span className="lg lg--parking" aria-hidden>P</span> 공영주차장</li>
        <li><span className="lg lg--cluster" aria-hidden>9</span> 가까운 장소 묶음(누르면 확대)</li>
        {selected && candidates && (
          <>
            <li><span className="lg lg--ring" aria-hidden /> 점선 원: 좌표 기준 300m 탐색 범위(좌표계 미확인)</li>
            <li><span className="lg lg--cand" aria-hidden>P1</span> 근처 공영주차장 후보 순위</li>
          </>
        )}
        {selected && identity && <li><span className="lg lg--identity" aria-hidden /> 점선 고리: 같은 장소일 수 있는 기록</li>}
      </ul>
    </details>
  );
}

function MapPreviewCard({ p, onOpen, onClose }: { p: PlaceSummary; onOpen: () => void; onClose: () => void }) {
  return (
    <div className="mappreview" role="dialog" aria-label={`${p.name} 미리보기`}>
      <button type="button" className="iconbtn mappreview__close" onClick={onClose} aria-label="미리보기 닫기">
        <X size={18} aria-hidden />
      </button>
      <div className="mappreview__body">
        <p className="pcard__name">{p.name}</p>
        <p className="pcard__meta">
          {p.category.label} · {p.area.label ?? '군산시(동 미확인)'}
        </p>
        <PlaceStatusLines p={p} />
      </div>
      {p.image_thumb && (
        <span className="pcard__thumb">
          <img src={p.image_thumb} alt={`${p.name} 대표 사진`} width={88} height={66} referrerPolicy="no-referrer" />
        </span>
      )}
      <button type="button" className="btn btn--solid btn--block" onClick={onOpen}>
        상세 보기
      </button>
    </div>
  );
}

function DetailPanel({ id, meta, lookup, linkFor, onClose, back, ready }: { id: string; meta: Meta | undefined; lookup: Map<string, PlaceSummary>; linkFor: (id: string) => string; onClose: () => void; back?: { id: string; name: string }; ready: boolean }) {
  const known = !ready || lookup.has(id);
  const res = useResource<PlaceDetail>(known ? `place:${id}` : null, () => api.place(id));
  return (
    <div className="dpanel">
      {!known ? (
        <NotFoundState />
      ) : res.status === 'loading' || !meta ? (
        <LoadingState label="장소 상세를 불러오는 중입니다." rows={4} />
      ) : res.status === 'error' ? (
        res.error.kind === 'not-found' ? <NotFoundState /> : <ErrorState error={res.error} onRetry={res.retry} />
      ) : (
        <PlaceDetailBody d={res.data} meta={meta} linkFor={linkFor} back={back ? { label: back.name } : { label: '목록' }} onBack={onClose} focusOnMount />
      )}
    </div>
  );
}

/** 휴대폰·태블릿 상세 전체 페이지(블루프린트 6.3). 휴대폰은 아래 고정 막대 "지도에서 보기". */
export function PlaceDetailPage({ placeId }: { placeId: string }) {
  const navigate = useNavigate();
  const location = useLocation();
  const [params] = useSearchParams();
  const phone = useMedia(PHONE);
  const meta = useMeta();
  const places = usePlaces();
  const state = parseState(params);
  const qs = serializeState({ ...state, focus: '' }).toString();
  const known = places.status !== 'ready' || places.data.some((p) => p.place_id === placeId);
  const res = useResource<PlaceDetail>(known ? `place:${placeId}` : null, () => api.place(placeId));
  const navState = location.state as NavState;
  const back = () => (navState?.fromList || navState?.back ? navigate(-1) : navigate(`/places${qs ? `?${qs}` : ''}`));
  const linkFor = (id: string) => `/places/${encodeURIComponent(id)}${qs ? `?${qs}` : ''}`;
  const title = res.data?.name ?? '장소 상세';
  return (
    <div className="dpage">
      <header className="appheader appheader--detail">
        <div className="appheader__in">
          <button type="button" className="iconbtn" onClick={back} aria-label={navState?.back ? `${navState.back.name}(으)로 돌아가기` : '뒤로'}>
            <ChevronLeft size={22} aria-hidden />
          </button>
          <p className="appheader__title">{title}</p>
        </div>
      </header>
      <SampleBanner />
      <main id="main" className="dpage__main">
        {!known ? (
          <NotFoundState />
        ) : res.status === 'loading' || !meta.data ? (
          <LoadingState rows={4} />
        ) : res.status === 'error' ? (
          res.error.kind === 'not-found' ? <NotFoundState /> : <ErrorState error={res.error} onRetry={res.retry} />
        ) : (
          <PlaceDetailBody d={res.data} meta={meta.data} linkFor={linkFor} back={navState?.back ? { label: navState.back.name } : undefined} focusOnMount />
        )}
      </main>
      {phone && res.data && (
        <nav className="actionbar" aria-label="상세 행동">
          <button
            type="button"
            className="btn btn--solid btn--block"
            onClick={() => navigate(`/places?${serializeState({ ...state, view: 'map', focus: placeId }).toString()}`)}
          >
            지도에서 보기
          </button>
        </nav>
      )}
    </div>
  );
}
