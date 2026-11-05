// 찾기 컴포넌트(핸드오프 6.2, 블루프린트 7.2). 데스크톱 패널은 고르는 즉시 적용, 휴대폰·태블릿 시트는 "n곳 보기"로 적용.
import { useEffect, useId, useMemo, useRef, useState, type ReactNode } from 'react';
import { ChevronDown, Info, SlidersHorizontal, X } from 'lucide-react';
import { Link } from 'react-router';
import type { Meta, PlaceSummary } from '../data/types';
import {
  AREA_UNKNOWN, FIRST_LABEL, activeFilterCount, applyFilters, clearFilters, computeFacets, type Facets, type FilterState, type Mode,
  type TypeFilter,
} from '../domain/filters';
import { UNKNOWN_AREA, fmt, places as placesText } from '../domain/labels';

const collator = new Intl.Collator('ko', { ignorePunctuation: true, numeric: true });

export const TYPE_LABEL: Record<TypeFilter, string> = { all: '전체', tour: '관광지', food: '음식점', parking: '주차장' };
export const MODE_LABEL = {
  pet: { '': '상관없음', first: FIRST_LABEL.pet, only: '동반 가능만' },
  acc: { '': '상관없음', first: FIRST_LABEL.acc, only: '안내 원문 있는 곳만' },
  parking: { '': '상관없음', first: FIRST_LABEL.parking, only: '후보 있는 곳만' },
} as const;

type Patch = (p: Partial<FilterState>) => void;

export function TypeSegment({ value, counts, onChange }: { value: TypeFilter; counts?: Facets['type']; onChange: (t: TypeFilter) => void }) {
  const refs = useRef<Partial<Record<TypeFilter, HTMLButtonElement | null>>>({});
  const order = Object.keys(TYPE_LABEL) as TypeFilter[];
  const move = (t: TypeFilter) => {
    onChange(t);
    refs.current[t]?.focus();
  };
  return (
    <div className="segment" role="radiogroup" aria-label="장소 유형">
      {order.map((t) => (
        <button
          key={t}
          ref={(el) => {
            refs.current[t] = el;
          }}
          type="button"
          role="radio"
          aria-checked={value === t}
          className={`segment__opt${value === t ? ' is-on' : ''}`}
          onClick={() => onChange(t)}
          onKeyDown={(e) => {
            const i = order.indexOf(value);
            if (e.key === 'ArrowRight' || e.key === 'ArrowDown') {
              e.preventDefault();
              move(order[(i + 1) % order.length]);
            } else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') {
              e.preventDefault();
              move(order[(i + order.length - 1) % order.length]);
            }
          }}
          tabIndex={value === t ? 0 : -1}
        >
          {TYPE_LABEL[t]}
          {counts && <span className="segment__n">{fmt(counts[t])}</span>}
        </button>
      ))}
    </div>
  );
}

function Radio({ name, checked, onChange, label, count, first }: { name: string; checked: boolean; onChange: () => void; label: string; count?: number; first?: boolean }) {
  return (
    <label className="fopt">
      <input type="radio" name={name} checked={checked} onChange={onChange} data-first={first ? '' : undefined} />
      <span className="fopt__label">{label}</span>
      {count !== undefined && <span className={`fopt__n${count === 0 ? ' is-zero' : ''}`}>{placesText(count)}</span>}
    </label>
  );
}

function Check({ checked, onChange, label, count, disabled, note }: { checked: boolean; onChange: (v: boolean) => void; label: string; count?: number; disabled?: boolean; note?: string }) {
  return (
    <label className={`fopt${disabled ? ' is-disabled' : ''}`}>
      <input type="checkbox" checked={checked} disabled={disabled} onChange={(e) => onChange(e.target.checked)} />
      <span className="fopt__label">
        {label}
        {note && <span className="fopt__note">{note}</span>}
      </span>
      {count !== undefined && <span className={`fopt__n${count === 0 ? ' is-zero' : ''}`}>{placesText(count)}</span>}
    </label>
  );
}

function ModeRadios({ k, s, patch, counts }: { k: 'pet' | 'acc' | 'parking'; s: FilterState; patch: Patch; counts: { any: number; only: number } }) {
  const name = useId();
  return (
    <fieldset className="fset">
      <legend className="sr-only">{k === 'pet' ? '반려동물' : k === 'acc' ? '무장애' : '주차'}</legend>
      {(['', 'first', 'only'] as Mode[]).map((m, i) => (
        <Radio
          key={m || 'none'}
          name={name}
          first={i === 0}
          checked={s[k] === m}
          onChange={() => patch({ [k]: m } as Partial<FilterState>)}
          label={MODE_LABEL[k][m]}
          count={m === 'only' ? counts.only : counts.any}
        />
      ))}
    </fieldset>
  );
}

