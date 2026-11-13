// 장소 카드와 목록(핸드오프 6.3). 카드 전체가 하나의 링크이고 안에 다른 링크를 두지 않는다.
import { forwardRef, useEffect, useMemo, useRef, useState } from 'react';
import { Link } from 'react-router';
import { useVirtualizer } from '@tanstack/react-virtual';
import { ChevronDown } from 'lucide-react';
import type { PlaceSummary } from '../data/types';
import { accCopy, parkingCopy, petCopy } from '../domain/conditions';
import { SOURCE_LABEL, SOURCE_ORDER, areaText, fmt } from '../domain/labels';
import { placeReadout } from '../domain/readout';
import { ConditionBadge } from './Status';

export function PlaceStatusLines({ p }: { p: PlaceSummary }) {
  const c = p.cond;
  if (p.anchor_source === 'parking') {
    return (
      <p className="pcard__line">
        {p.category.label} · 근접 후보로 연결된 장소 {fmt(p.parking_of_count ?? 0)}곳
      </p>
    );
  }
  return (
    <ul className="pcard__status">
      {c.PET_ACCOMPANY && (
        <li>
          <ConditionBadge status={c.PET_ACCOMPANY.status} text={petCopy(c.PET_ACCOMPANY).card} />
        </li>
      )}
      {c.ACCESSIBILITY && (
        <li>
          <ConditionBadge status={c.ACCESSIBILITY.summary} text={accCopy(c.ACCESSIBILITY).card} />
        </li>
      )}
      {c.PUBLIC_PARKING_WITHIN_300M && (
        <li>
          <ConditionBadge status={c.PUBLIC_PARKING_WITHIN_300M.status} text={parkingCopy(c.PUBLIC_PARKING_WITHIN_300M).card} />
        </li>
      )}
    </ul>
  );
}

export function sourceLine(p: PlaceSummary): string {
  return [...p.sources].sort((a, b) => SOURCE_ORDER.indexOf(a) - SOURCE_ORDER.indexOf(b)).map((s) => SOURCE_LABEL[s]).join(' · ');
}

export const PlaceCard = forwardRef<
  HTMLAnchorElement,
  { p: PlaceSummary; to: string; selected?: boolean; highlighted?: boolean; onHover?: (id: string | null) => void; big?: boolean; state?: unknown }
>(function PlaceCard({ p, to, selected, highlighted, onHover, big, state }, ref) {
  const readout = useMemo(() => placeReadout(p), [p]);
  return (
    <Link
      ref={ref}
      to={to}
      state={state}
      className={`pcard${selected ? ' is-selected' : ''}${highlighted ? ' is-highlighted' : ''}${big ? ' pcard--big' : ''}`}
      aria-label={readout}
      data-place-id={p.place_id}
      onMouseEnter={() => onHover?.(p.place_id)}
      onMouseLeave={() => onHover?.(null)}
      onFocus={() => onHover?.(p.place_id)}
      onBlur={() => onHover?.(null)}
    >
      <div className="pcard__body">
        <h3 className="pcard__name">{p.name}</h3>
        <p className="pcard__meta">
          {p.category.label} · {areaText(p.area)}
          {!p.location && <span className="pcard__noloc"> · 지도 위치 없음</span>}
        </p>
        <PlaceStatusLines p={p} />
        <p className="pcard__sources">{sourceLine(p)}</p>
      </div>
      {p.image_thumb && <Thumb src={p.image_thumb} name={p.name} />}
    </Link>
  );
});

/** 오른쪽 88×66 틀, object-fit: contain. 실패하면 자리를 거둔다(빈 틀 금지). */
function Thumb({ src, name }: { src: string; name: string }) {
  const [failed, setFailed] = useState(false);
  if (failed) return null;
  return (
    <span className="pcard__thumb">
      <img src={src} alt={`${name} 대표 사진`} width={88} height={66} loading="lazy" decoding="async" referrerPolicy="no-referrer" onError={() => setFailed(true)} />
    </span>
  );
}

type Row = { kind: 'card'; p: PlaceSummary } | { kind: 'group'; n: number };

const scrollMemory = new Map<string, number>();

/** 가상 스크롤 목록. 좌표 없는 장소는 맨 아래 접힌 묶음(NoLocationGroup). 돌아오면 스크롤 위치를 되살린다. */
export function PlaceList({
  results,
  noLocation,
  linkFor,
  selectedId,
  highlightedId,
  onHover,
  memoryKey,
  hidden,
  linkState,
}: {
  results: PlaceSummary[];
  noLocation: PlaceSummary[];
  linkFor: (id: string) => string;
  selectedId?: string | null;
  highlightedId?: string | null;
  onHover?: (id: string | null) => void;
  memoryKey: string;
  hidden?: boolean;
  linkState?: unknown;
}) {
  const scroller = useRef<HTMLDivElement>(null);
  const [openNoLoc, setOpenNoLoc] = useState(false);
  const located = useMemo(() => results.filter((p) => p.location), [results]);
  const rows: Row[] = useMemo(() => {
    const r: Row[] = located.map((p) => ({ kind: 'card', p }));
    if (noLocation.length) {
      r.push({ kind: 'group', n: noLocation.length });
      if (openNoLoc) for (const p of noLocation) r.push({ kind: 'card', p });
    }
    return r;
  }, [located, noLocation, openNoLoc]);
  const v = useVirtualizer({
    count: rows.length,
    getScrollElement: () => scroller.current,
    estimateSize: (i) => (rows[i]?.kind === 'group' ? 56 : 150),
    overscan: 6,
    getItemKey: (i) => (rows[i].kind === 'card' ? (rows[i] as { p: PlaceSummary }).p.place_id : 'group'),
  });
  // 스크롤 위치 기억·복원
  useEffect(() => {
    const el = scroller.current;
    if (!el || hidden) return;
    const saved = scrollMemory.get(memoryKey);
    if (saved) el.scrollTop = saved;
    const onScroll = () => scrollMemory.set(memoryKey, el.scrollTop);
    el.addEventListener('scroll', onScroll, { passive: true });
    return () => el.removeEventListener('scroll', onScroll);
  }, [memoryKey, hidden]);
  useEffect(() => {
    if (!hidden) v.measure();
  }, [hidden]);

  return (
    <div className="plist" ref={scroller} id="place-list" tabIndex={-1} aria-label="장소 목록" hidden={hidden}>
      <div className="plist__inner" style={{ height: v.getTotalSize() }} role="list">
        {v.getVirtualItems().map((it) => {
          const row = rows[it.index];
          return (
            <div key={it.key} data-index={it.index} ref={v.measureElement} className="plist__row" style={{ transform: `translateY(${it.start}px)` }} role="listitem">
              {row.kind === 'card' ? (
                <PlaceCard
                  p={row.p}
                  to={linkFor(row.p.place_id)}
                  state={linkState}
                  selected={row.p.place_id === selectedId}
                  highlighted={row.p.place_id === highlightedId}
                  onHover={onHover}
                />
              ) : (
                <button type="button" className="nolocgroup" aria-expanded={openNoLoc} onClick={() => setOpenNoLoc((o) => !o)}>
                  <span>지도 위치가 없는 장소 {fmt(row.n)}곳</span>
                  <ChevronDown size={18} aria-hidden className={openNoLoc ? 'is-open' : ''} />
                </button>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
