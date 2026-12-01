// 장소 이름 입력과 제안 목록(핸드오프 6.1, 블루프린트 7.1). role=combobox, 제안은 listbox, ↑↓·Enter·Esc.
import { useEffect, useId, useMemo, useRef, useState, type KeyboardEvent } from 'react';
import { Search, X } from 'lucide-react';
import type { PlaceSummary } from '../data/types';
import { areaText } from '../domain/labels';
import { splitMatch, suggest, type Suggestion } from '../domain/search';

const GROUP_LABEL = { tour: '관광지', food: '음식점', parking: '주차장' } as const;

export function HeaderSearch({
  places,
  query,
  variant,
  onSubmit,
  onPick,
  autoFocus,
  placeholder,
}: {
  places: PlaceSummary[] | undefined;
  query: string;
  variant: 'hero' | 'header';
  onSubmit: (q: string) => void;
  onPick: (placeId: string) => void;
  autoFocus?: boolean;
  /** 코스 추천 모드에서 같은 검색창을 문장 입력으로 쓸 때만 바꾼다. 없으면 원래 문구. */
  placeholder?: string;
}) {
  const id = useId();
  const [value, setValue] = useState(query);
  const [debounced, setDebounced] = useState(query);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const input = useRef<HTMLInputElement>(null);
  useEffect(() => setValue(query), [query]);
  useEffect(() => {
    const t = window.setTimeout(() => setDebounced(value), 300);
    return () => window.clearTimeout(t);
  }, [value]);
  const items: Suggestion[] = useMemo(() => (places && debounced.trim() ? suggest(places, debounced) : []), [places, debounced]);
  useEffect(() => setActive(-1), [items]);
  // 제안이 있을 때만 목록을 연다. 여행 문장(코스 추천)을 칠 때 "일치하는 장소 없음"이 계속 뜨지 않게.
  const showList = open && value.trim().length > 0 && debounced === value && items.length > 0;

  const pick = (s: Suggestion) => {
    setOpen(false);
    onPick(s.place.place_id);
  };
  const onKey = (e: KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      setOpen(true);
      setActive((a) => Math.min(items.length - 1, a + 1));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setActive((a) => Math.max(-1, a - 1));
    } else if (e.key === 'Escape') {
      if (open) {
        e.preventDefault();
        e.stopPropagation();
        setOpen(false);
      }
    } else if (e.key === 'Enter') {
      e.preventDefault();
      if (showList && active >= 0 && items[active]) pick(items[active]);
      else {
        setOpen(false);
        onSubmit(value.trim());
      }
    }
  };

  let lastGroup = '';
  return (
    <form
      className={`hsearch hsearch--${variant}`}
      role="search"
      onSubmit={(e) => {
        e.preventDefault();
        setOpen(false);
        onSubmit(value.trim());
      }}
    >
      <label htmlFor={`${id}-in`} className={variant === 'hero' ? 'hsearch__label' : 'sr-only'}>
        장소 이름
      </label>
      <div className="hsearch__row">
        <div className="hsearch__field">
          <Search size={18} aria-hidden className="hsearch__icon" />
          <input
            ref={input}
            id={`${id}-in`}
            className="hsearch__input"
            type="text"
            inputMode="search"
            enterKeyHint="search"
            autoComplete="off"
            spellCheck={false}
            placeholder={placeholder ?? (variant === 'header' ? '장소 이름' : '예: 경암동 철길마을')}
            value={value}
            role="combobox"
            aria-expanded={showList}
            aria-controls={`${id}-list`}
            aria-autocomplete="list"
            aria-activedescendant={showList && active >= 0 ? `${id}-o${active}` : undefined}
            autoFocus={autoFocus}
            onChange={(e) => {
              setValue(e.target.value);
              setOpen(true);
            }}
            onFocus={() => setOpen(true)}
            onBlur={() => window.setTimeout(() => setOpen(false), 150)}
            onKeyDown={onKey}
          />
          {value && (
            <button
              type="button"
              className="hsearch__clear"
              aria-label="검색어 지우기"
              onClick={() => {
                setValue('');
                input.current?.focus();
                if (query) onSubmit('');
              }}
            >
              <X size={16} aria-hidden />
            </button>
          )}
        </div>
        {variant === 'hero' && (
          <button type="submit" className="btn btn--solid hsearch__submit">
            장소 찾기
          </button>
        )}
      </div>
      <div className="hsearch__pop" hidden={!showList}>
        <ul id={`${id}-list`} role="listbox" aria-label="장소 제안" className="hsearch__list">
          {items.map((s, i) => {
            const g = s.match === 'address' ? '주소 일치' : GROUP_LABEL[s.place.category.group];
            const head = g !== lastGroup ? g : '';
            lastGroup = g;
            const parts = splitMatch(s.place.name, debounced);
            return (
              <li
                key={s.place.place_id}
                id={`${id}-o${i}`}
                role="option"
                aria-selected={i === active}
                className={`hsearch__opt${i === active ? ' is-active' : ''}`}
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => pick(s)}
                onMouseEnter={() => setActive(i)}
              >
                {head && <span className="hsearch__group" aria-hidden>{head}</span>}
                <span className="hsearch__name">
                  {parts ? (
                    <>
                      {parts[0]}
                      <b>{parts[1]}</b>
                      {parts[2]}
                    </>
                  ) : (
                    s.place.name
                  )}
                </span>
                <span className="hsearch__meta">
                  {s.place.category.label} · {areaText(s.place.area)}
                  {s.match === 'address' ? ` · ${s.place.address.text}` : ''}
                </span>
              </li>
            );
          })}
        </ul>
      </div>
    </form>
  );
}
