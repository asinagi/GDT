// 장소 찾기 화면 오른쪽에 띄우는 코스 추천 패널. 위쪽 기존 검색창에 문장을 넣으면 열린다.
// 필터는 기존 필터 칩(유형·반려동물·무장애·주차) 값을 그대로 쓰고, 경로를 누르면 같은 지도에 초록 선을 그린다.
import { useEffect, useRef, useState, type ReactNode } from 'react';
import { Accessibility, Car, Clock, ExternalLink, Footprints, Link2, ParkingSquare, PartyPopper, Utensils, X } from 'lucide-react';
import { CONFIG } from '../config';
import type { FilterState } from '../domain/filters';
import type { PlaceSummary } from '../data/types';
import { courseParams, fetchCourses, type CourseResponse, type CourseRoute, type CourseStop } from './api';
import { attachRoads } from './road';
import { applyFestivals, loadFestivals, serializePicks, STATUS_LABEL, type FestivalData, type FestivalPick } from './festival';
import { useCourseLayer, type MapHandle } from './courseLayer';
import { BUDGET_OPTIONS, clock, DEFAULT_START, fitBudget, parseClock, schedule, STOP_OPTIONS } from './plan';

/** 카카오맵 검색으로 연다(길안내는 카카오맵에서). 좌표·경로는 넘기지 않고 이름만(config.ts addressSearch) */
const kakaoUrl = (s: CourseStop) => CONFIG.addressSearch.url.replace('{q}', encodeURIComponent(`군산 ${s.name}`));
const budgetLabel = (m: number) => (m ? `${m / 60}시간 안에` : '시간 제한 없음');
import '../styles/course.css';

/** 패널 폭을 못 잴 때의 기본값. 실제 폭은 course.css의 --cpanel-w(화면 폭에 따라 460~620px). */
export const PANEL_WIDTH = 520;

type Load = { status: 'loading' } | { status: 'ready'; data: CourseResponse } | { status: 'error'; message: string };

const pct = (v: number) => `${Math.round(v * 100)}`;
const hm = (min: number) => (min >= 60 ? `${Math.floor(min / 60)}시간${min % 60 ? ` ${min % 60}분` : ''}` : `${min}분`);

/** 차를 어디에 댈지: 시설 장애인 주차 + 근처 공영주차장(누르면 왼쪽에 주차장 상세) */
function ParkingLine({ s, onOpenPlace }: { s: CourseStop; onOpenPlace: (id: string) => void }) {
  const own = s.tags.includes('장애인 주차');
  if (!own && !s.parking) return null;
  const lot = s.parking;
  const lotText = lot ? `공영 ${lot.name} ${lot.distance_m}m${lot.disabled ? '(장애인 구역)' : ''}` : '';
  return (
    <p className="cstop__park">
      <ParkingSquare size={13} aria-hidden /> {own && '시설 장애인 주차'}
      {own && lot && ' · '}
      {lot &&
        (lot.place_id ? (
          <button type="button" className="cstop__link" onClick={() => onOpenPlace(lot.place_id!)} aria-label={`${lot.name} 주차장 정보 보기`}>
            {lotText}
          </button>
        ) : (
          lotText
        ))}
    </p>
  );
}

function ScoreBar({ label, value, icon }: { label: string; value: number; icon: ReactNode }) {
  return (
    <div className="cscore" title={`${label} ${pct(value)}점`}>
      {icon}
      <span className="cscore__label">{label}</span>
      <span className="cscore__bar" aria-hidden>
        <span style={{ width: `${Math.max(4, value * 100)}%` }} />
      </span>
      <span className="cscore__n">{pct(value)}</span>
    </div>
  );
}

function StopIcon({ s }: { s: CourseStop }) {
  if (s.kind === 'festival') return <span aria-hidden>{s.festival?.emoji ?? '🎉'}</span>;
  return s.kind === 'food' ? <Utensils size={14} aria-hidden /> : <Footprints size={14} aria-hidden />;
}

