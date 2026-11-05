// 상태 5종의 시각 언어(블루프린트 8.1·9.2, 핸드오프 6.5). 원의 채움 정도 = 알고 있는 정도.
// 기호는 장식이 아니라 의미지만, 옆 문구가 상태를 말하므로 기호는 aria-hidden으로 숨긴다.
import { useId, useState, type ReactNode } from 'react';
import type { Status } from '../data/types';
import { STATUS_NAME, STATUSES } from '../domain/conditions';
import { fmt } from '../domain/labels';

const CLS: Record<Status, string> = {
  MET: 'met',
  NOT_MET: 'notmet',
  INDETERMINATE: 'indet',
  NO_INFORMATION: 'noinfo',
  NOT_COLLECTED: 'notcol',
};

/** Lucide circle-check(채움)·circle-x·contrast·circle·circle-dashed와 같은 24격자 도형. */
export function StatusGlyph({ status, size = 16 }: { status: Status; size?: number }) {
  const common = { width: size, height: size, viewBox: '0 0 24 24', 'aria-hidden': true, focusable: false } as const;
  const cls = `glyph glyph--${CLS[status]}`;
  switch (status) {
    case 'MET':
      return (
        <svg {...common} className={cls}>
          <circle cx="12" cy="12" r="10" fill="currentColor" stroke="currentColor" strokeWidth="2" />
          <path d="m8.5 12.2 2.4 2.4 4.6-4.8" fill="none" stroke="#fff" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      );
    case 'NOT_MET':
      return (
        <svg {...common} className={cls} fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
          <circle cx="12" cy="12" r="10" />
          <path d="m15 9-6 6M9 9l6 6" />
        </svg>
      );
    case 'INDETERMINATE':
      return (
        <svg {...common} className={cls} fill="none" stroke="currentColor" strokeWidth="2">
          <circle cx="12" cy="12" r="10" />
          <path d="M12 2a10 10 0 0 0 0 20z" fill="currentColor" stroke="none" />
        </svg>
      );
    case 'NO_INFORMATION':
      return (
        <svg {...common} className={cls} fill="none" stroke="currentColor" strokeWidth="2">
          <circle cx="12" cy="12" r="10" />
        </svg>
      );
    case 'NOT_COLLECTED':
      return (
        <svg {...common} className={cls} fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
          <path d="M10.1 2.182a10 10 0 0 1 3.8 0M13.9 21.818a10 10 0 0 1-3.8 0M17.609 3.721a10 10 0 0 1 2.69 2.7M2.182 13.9a10 10 0 0 1 0-3.8M20.279 17.609a10 10 0 0 1-2.7 2.69M21.818 10.1a10 10 0 0 1 0 3.8M3.721 6.391a10 10 0 0 1 2.7-2.69M6.391 20.279a10 10 0 0 1-2.69-2.7" />
        </svg>
      );
  }
}

/** 카드의 상태 줄: 기호 + 13px/500 짧은 문구. 정보 없음·미수집 문구는 보조색. */
export function ConditionBadge({ status, text }: { status: Status; text: string }) {
  return (
    <span className={`badge badge--${CLS[status]}`}>
      <StatusGlyph status={status} />
      <span>{text}</span>
    </span>
  );
}

export function StatusName({ status }: { status: Status }) {
  return (
    <span className={`badge badge--${CLS[status]}`}>
      <StatusGlyph status={status} />
      <span>{STATUS_NAME[status]}</span>
    </span>
  );
}

/** 검증 표시: 13px 회색 테두리, 색 없음(블루프린트 8.5). */
export function VerificationTag({ children }: { children: ReactNode }) {
  return <span className="vtag">{children}</span>;
}

/** 분포 막대(블루프린트 9.2): 가로 누적 막대 하나, 앎의 정도 순, 1% 미만도 최소 2px, 범례·직접 건수·표 보기. */
export function StatusDistributionBar({
  title,
  denominator,
  counts,
  note,
}: {
  title: string;
  denominator: number;
  counts: Record<Status, number>;
  note?: string;
}) {
  const id = useId();
  const [table, setTable] = useState(false);
  const [tip, setTip] = useState<Status | null>(null);
  const total = STATUSES.reduce((s, k) => s + (counts[k] ?? 0), 0);
  const pct = (n: number) => (total ? `${((100 * n) / total).toFixed(1)}%` : '0%');
  const segs = STATUSES.filter((k) => (counts[k] ?? 0) > 0);
  return (
    <figure className="dist" aria-labelledby={`${id}-t`}>
      <figcaption id={`${id}-t`} className="dist__title">
        <span>{title}</span>
        <span className="dist__denom">적용 대상 {fmt(denominator)}곳</span>
      </figcaption>
      {!table && (
        <>
          <div className="dist__bar" role="img" aria-label={segs.map((k) => `${STATUS_NAME[k]} ${fmt(counts[k])}곳`).join(', ')}>
            {segs.map((k) => (
              <button
                key={k}
                type="button"
                className={`dist__seg dist__seg--${CLS[k]}`}
                style={{ flexGrow: counts[k], minWidth: 2 }}
                aria-label={`${STATUS_NAME[k]} ${fmt(counts[k])}곳(${pct(counts[k])})`}
                onMouseEnter={() => setTip(k)}
                onMouseLeave={() => setTip(null)}
                onFocus={() => setTip(k)}
                onBlur={() => setTip(null)}
              />
            ))}
          </div>
          <p className="dist__tip" aria-live="polite">
            {tip ? `${STATUS_NAME[tip]} ${fmt(counts[tip])}곳(${pct(counts[tip])})` : ' '}
          </p>
          <ul className="dist__legend">
            {STATUSES.map((k) => (
              <li key={k} className={counts[k] ? '' : 'is-zero'}>
                <StatusGlyph status={k} />
                <span>{STATUS_NAME[k]}</span>
                <span className="num">{fmt(counts[k] ?? 0)}곳</span>
              </li>
            ))}
          </ul>
        </>
      )}
      {table && (
        <table className="table table--compact">
          <thead>
            <tr>
              <th scope="col">상태</th>
              <th scope="col" className="num">
                건수
              </th>
              <th scope="col" className="num">
                비율
              </th>
            </tr>
          </thead>
          <tbody>
            {STATUSES.map((k) => (
              <tr key={k}>
                <td>
                  <StatusName status={k} />
                </td>
                <td className="num">{fmt(counts[k] ?? 0)}곳</td>
                <td className="num">{pct(counts[k] ?? 0)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <div className="dist__foot">
        {note && <span className="muted">{note}</span>}
        <button type="button" className="linkbtn" onClick={() => setTable((t) => !t)} aria-pressed={table}>
          {table ? '막대로 보기' : '표로 보기'}
        </button>
      </div>
    </figure>
  );
}