export function PetPanel({ s, patch, f }: { s: FilterState; patch: Patch; f: Facets }) {
  return (
    <div className="fpanel__content">
      <ModeRadios k="pet" s={s} patch={patch} counts={f.pet} />
      <Check
        checked={s.petScope === 'all'}
        disabled={s.pet !== 'only'}
        onChange={(v) => patch({ petScope: v ? 'all' : '' })}
        label="전 구역만"
        count={f.pet.onlyAll}
        note="일부 구역만 동반할 수 있는 곳은 빠집니다"
      />
      <p className="fpanel__note">원천에 동반 가능으로 기록된 곳만 ‘동반 가능’입니다. 정보 없음·미수집은 동반할 수 없다는 뜻이 아닙니다.</p>
    </div>
  );
}

export function AccPanel({ s, patch, f, meta }: { s: FilterState; patch: Patch; f: Facets; meta: Meta }) {
  const met = meta.status_counts.ACCESSIBILITY?.MET ?? 0;
  const toggle = (field: string, on: boolean) => {
    const items = on ? [...new Set([...s.accItems, field])] : s.accItems.filter((x) => x !== field);
    patch({ accItems: items, acc: s.acc || (on ? 'only' : s.acc) });
  };
  return (
    <div className="fpanel__content">
      <ModeRadios k="acc" s={s} patch={patch} counts={f.acc} />
      <p className="fpanel__note">원문이 있다는 뜻이며 시설이 기준을 충족한다는 판정이 아닙니다. 현재 무장애 충족으로 판정된 장소는 {fmt(met)}곳입니다.</p>
      <details className="fpanel__more" open={s.accItems.length > 0}>
        <summary>항목 고르기{s.accItems.length ? ` (${s.accItems.length})` : ''}</summary>
        <p className="fpanel__hint">고른 항목 모두에 원문이 있는 곳</p>
        {meta.acc_groups.map((g) => (
          <fieldset className="fset" key={g.id}>
            <legend className="fset__legend">{g.label}</legend>
            {g.items.map((it) => (
              <Check
                key={it.field}
                checked={s.accItems.includes(it.field)}
                onChange={(v) => toggle(it.field, v)}
                label={it.label}
                count={f.acc.items[it.field]}
              />
            ))}
          </fieldset>
        ))}
      </details>
    </div>
  );
}

export function ParkingPanel({ s, patch, f }: { s: FilterState; patch: Patch; f: Facets }) {
  return (
    <div className="fpanel__content">
      <ModeRadios k="parking" s={s} patch={patch} counts={f.parking} />
      <p className="fpanel__note">좌표 기준 300m 안에서 찾은 공영주차장 후보입니다. 이 장소의 주차장이 아니며 실제 거리는 확인하지 않았습니다.</p>
    </div>
  );
}

export function AreaPanel({ s, patch, f, meta }: { s: FilterState; patch: Patch; f: Facets; meta: Meta }) {
  const areas = useMemo(() => [...meta.areas].sort((a, b) => collator.compare(a.label, b.label)), [meta.areas]);
  const toggle = (code: string, on: boolean) => patch({ area: on ? [...new Set([...s.area, code])] : s.area.filter((x) => x !== code) });
  const anyCode = s.area.some((x) => x !== AREA_UNKNOWN);
  return (
    <div className="fpanel__content">
      <Check checked={s.area.includes(AREA_UNKNOWN)} onChange={(v) => toggle(AREA_UNKNOWN, v)} label={UNKNOWN_AREA} count={f.area[AREA_UNKNOWN] ?? 0} note="주소가 시군구까지만 있는 곳" />
      {anyCode && (
        <Check
          checked={s.areaUnknown || s.area.includes(AREA_UNKNOWN)}
          disabled={s.area.includes(AREA_UNKNOWN)}
          onChange={(v) => patch({ areaUnknown: v })}
          label="동 미확인 장소 포함"
          note="고른 읍·면·동에 있을 수 있는 곳"
        />
      )}
      <fieldset className="fset fset--scroll">
        <legend className="fset__legend">읍·면·동(리는 읍·면으로 묶음)</legend>
        {areas.map((a) => (
          <Check key={a.code8} checked={s.area.includes(a.code8)} onChange={(v) => toggle(a.code8, v)} label={a.label} count={f.area[a.code8] ?? 0} />
        ))}
      </fieldset>
      {s.area.length > 0 && (
        <button type="button" className="linkbtn" onClick={() => patch({ area: [], areaUnknown: true })}>
          지역 선택 해제
        </button>
      )}
    </div>
  );
}

