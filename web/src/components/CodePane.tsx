// 코드 창(핸드오프 6.7 CodePane): Mono 13/20, 원본 파일 줄 번호, 조각 접기, 복사. 문법 색은 잉크·보조색·강조색 세 단계.
// 대응표 행을 고르면 해당 줄을 --g-alt 바탕으로 강조하고 창 안에서만 스크롤한다(페이지는 움직이지 않는다).
import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import type { Snippet } from '../data/types';
import { CopyButton } from './Common';

type Lang = 'xml' | 'json';

function tokenize(line: string, lang: Lang): ReactNode[] {
  const out: ReactNode[] = [];
  const re =
    lang === 'xml'
      ? /(<\/?[\w:.-]+|\/?>|<!--.*?-->|<\?.*?\?>|<!DOCTYPE[^>]*>)|([\w:.-]+)(=)("[^"]*")/g
      : /("(?:[^"\\]|\\.)*")(\s*:)?|([{}[\],])/g;
  let last = 0;
  let m: RegExpExecArray | null;
  let i = 0;
  while ((m = re.exec(line))) {
    if (m.index > last) out.push(line.slice(last, m.index));
    if (lang === 'xml') {
      if (m[1]) out.push(<span key={i++} className={m[1].startsWith('<!--') ? 'tk-muted' : 'tk-tag'}>{m[1]}</span>);
      else {
        out.push(<span key={i++} className="tk-muted">{m[2]}</span>);
        out.push(<span key={i++} className="tk-muted">{m[3]}</span>);
        out.push(m[4]);
      }
    } else if (m[1] && m[2]) {
      out.push(<span key={i++} className="tk-tag">{m[1]}</span>);
      out.push(<span key={i++} className="tk-muted">{m[2]}</span>);
    } else if (m[1]) {
      out.push(m[1]);
    } else {
      out.push(<span key={i++} className="tk-muted">{m[3]}</span>);
    }
    last = re.lastIndex;
  }
  if (last < line.length) out.push(line.slice(last));
  return out;
}

export function CodePane({
  title,
  file,
  snippets,
  lang,
  highlight,
  emptyText,
}: {
  title: string;
  file: string;
  snippets: Snippet[];
  lang: Lang;
  highlight: [number, number][];
  emptyText?: string;
}) {
  const pane = useRef<HTMLDivElement>(null);
  const [folded, setFolded] = useState<Set<number>>(new Set());
  const hl = useMemo(() => {
    const s = new Set<number>();
    for (const [a, b] of highlight) for (let n = a; n <= b; n++) s.add(n);
    return s;
  }, [highlight]);
  useEffect(() => {
    if (!highlight.length || !pane.current) return;
    const first = Math.min(...highlight.map((h) => h[0]));
    const el = pane.current.querySelector<HTMLElement>(`[data-line="${first}"]`);
    if (el) pane.current.scrollTo({ top: el.offsetTop - 24, behavior: 'auto' });
  }, [highlight]);
  const all = snippets.map((s) => s.text).join('\n…\n');
  return (
    <section className="codepane" aria-label={`${title} 코드`}>
      <div className="codepane__head">
        <p className="codepane__title">
          {title} <code className="mono muted">{file}</code>
        </p>
        <CopyButton text={all} label="복사" />
      </div>
      <div className="codepane__body" ref={pane} tabIndex={0} role="region" aria-label={`${title} 원본 조각(원본 파일 줄 번호)`}>
        {snippets.length === 0 && <p className="codepane__empty">{emptyText}</p>}
        {snippets.map((s, si) => {
          const lines = s.text.split('\n');
          const isFolded = folded.has(si);
          return (
            <div key={s.start} className="codepane__snip">
              {si > 0 && <div className="codepane__gap" aria-hidden>⋯</div>}
              {lines.length > 1 && (
                <button
                  type="button"
                  className="codepane__fold"
                  aria-expanded={!isFolded}
                  onClick={() =>
                    setFolded((f) => {
                      const n = new Set(f);
                      if (n.has(si)) n.delete(si);
                      else n.add(si);
                      return n;
                    })
                  }
                >
                  {isFolded ? `펼치기(${lines.length}줄)` : '접기'}
                </button>
              )}
              <pre className="codepane__pre">
                {(isFolded ? lines.slice(0, 1) : lines).map((ln, li) => {
                  const no = s.start + li;
                  return (
                    <span key={no} data-line={no} className={`codepane__line${hl.has(no) ? ' is-hl' : ''}`}>
                      <span className="codepane__no" aria-hidden>
                        {no}
                      </span>
                      <span className="codepane__code">{tokenize(ln, lang)}</span>
                      {'\n'}
                    </span>
                  );
                })}
              </pre>
            </div>
          );
        })}
      </div>
    </section>
  );
}