function RouteCard({ r, selected, hoveredStop, openPlaceId, onSelect, onHoverStop, onRemoveFestival, onOpenPlace, startMin, budget }: {
  r: CourseRoute;
  /** 출발 시각(분) */
  startMin: number;
  /** 시간 제한(분, 0 = 없음) */
  budget: number;
  selected: boolean;
  hoveredStop: string | null;
  /** 왼쪽에 상세가 열려 있는 장소 */
  openPlaceId: string | null;
  onSelect: () => void;
  onHoverStop: (id: string | null) => void;
  onRemoveFestival: (stopId: string) => void;
  onOpenPlace: (placeId: string) => void;
}) {
  const fests = r.stops.filter((s) => s.kind === 'festival').length;
  const times = schedule(r, startMin);
  const over = budget > 0 && r.total_minutes > budget;
  return (
    <li className={`croute${selected ? ' is-selected' : ''}`}>
      <button type="button" className="croute__head" aria-pressed={selected} onClick={onSelect}>
        <span className="croute__badge">{r.label}</span>
        <span className="croute__meta">
          장소 {r.stops.length}곳{fests ? `(축제 ${fests})` : ''} · 운전 {r.distance_km}km {hm(r.drive_minutes)} · 체류 포함 약 {hm(r.total_minutes)} ·{' '}
          {clock(startMin)}~{clock(times.end)}
          {over && <span className="croute__over"> 시간 초과(꼭 들를 곳만 남김)</span>}
          <span className={`croute__kind${r.polyline_kind === 'road' ? ' is-road' : ''}`}>{r.polyline_kind === 'road' ? '도로 경로' : '직선·어림'}</span>
        </span>
        <span className="croute__total">{pct(r.score)}점</span>
      </button>
      <div className="croute__scores">
        <ScoreBar label="무장애" value={r.acc_score} icon={<Accessibility size={14} aria-hidden />} />
        <ScoreBar label="주차" value={r.parking_score} icon={<Car size={14} aria-hidden />} />
      </div>
      {selected && (
        <ol className="cstops">
          {r.stops.map((s, k) => (
            <li
              key={s.id}
              id={`stop-${s.id}`}
              className={`cstop${hoveredStop === s.id ? ' is-hovered' : ''}${s.kind === 'festival' ? ' cstop--fest' : ''}${s.place_id && s.place_id === openPlaceId ? ' is-open' : ''}`}
              onMouseEnter={() => onHoverStop(s.id)}
              onMouseLeave={() => onHoverStop(null)}
            >
              <span className={`cstop__n${s.kind === 'food' ? ' cstop__n--food' : s.kind === 'festival' ? ' cstop__n--fest' : ''}`}>{s.order}</span>
              <div className="cstop__body">
                {s.leg && (
                  <p className="cstop__leg">
                    <Car size={13} aria-hidden /> {s.leg.distance_km}km · {hm(s.leg.minutes)}
                  </p>
                )}
                <p className="cstop__time">
                  <Clock size={13} aria-hidden /> {clock(times.stops[k].arrive)}~{clock(times.stops[k].depart)} ({hm(s.stay_minutes)})
                  <a className="cstop__kakao" href={kakaoUrl(s)} target="_blank" rel="noreferrer" aria-label={`${s.name} 카카오맵에서 열기(새 창)`}>
                    카카오맵 <ExternalLink size={12} aria-hidden />
                  </a>
                </p>
                <p className="cstop__name">
                  <StopIcon s={s} />{' '}
                  {s.place_id ? (
                    <button type="button" className="cstop__link" onClick={() => onOpenPlace(s.place_id!)} aria-label={`${s.name} 정보 보기`}>
                      {s.name}
                    </button>
                  ) : (
                    <span title="장소 찾기 데이터에 같은 장소가 없어 상세를 열 수 없습니다">{s.name}</span>
                  )}
                  <span className="cstop__cat">{s.category}</span>
                  {s.anchor && <span className="cstop__ask">요청한 곳</span>}
                  {s.menu && <span className="cstop__ask">요청 메뉴: {s.menu}</span>}
                </p>
                {s.festival ? (
                  <p className="cstop__sub">
                    {s.festival.period} · <span className={`fest-status fest-status--${s.festival.status}`}>{STATUS_LABEL[s.festival.status]}</span> · {s.festival.venue} ·
                    체류 약 {hm(s.stay_minutes)}{' '}
                    <button type="button" className="linkbtn cstop__remove" onClick={() => onRemoveFestival(s.id)} aria-label={`${s.name} 경로에서 빼기`}>
                      <X size={12} aria-hidden /> 빼기
                    </button>
                  </p>
                ) : (
                  <p className="cstop__sub">
                    무장애 {pct(s.scores.acc)} · 주차 {pct(s.scores.parking)} · 의도 {pct(s.scores.intent)}
                    {!s.acc_has_data && <span className="cstop__warn"> · 무장애 자료 없음</span>}
                  </p>
                )}
                <ParkingLine s={s} onOpenPlace={onOpenPlace} />
                {!s.festival && s.tags.length > 0 && (
                  <ul className="ctags">
                    {s.tags.map((t) => (
                      <li key={t} className={`ctag${/주차/.test(t) ? ' ctag--park' : ''}`}>
                        {t}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </li>
          ))}
        </ol>
      )}
    </li>
  );
}

export interface CoursePanelProps {
  /** 검색창에 넣은 문장 */
  query: string;
  /** 기존 필터 칩 상태 */
  filters: Pick<FilterState, 'q' | 'type' | 'acc' | 'parking' | 'pet'>;
  /** 장소 찾기 데이터(검색어에 나온 가게 이름을 찾을 때 쓴다) */
  places?: PlaceSummary[];
  picks: FestivalPick[];
  routeId: string | null;
  onRoute: (id: string) => void;
  onPicks: (p: FestivalPick[]) => void;
  /** 경유지·주차장을 누르면 왼쪽에 기존 장소 상세를 연다 */
  onOpenPlace: (placeId: string) => void;
  /** 왼쪽에 상세가 열려 있는 장소 */
  openPlaceId: string | null;
  /** 축제 팝업 열기(팝업은 장소 찾기 화면이 띄운다) */
  onOpenFestivals: () => void;
  /** 경유지 수(3~6, 기본 5) · 시간 제한(분, 0 = 없음) · 출발 시각("10:00") */
  stops: number;
  budget: number;
  start: string;
  /** 위 세 값을 바꾼다(URL cs·tb·ts에 남는다) */
  onPlan: (p: { stops?: number; budget?: number; start?: string }) => void;
  onClose: () => void;
  /** 오른쪽 아래 경로가 있는지(기존 지도 장소 마커를 숨길지) 알려 준다 */
  onHasRoutes: (has: boolean) => void;
  map: MapHandle | null;
  reducedMotion: boolean;
}

export default function CoursePanel(props: CoursePanelProps) {
  const { query, filters, picks, routeId, onRoute, onPicks, onClose, onOpenFestivals, onOpenPlace, openPlaceId, map, reducedMotion } = props;
  const { stops: nStops, budget, start, onPlan } = props;
  const startMin = parseClock(start);
  const [copied, setCopied] = useState(false);
  const copyLink = () => {
    navigator.clipboard?.writeText(window.location.href).then(
      () => {
        setCopied(true);
        window.setTimeout(() => setCopied(false), 2000);
      },
      () => undefined,
    );
  };
  const panel = useRef<HTMLElement>(null);
  const [base, setBase] = useState<Load>({ status: 'loading' });
  const [view, setView] = useState<CourseResponse | null>(null);
  const [fdata, setFdata] = useState<FestivalData | null>(null);
  const [hoveredStop, setHoveredStop] = useState<string | null>(null);
  const festKey = serializePicks(picks);

  useEffect(() => {
    loadFestivals().then(setFdata, () => setFdata({ schema: '', stay_minutes: 90, detour: 1.35, speed_kmh: 35, festivals: [] }));
  }, []);

  // 1) 추천: 문장 + 기존 필터 칩
  const apiKey = courseParams({ ...filters, q: query }, nStops).toString();
  useEffect(() => {
    const ac = new AbortController();
    setBase({ status: 'loading' });
    fetchCourses(new URLSearchParams(apiKey), ac.signal, { places: props.places }).then(
      (data) => setBase({ status: 'ready', data }),
      (e: unknown) => {
        if (!ac.signal.aborted) setBase({ status: 'error', message: e instanceof Error ? e.message : String(e) });
      },
    );
    return () => ac.abort();
  }, [apiKey, !!props.places]);

  // 2) 고른 축제를 넣고, 직선으로 먼저 보여 준 뒤 자동차 도로 경로를 받는 대로 바꾼다.
  useEffect(() => {
    if (base.status !== 'ready') {
      setView(null);
      return;
    }
    const ac = new AbortController();
    // 축제를 넣고 → 시간 제한에 맞게 줄이고 → 도로 경로를 받는다
    const v = fitBudget(applyFestivals(base.data, picks, fdata), { budget });
    setView(v);
    attachRoads(v, setView, ac.signal).catch(() => undefined);
    return () => ac.abort();
  }, [base, festKey, fdata, budget]);

  const routes = view?.routes ?? [];
  const selected = routeId && routes.some((r) => r.id === routeId) ? routeId : routes[0]?.id ?? null;

  useEffect(() => props.onHasRoutes(routes.length > 0), [routes.length > 0]);
  useEffect(() => () => props.onHasRoutes(false), []);

  useCourseLayer({
    handle: map,
    routes,
    selectedId: selected,
    hoveredStop,
    onSelectRoute: onRoute,
    onHoverStop: setHoveredStop,
    onOpenPlace,
    rightInset: () => panel.current?.offsetWidth ?? PANEL_WIDTH,
    reducedMotion,
  });

  /** 경유지 목록의 축제 '빼기': 고른 축제에서 지운다(경로 1~3 모두에서 빠진다). */
  const removeFestival = (stopId: string) => onPicks(picks.filter((id) => id !== stopId.replace(/^fest:/, '')));

  return (
    <aside className="cpanel" ref={panel} aria-label="추천 경로">
      <div className="cpanel__head">
        <div className="cpanel__title">
          <p className="cpanel__kicker">자차 당일치기 코스</p>
          <p className="cpanel__q">‘{query}’</p>
        </div>
        <button type="button" className={`cchip cchip--fest${picks.length ? ' is-applied' : ''}`} onClick={onOpenFestivals} aria-haspopup="dialog">
          <PartyPopper size={15} aria-hidden /> 축제{picks.length ? ` ${picks.length}` : ''}
        </button>
        <button type="button" className="iconbtn" onClick={onClose} aria-label="코스 추천 닫기">
          <X size={20} aria-hidden />
        </button>
      </div>
      <div className="cplan" role="group" aria-label="코스 조건">
        <label className="cplan__item">
          <span>출발</span>
          <input type="time" value={start} step={600} onChange={(e) => onPlan({ start: e.target.value || DEFAULT_START })} />
        </label>
        <label className="cplan__item">
          <span>시간</span>
          <select value={budget} onChange={(e) => onPlan({ budget: Number(e.target.value) })}>
            {BUDGET_OPTIONS.map((m) => (
              <option key={m} value={m}>
                {budgetLabel(m)}
              </option>
            ))}
          </select>
        </label>
        <label className="cplan__item">
          <span>장소</span>
          <select value={nStops} onChange={(e) => onPlan({ stops: Number(e.target.value) })}>
            {STOP_OPTIONS.map((n) => (
              <option key={n} value={n}>
                {n}곳
              </option>
            ))}
          </select>
        </label>
        <button type="button" className="cchip cchip--fest" onClick={copyLink}>
          <Link2 size={15} aria-hidden /> {copied ? '복사했어요' : '링크 복사'}
        </button>
        {budget > 0 && budget <= 180 && <p className="cplan__note">3시간 이하는 짧게 둘러보기 기준(관광지 40분·식사 50분·축제 60분)으로 계산합니다.</p>}
      </div>
      {view && (
        <p className="cintent">
          {view.intents.length ? (
            <>
              읽은 의도{view.intent_source === 'ai' ? '(AI)' : ''}:{' '}
              {view.intents.map((i) => (
                <span key={i.key} className="ctag ctag--intent">
                  {i.label}
                </span>
              ))}
            </>
          ) : (
            '문장에서 특별한 의도를 찾지 못해 무장애·주차 점수 위주로 골랐습니다.'
          )}
          <span className="cpanel__filters"> 위쪽 필터(유형·반려동물·무장애·주차)가 그대로 적용됩니다.</span>
        </p>
      )}
      {view?.anchors && (view.anchors.matched.length > 0 || view.anchors.unmatched.length > 0 || view.anchors.menu || view.anchors.festival) && (
        <div className="canchors">
          {view.anchors.festival && (
            <p>
              <strong>축제</strong>: 경로마다 다른 축제 한 곳을 넣고 그 근처로 짰습니다(지난 축제는 ‘종료’).
            </p>
          )}
          {view.anchors.menu && (
            <p>
              <strong>원하는 메뉴</strong>: {view.anchors.menu} — 경로마다 가장 가까운 가게를 점심으로 넣었습니다.
            </p>
          )}
          {view.anchors.matched.length > 0 && (
            <p>
              <strong>꼭 들를 곳</strong>(말한 순서대로 고정{view.anchors.source === 'ai' ? ', AI가 문장에서 찾음' : ''}):{' '}
              {view.anchors.matched.map((m, i) => (
                <span key={m.text + i}>
                  {i > 0 && ' → '}
                  {m.place_id ? (
                    <button type="button" className="cstop__link" onClick={() => onOpenPlace(m.place_id)}>
                      {m.name}
                    </button>
                  ) : (
                    m.name
                  )}
                </span>
              ))}
            </p>
          )}
          {view.anchors.unmatched.length > 0 && (
            <p className="canchors__miss">
              <strong>찾지 못한 곳</strong>: {view.anchors.unmatched.join(', ')} — 군산 공공데이터에 없는 이름이라 코스에 넣지 못했습니다.
            </p>
          )}
        </div>
      )}
      <div className="cpanel__list" aria-live="polite" aria-busy={base.status === 'loading'}>
        {base.status === 'loading' && <p className="muted">코스를 만드는 중입니다…</p>}
        {base.status === 'error' && (
          <div className="state" role="alert">
            <p className="state__title">추천 코스를 받지 못했습니다.</p>
            <p className="muted">{base.message}</p>
            <code className="cmd">cd web; npm.cmd run build</code>
          </div>
        )}
        {view && routes.length === 0 && <p className="muted">조건에 맞는 코스를 만들지 못했습니다. 위쪽 필터의 ‘만’ 조건을 풀어 보세요.</p>}
        <ol className="croutes">
          {routes.map((r) => (
            <RouteCard
              key={r.id}
              r={r}
              selected={r.id === selected}
              hoveredStop={hoveredStop}
              onSelect={() => onRoute(r.id)}
              onHoverStop={setHoveredStop}
              onRemoveFestival={removeFestival}
              openPlaceId={openPlaceId}
              onOpenPlace={onOpenPlace}
              startMin={startMin}
              budget={budget}
            />
          ))}
        </ol>
        {routes.length > 0 && (
          <p className="cnote">
            {view?.engine === 'api' ? '계산: Python 추천 서버. ' : '계산: 브라우저(Python과 같은 규칙). '}
            자동차 도로 경로는 {CONFIG.routing.provider} 기준이며 실제 교통 상황은 반영하지 않습니다. 체류 시간은 곳당 1시간(축제 1시간 30분)으로
            어림했습니다. 무장애·주차 점수는 공공데이터 원문을 바탕으로 한 참고값입니다.
          </p>
        )}
      </div>
    </aside>
  );
}