export function TypePanel({ s, patch, f, meta, withSegment }: { s: FilterState; patch: Patch; f: Facets; meta: Meta; withSegment?: boolean }) {
  const GROUP_RANK = { tour: 0, food: 1, parking: 2 } as const;
  const cats = meta.categories
    .filter((c) => s.type === 'all' || c.group === s.type)
    .sort((a, b) => GROUP_RANK[a.group] - GROUP_RANK[b.group] || collator.compare(a.label, b.label));
  return (
    <div className="fpanel__content">
      {withSegment && <TypeSegment value={s.type} counts={f.type} onChange={(t) => patch({ type: t, cat: [] })} />}
      {(s.type === 'food' || s.type === 'all') && (
        <Check
          checked={s.fs}
          onChange={(v) => patch({ fs: v, ...(v ? {} : { type: 'food' as TypeFilter }) })}
          label="식품접객업 인허가 업소 포함"
          count={s.type === 'food' ? (s.fs ? f.type.food : f.fsOff) : undefined}
        />
      )}
      <fieldset className="fset">
        <legend className="fset__legend">세부 분류(하나라도 맞으면)</legend>
        {cats.map((c) => (
          <Check
            key={c.concept}
            checked={s.cat.includes(c.concept)}
            onChange={(v) => patch({ cat: v ? [...s.cat, c.concept] : s.cat.filter((x) => x !== c.concept) })}
            label={c.label}
            count={f.cat[c.concept] ?? 0}
          />
        ))}
      </fieldset>
    </div>
  );
}

export function filterSummary(k: 'type' | 'area' | 'pet' | 'acc' | 'parking', s: FilterState, meta: Meta): string {
  if (k === 'pet') return s.pet ? `반려동물: ${s.pet === 'only' && s.petScope === 'all' ? '전 구역만' : MODE_LABEL.pet[s.pet]}` : '반려동물';
  if (k === 'acc') return s.acc ? `무장애: ${MODE_LABEL.acc[s.acc]}${s.accItems.length ? ` · 항목 ${s.accItems.length}` : ''}` : '무장애';
  if (k === 'parking') return s.parking ? `주차: ${MODE_LABEL.parking[s.parking]}` : '주차';
  if (k === 'area') {
    if (!s.area.length) return '지역';
    const names = s.area.map((c) => (c === AREA_UNKNOWN ? '동 미확인' : meta.areas.find((a) => a.code8 === c)?.label ?? c));
    return `지역: ${names.slice(0, 2).join(', ')}${names.length > 2 ? ` 외 ${names.length - 2}` : ''}`;
  }
  const parts = [] as string[];
  if (s.cat.length) parts.push(`분류 ${s.cat.length}`);
  if (!s.fs) parts.push('식품접객업 제외');
  return parts.length ? `세부: ${parts.join(' · ')}` : '세부 분류';
}

/** 데스크톱 칩 + 아래로 열리는 패널. Esc·바깥 클릭으로 닫고, 열리면 첫 선택지로, 닫으면 칩으로 초점. */
export function FilterChip({ id, label, applied, open, onToggle, children }: { id: string; label: string; applied: boolean; open: boolean; onToggle: (open: boolean) => void; children: ReactNode }) {
  const chip = useRef<HTMLButtonElement>(null);
  const panel = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const first = panel.current?.querySelector<HTMLElement>('input:checked, input, button');
    first?.focus();
    const onDoc = (e: MouseEvent) => {
      if (!panel.current?.contains(e.target as Node) && !chip.current?.contains(e.target as Node)) onToggle(false);
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.stopPropagation();
        onToggle(false);
        chip.current?.focus();
      }
    };
    document.addEventListener('mousedown', onDoc);
    document.addEventListener('keydown', onKey, true);
    return () => {
      document.removeEventListener('mousedown', onDoc);
      document.removeEventListener('keydown', onKey, true);
    };
  }, [open]);
  return (
    <div className="fchip-wrap">
      <button
        ref={chip}
        type="button"
        className={`fchip${applied ? ' is-applied' : ''}${open ? ' is-open' : ''}`}
        aria-expanded={open}
        aria-controls={`fp-${id}`}
        onClick={() => onToggle(!open)}
      >
        <span>{label}</span>
        <ChevronDown size={16} aria-hidden />
      </button>
      {open && (
        <div ref={panel} id={`fp-${id}`} className="fpanel" role="dialog" aria-label={label}>
          {children}
        </div>
      )}
    </div>
  );
}

