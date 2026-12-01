// 앱 틀(핸드오프 6.1): 헤더 64/56 고정·불투명·아래 1px 선, 표본 묶음 안내, 푸터.
import type { ReactNode } from 'react';
import { Link, NavLink, useLocation, useNavigate } from 'react-router';
import { CONFIG } from '../config';
import { api } from '../data/client';
import { usePlaces } from '../data/hooks';
import { HeaderSearch } from './HeaderSearch';

export type ShellVariant = 'home' | 'explore' | 'data' | 'doc';

function Wordmark() {
  return (
    <Link to="/" className="wordmark" aria-label={`${CONFIG.serviceName} 홈`}>
      <span className="wordmark__jdt">JDT</span>
      <span className="wordmark__place">군산</span>
    </Link>
  );
}

function MainNav() {
  const { pathname } = useLocation();
  return (
    <nav className="mainnav" aria-label="주 메뉴">
      <NavLink to="/data" className={() => `mainnav__link${pathname.startsWith('/data') ? ' is-current' : ''}`}
        aria-current={pathname.startsWith('/data') ? 'page' : undefined}>
        데이터
      </NavLink>
      <NavLink to="/guide" className={({ isActive }) => `mainnav__link${isActive ? ' is-current' : ''}`}>
        표시 기준
      </NavLink>
    </nav>
  );
}

export function SampleBanner() {
  if (api.dataset !== 'sample') return null;
  return (
    <div className="samplebar" role="note">
      <span>표본 16곳으로 보는 중(XML·JSON-LD 표본과 같은 장소)</span>
      <a className="link" href="/?dataset=full">
        전체 데이터로 돌아가기
      </a>
    </div>
  );
}

export function SkipLinks({ links }: { links: { href: string; label: string }[] }) {
  return (
    <div className="skiplinks">
      {links.map((l) => (
        <a key={l.href} href={l.href} className="skiplink">
          {l.label}
        </a>
      ))}
    </div>
  );
}

export function Header({ variant, query = '', onSearch, placeholder }: { variant: ShellVariant; query?: string; onSearch?: (q: string) => void; placeholder?: string }) {
  const navigate = useNavigate();
  const places = usePlaces();
  const explore = variant === 'explore';
  return (
    <header className={`appheader appheader--${variant}`}>
      <div className="appheader__in">
        <Wordmark />
        {explore ? (
          <div className="appheader__search">
            <HeaderSearch
              variant="header"
              places={places.data}
              query={query}
              placeholder={placeholder}
              onSubmit={(q) => (onSearch ? onSearch(q) : navigate(q ? `/places?q=${encodeURIComponent(q)}` : '/places'))}
              onPick={(id) => navigate(`/places/${encodeURIComponent(id)}`)}
            />
          </div>
        ) : (
          <MainNav />
        )}
        <div className="appheader__end">
          {explore ? (
            <MainNav />
          ) : (
            <Link to="/places" className="btn btn--solid btn--header">
              장소 찾기
            </Link>
          )}
        </div>
      </div>
    </header>
  );
}

export function Footer() {
  return (
    <footer className="footer">
      <div className="wrap footer__cols">
        <div>
          <p className="footer__head">서비스</p>
          <ul>
            <li><Link className="link" to="/places">장소 찾기</Link></li>
            <li><Link className="link" to="/data">데이터</Link></li>
            <li><Link className="link" to="/guide">표시 기준</Link></li>
          </ul>
        </div>
        <div>
          <p className="footer__head">데이터</p>
          <ul>
            <li><Link className="link" to="/data/datasets">데이터셋</Link></li>
            <li><Link className="link" to="/data/links">연결 관계</Link></li>
            <li><Link className="link" to="/data/formats">표현 비교</Link></li>
          </ul>
        </div>
        <div>
          <p className="footer__head">출처</p>
          <ul>
            <li><Link className="link" to="/data/datasets">공공데이터 6종 목록</Link></li>
            <li><Link className="link" to="/guide#license">출처와 이용 조건</Link></li>
          </ul>
        </div>
      </div>
      <div className="wrap footer__legal">
        <span>{CONFIG.serviceName} · 2026</span>
        <span>
          사진 한국관광공사 TourAPI(공공누리) · 지도{' '}
          {CONFIG.map.attribution.map((a, i) => (
            <span key={a.href}>
              {i > 0 && ' '}
              <a className="link link--quiet" href={a.href} target="_blank" rel="noopener noreferrer">
                {a.label}
              </a>
            </span>
          ))}
        </span>
      </div>
    </footer>
  );
}

/** 문서형 화면(홈 제외 데이터·표시 기준·원천 데이터)의 틀. */
export function PageShell({ variant, children, skip = true }: { variant: ShellVariant; children: ReactNode; skip?: boolean }) {
  return (
    <div className={`shell shell--${variant}`}>
      {skip && <SkipLinks links={[{ href: '#main', label: '본문으로 건너뛰기' }]} />}
      <Header variant={variant} />
      <SampleBanner />
      <main id="main" tabIndex={-1} className="shell__main">
        {children}
      </main>
      <Footer />
    </div>
  );
}
