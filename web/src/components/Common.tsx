// 공용 조각: 링크·버튼·복사·상태 화면(블루프린트 8.6, 핸드오프 6.8).
import { useEffect, useState, type ReactNode } from 'react';
import { ArrowUpRight, Copy } from 'lucide-react';
import { Link } from 'react-router';
import type { DataError } from '../data/client';

export function ExternalLink({ href, children, className = 'link' }: { href: string; children: ReactNode; className?: string }) {
  return (
    <a className={className} href={href} target="_blank" rel="noopener noreferrer">
      {children}
      <ArrowUpRight size={14} aria-hidden className="link__ext" />
      <span className="sr-only">(새 탭)</span>
    </a>
  );
}

export function CopyButton({ text, label = '복사', className = 'btn btn--outline btn--sm' }: { text: string; label?: string; className?: string }) {
  const [done, setDone] = useState(false);
  useEffect(() => {
    if (!done) return;
    const t = window.setTimeout(() => setDone(false), 1600);
    return () => window.clearTimeout(t);
  }, [done]);
  return (
    <button
      type="button"
      className={className}
      onClick={() => {
        navigator.clipboard?.writeText(text).then(
          () => setDone(true),
          () => setDone(false),
        );
      }}
    >
      <Copy size={16} aria-hidden />
      <span>{done ? '복사했습니다' : label}</span>
    </button>
  );
}

export function Mono({ children, copy }: { children: string; copy?: boolean }) {
  return (
    <span className="mono-wrap">
      <code className="mono">{children}</code>
      {copy && <CopyButton text={children} label="복사" className="iconbtn" />}
    </span>
  );
}

/** 300ms 안에 끝나면 틀을 보이지 않는다. 반짝이는 효과 없음(블루프린트 8.6). */
export function LoadingState({ label = '불러오는 중입니다.', rows = 6 }: { label?: string; rows?: number }) {
  const [show, setShow] = useState(false);
  useEffect(() => {
    const t = window.setTimeout(() => setShow(true), 300);
    return () => window.clearTimeout(t);
  }, []);
  return (
    <div className="loading" role="status" aria-live="polite">
      <span className="sr-only">{label}</span>
      {show &&
        Array.from({ length: rows }, (_, i) => (
          <div key={i} className="skeleton" aria-hidden>
            <span />
            <span />
            <span />
          </div>
        ))}
    </div>
  );
}

export function ErrorState({ error, onRetry, title }: { error?: DataError; onRetry?: () => void; title?: string }) {
  const version = error?.kind === 'version';
  return (
    <div className="state state--error" role="alert">
      <p className="state__title">{title ?? (version ? error?.message : '장소 자료를 불러오지 못했습니다.')}</p>
      {!version && error && <p className="muted">{error.message}</p>}
      {onRetry && !version && (
        <button type="button" className="btn btn--outline" onClick={onRetry}>
          다시 시도
        </button>
      )}
    </div>
  );
}

export function EmptyState({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="state" role="status">
      <p className="state__title">{title}</p>
      {children}
    </div>
  );
}

export function NotFoundState({ what = '이 장소를 찾을 수 없습니다' }: { what?: string }) {
  return (
    <div className="state" role="alert">
      <p className="state__title">{what}</p>
      <Link className="link" to="/places">
        장소 찾기로 가기
      </Link>
    </div>
  );
}

export function Section({ title, id, children, className = '' }: { title: string; id?: string; children: ReactNode; className?: string }) {
  return (
    <section className={`dsec ${className}`} aria-labelledby={id ? `${id}-h` : undefined} id={id}>
      <h2 className="dsec__title" id={id ? `${id}-h` : undefined}>
        {title}
      </h2>
      {children}
    </section>
  );
}

export function shortHash(h: string, n = 12): string {
  return h ? `${h.slice(0, n)}…` : '';
}