export function FilterBar({ s, patch, f, meta }: { s: FilterState; patch: Patch; f: Facets; meta: Meta }) {
  const [open, setOpen] = useState<string | null>(null);
  const toggle = (k: string) => (o: boolean) => setOpen(o ? k : null);
  const n = activeFilterCount(s);
  return (
    <div className="filterbar" role="toolbar" aria-label="필터">
      <TypeSegment value={s.type} counts={f.type} onChange={(t) => patch({ type: t, cat: [], fs: t === 'food' ? s.fs : true })} />
      <FilterChip id="type" label={filterSummary('type', s, meta)} applied={s.cat.length > 0 || !s.fs} open={open === 'type'} onToggle={toggle('type')}>
        <TypePanel s={s} patch={patch} f={f} meta={meta} />
      </FilterChip>
      <FilterChip id="area" label={filterSummary('area', s, meta)} applied={s.area.length > 0} open={open === 'area'} onToggle={toggle('area')}>
        <AreaPanel s={s} patch={patch} f={f} meta={meta} />
      </FilterChip>
      <FilterChip id="pet" label={filterSummary('pet', s, meta)} applied={!!s.pet} open={open === 'pet'} onToggle={toggle('pet')}>
        <PetPanel s={s} patch={patch} f={f} />
      </FilterChip>
      <FilterChip id="acc" label={filterSummary('acc', s, meta)} applied={!!s.acc} open={open === 'acc'} onToggle={toggle('acc')}>
        <AccPanel s={s} patch={patch} f={f} meta={meta} />
      </FilterChip>
      <FilterChip id="parking" label={filterSummary('parking', s, meta)} applied={!!s.parking} open={open === 'parking'} onToggle={toggle('parking')}>
        <ParkingPanel s={s} patch={patch} f={f} />
      </FilterChip>
      {n > 0 && (
        <button type="button" className="linkbtn filterbar__reset" onClick={() => patch(clearFilters(s))}>
          초기화
        </button>
      )}
    </div>
  );
}

/** 휴대폰·태블릿 전체 화면 필터 시트. 고르는 동안 건수만 바뀌고, "n곳 보기"를 눌러야 적용된다. */
export function FilterSheet({ s, meta, places, accFields, onApply, onClose }: { s: FilterState; meta: Meta; places: PlaceSummary[]; accFields: string[]; onApply: (s: FilterState) => void; onClose: () => void }) {
  const [draft, setDraft] = useState<FilterState>(s);
  const patch: Patch = (p) => setDraft((d) => ({ ...d, ...p }));
  const f = useMemo(() => computeFacets(places, draft, accFields), [places, draft, accFields]);
  const count = useMemo(() => applyFilters(places, draft).results.length, [places, draft]);
  const dialog = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const prev = document.activeElement as HTMLElement | null;
    dialog.current?.querySelector<HTMLElement>('button, input')?.focus();
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && onClose();
    document.addEventListener('keydown', onKey);
    document.body.classList.add('no-scroll');
    return () => {
      document.removeEventListener('keydown', onKey);
      document.body.classList.remove('no-scroll');
      prev?.focus();
    };
  }, []);
  return (
    <div className="sheet" role="dialog" aria-modal="true" aria-label="필터" ref={dialog}>
      <div className="sheet__head">
        <button type="button" className="iconbtn" onClick={onClose} aria-label="필터 닫기">
          <X size={20} aria-hidden />
        </button>
        <h2 className="sheet__title">필터</h2>
        <button type="button" className="linkbtn" onClick={() => setDraft(clearFilters(draft))}>
          모두 지우기
        </button>
      </div>
      <div className="sheet__body">
        <section className="sheet__sec">
          <h3 className="sheet__h">유형</h3>
          <TypePanel s={draft} patch={patch} f={f} meta={meta} withSegment />
        </section>
        <section className="sheet__sec">
          <h3 className="sheet__h">지역</h3>
          <AreaPanel s={draft} patch={patch} f={f} meta={meta} />
        </section>
        <section className="sheet__sec">
          <h3 className="sheet__h">반려동물</h3>
          <PetPanel s={draft} patch={patch} f={f} />
        </section>
        <section className="sheet__sec">
          <h3 className="sheet__h">무장애</h3>
          <AccPanel s={draft} patch={patch} f={f} meta={meta} />
        </section>
        <section className="sheet__sec">
          <h3 className="sheet__h">주차</h3>
          <ParkingPanel s={draft} patch={patch} f={f} />
        </section>
      </div>
      <div className="sheet__foot">
        <span className="sr-only" aria-live="polite">
          조건에 맞는 장소 {fmt(count)}곳
        </span>
        <button type="button" className="btn btn--solid btn--block" onClick={() => onApply(draft)}>
          {fmt(count)}곳 보기
        </button>
      </div>
    </div>
  );
}

export function FilterButton({ count, onClick }: { count: number; onClick: () => void }) {
  return (
    <button type="button" className={`fchip${count ? ' is-applied' : ''}`} onClick={onClick} aria-haspopup="dialog">
      <SlidersHorizontal size={16} aria-hidden />
      <span>필터{count ? ` ${count}` : ''}</span>
    </button>
  );
}

export function SortMenu({ value, onChange }: { value: 'default' | 'name'; onChange: (v: 'default' | 'name') => void }) {
  const [tip, setTip] = useState(false);
  const id = useId();
  return (
    <div className="sortmenu">
      <label className="sr-only" htmlFor={`${id}-s`}>
        정렬
      </label>
      <select id={`${id}-s`} className="select" value={value} onChange={(e) => onChange(e.target.value as 'default' | 'name')}>
        <option value="default">기본순</option>
        <option value="name">이름순</option>
      </select>
      <button type="button" className="iconbtn" aria-label="정렬 기준" aria-expanded={tip} aria-controls={`${id}-tip`} onClick={() => setTip((t) => !t)}>
        <Info size={16} aria-hidden />
      </button>
      {tip && (
        <div id={`${id}-tip`} className="sortmenu__tip" role="note">
          <p>
            <b>기본순</b>: ① ‘먼저’로 고른 조건에 맞는 개수가 많은 순 ② 관광정보 장소 → 식품접객업 업소 → 주차장 ③ 이름 가나다순(문장부호 무시)
          </p>
          <p>
            <b>이름순</b>: 이름 가나다순. 거리순은 좌표계가 확인되지 않은 장소가 섞여 있어 두지 않았습니다.
          </p>
        </div>
      )}
    </div>
  );
}

export function ScopeNotice({ meta }: { meta: Meta }) {
  const s = meta.scope;
  const head =
    meta.dataset === 'sample'
      ? `표본 ${fmt(s.places)}곳(관광정보 ${fmt(s.tourapi)} · 식품접객업 ${fmt(s.foodservice)} · 공영주차장 ${fmt(s.parking)})`
      : `관광정보 ${fmt(s.tourapi)}곳 · 식품접객업 ${fmt(s.foodservice)}곳 · 공영주차장 ${fmt(s.parking)}곳 기준`;
  return (
    <p className="scope">
      {head} · 계약 v{meta.contract_version} ·{' '}
      <Link className="link" to="/guide#scope">
        범위 안내
      </Link>
    </p>
  );
}

export function ActiveFilterChips({ s, meta, patch }: { s: FilterState; meta: Meta; patch: Patch }) {
  const chips: { key: string; label: string; clear: Partial<FilterState> }[] = [];
  if (s.type !== 'all') chips.push({ key: 'type', label: `유형: ${TYPE_LABEL[s.type]}`, clear: { type: 'all', cat: [], fs: true } });
  if (s.cat.length || !s.fs) chips.push({ key: 'cat', label: filterSummary('type', s, meta), clear: { cat: [], fs: true } });
  if (s.area.length) chips.push({ key: 'area', label: filterSummary('area', s, meta), clear: { area: [], areaUnknown: true } });
  if (s.pet) chips.push({ key: 'pet', label: filterSummary('pet', s, meta), clear: { pet: '', petScope: '' } });
  if (s.acc) chips.push({ key: 'acc', label: filterSummary('acc', s, meta), clear: { acc: '', accItems: [] } });
  if (s.parking) chips.push({ key: 'parking', label: filterSummary('parking', s, meta), clear: { parking: '' } });
  if (s.bbox) chips.push({ key: 'bbox', label: '지도 영역', clear: { bbox: null } });
  if (!chips.length) return null;
  return (
    <ul className="activechips" aria-label="적용된 필터">
      {chips.map((c) => (
        <li key={c.key}>
          <button type="button" className="activechip" onClick={() => patch(c.clear)} aria-label={`${c.label} 지우기`}>
            <span>{c.label}</span>
            <X size={14} aria-hidden />
          </button>
        </li>
      ))}
    </ul>
  );
}
