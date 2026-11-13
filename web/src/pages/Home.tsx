// 홈 /(블루프린트 6.1, 핸드오프 5.1). 화면의 숫자는 모두 meta.json에서 온다. 실시간 지도 없음.
import { Link, useNavigate } from 'react-router';
import { api } from '../data/client';
import { useMeta, usePlaces, useResource } from '../data/hooks';
import type { DatasetRow, HomeData, Meta, PlaceDetail } from '../data/types';
import { STATUS_MEANING, STATUSES, accCopy, parkingCopy, petCopy } from '../domain/conditions';
import { areaText, fmt } from '../domain/labels';
import { Footer, Header, SampleBanner, SkipLinks } from '../components/AppShell';
import { ErrorState, LoadingState } from '../components/Common';
import { ImageWithLicense } from '../components/Detail';
import { HeaderSearch } from '../components/HeaderSearch';
import { PlaceStatusLines, sourceLine } from '../components/PlaceCard';
import { RelationHub } from '../components/RelationHub';
import { ConditionBadge, StatusName, VerificationTag } from '../components/Status';

function monthText(dates: string[]): string {
  const ms = [...new Set(dates.filter(Boolean).map((d) => d.slice(0, 7)))].sort();
  if (!ms.length) return '';
  const f = (m: string) => `${m.slice(0, 4)}년 ${Number(m.slice(5, 7))}월`;
  return ms.length === 1 ? `${f(ms[0])} 수집` : `${f(ms[0])}~${f(ms[ms.length - 1])} 수집`;
}

function ConditionCard({ d, big }: { d: PlaceDetail; big?: boolean }) {
  return (
    <Link to={`/places/${encodeURIComponent(d.place_id)}`} className={`condcard${big ? ' condcard--big' : ''}`}>
      <p className="condcard__name">{d.name}</p>
      {big && (
        <p className="condcard__meta">
          {d.category.label} · {areaText(d.area)}
        </p>
      )}
      <ul className="condcard__rows">
        {d.cond.PET_ACCOMPANY && <li><ConditionBadge status={d.cond.PET_ACCOMPANY.status} text={petCopy(d.cond.PET_ACCOMPANY).card} /></li>}
        {d.cond.ACCESSIBILITY && <li><ConditionBadge status={d.cond.ACCESSIBILITY.summary} text={accCopy(d.cond.ACCESSIBILITY).card} /></li>}
        {d.cond.PUBLIC_PARKING_WITHIN_300M && (
          <li><ConditionBadge status={d.cond.PUBLIC_PARKING_WITHIN_300M.status} text={parkingCopy(d.cond.PUBLIC_PARKING_WITHIN_300M).card} /></li>
        )}
      </ul>
      {big && <p className="condcard__src">{sourceLine(d)} · 출처와 근거는 상세에서</p>}
    </Link>
  );
}

function Hero({ meta, home }: { meta: Meta; home: HomeData }) {
  const navigate = useNavigate();
  const places = usePlaces();
  const h = home.hero;
  const s = meta.dataset === 'sample' ? meta.full_scope : meta.scope;
  const when = monthText(Object.values(meta.retrieved_at));
  return (
    <section className="hero" id="hero" aria-labelledby="hero-h">
      <div className="wrap hero__grid">
        <div className="hero__text">
          <h1 id="hero-h" className="hero__h1">군산 관광지·음식점·공영주차장 지도</h1>
          <p className="hero__lead">
            반려동물 동반, 무장애 안내, 300m 안 공영주차장 후보를 장소마다 원천 자료와 함께 보여 줍니다. 확인되지 않은 정보는 확인되지 않았다고 적습니다.
          </p>
          <HeaderSearch
            variant="hero"
            places={places.data}
            query=""
            onSubmit={(q) => navigate(q ? `/places?q=${encodeURIComponent(q)}` : '/places')}
            onPick={(id) => navigate(`/places/${encodeURIComponent(id)}`)}
          />
          <p className="hero__fact">
            관광정보 {fmt(s.tourapi)}곳 · 식품접객업 {fmt(s.foodservice)}곳 · 공영주차장 {fmt(s.parking)}곳{when ? ` · ${when}` : ''}
          </p>
        </div>
        <div className="hero__media">
          {h.image ? (
            <div className="hero__photo">
              <ImageWithLicense image={h.image} name={h.name} />
              <ConditionCard d={h} />
            </div>
          ) : (
            // 사진을 쓸 수 없을 때(https 아님·이용 조건 판단 보류): 같은 자리를 장소 카드 큰 버전으로 바꾼다(블루프린트 6.1).
            <ConditionCard d={h} big />
          )}
        </div>
      </div>
    </section>
  );
}

function PlacesSection({ home }: { home: HomeData }) {
  const h = home.hero;
  const acc = h.conditions.filter((c) => c.condition.startsWith('ACCESSIBILITY.') && c.status === 'INDETERMINATE');
  return (
    <section className="hsec" id="places" aria-labelledby="places-h">
      <div className="wrap">
        <div className="hsec__head">
          <h2 id="places-h" className="hsec__h2">장소 목록과 상세 정보</h2>
          <p className="hsec__lead">
            목록에서 장소를 고르면 조건 상태와 원천 자료가 함께 열립니다. 정보가 없는 항목도 빼지 않고 보여 줍니다.{' '}
            <Link className="link" to="/guide">표시 기준 보기</Link>
          </p>
        </div>
        <div className="appframe" aria-label="앱 화면 예시(정지 화면)">
          <ul className="appframe__list">
            {home.frame.map((p) => (
              <li key={p.place_id} className="appframe__row">
                <Link to={`/places/${encodeURIComponent(p.place_id)}`} className="appframe__link">
                  <span className="appframe__name">{p.name}</span>
                  <span className="appframe__meta">{p.category.label} · {areaText(p.area)}</span>
                  <PlaceStatusLines p={p} />
                </Link>
              </li>
            ))}
          </ul>
          <div className="appframe__detail" aria-hidden="true">
            <p className="appframe__dname">{h.name}</p>
            <p className="appframe__meta">{h.category.label} · {areaText(h.area)}</p>
            <PlaceStatusLines p={h} />
            <p className="appframe__sub">무장애 안내 원문</p>
            <ul className="appframe__acc">
              {acc.map((c) => (
                <li key={c.condition}>{c.observations?.find((o) => o.raw_value)?.raw_value}</li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </section>
  );
}

function StatusSection({ home, meta }: { home: HomeData; meta: Meta }) {
  const ex = new Map(home.status_examples.map((e) => [e.status, e]));
  const example = (s: (typeof STATUSES)[number]) => {
    const e = ex.get(s);
    if (!e) return '';
    if (!e.place_id) {
      const n = Object.values(meta.status_counts).reduce((a, c) => a + (c[s] ?? 0), 0);
      return `현재 ${fmt(n)}곳`;
    }
    if (s === 'MET') return `${e.name} · 반려동물 ${e.qualifier === 'ALL_AREAS' ? '전 구역' : '일부 구역'} 동반 가능`;
    if (s === 'INDETERMINATE') return `${e.name} · 인허가 자료 표기 “${e.raw_values?.[0] ?? ''}”, 뜻 확인 전`;
    if (s === 'NO_INFORMATION') return `${e.name} · 반려동물 자료 없음`;
    return `${e.name} · 반려동물 정보를 조회하지 않음`;
  };
  return (
    <section className="hsec hsec--alt" id="status" aria-labelledby="status-h">
      <div className="wrap">
        <h2 id="status-h" className="hsec__h2">정보 상태 다섯 가지</h2>
        <p className="hsec__lead">조회하지 않은 것과 조회했지만 없는 것을 다르게 표시합니다.</p>
        <ul className="rows">
          {STATUSES.map((s) => (
            <li key={s} className="rows__row">
              <span className="rows__state"><StatusName status={s} /></span>
              <span className="rows__mean">{STATUS_MEANING[s]}</span>
              <span className="rows__ex muted">{example(s)}</span>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}

function LinksSection({ home }: { home: HomeData }) {
  return (
    <section className="hsec" id="links" aria-labelledby="links-h">
      <div className="wrap hsec__split">
        <div>
          <h2 id="links-h" className="hsec__h2">관광지에 연결된 자료</h2>
          <p className="hsec__lead">같은 콘텐츠 ID로 이어진 무장애·반려동물 자료는 실선으로, 좌표로 찾은 공영주차장 후보는 점선으로 그립니다.</p>
          <ul className="legendlist">
            <li><span className="lgline" aria-hidden /> 실선: 식별자 규칙으로 확정</li>
            <li><span className="lgline lgline--dash" aria-hidden /> 점선: 후보</li>
            <li><span className="lgdot" aria-hidden /> 점선 원: 조회 안 함·원천에 없음</li>
          </ul>
          <Link className="link" to={`/places/${encodeURIComponent(home.links_place.place_id)}`}>{home.links_place.name} 상세</Link>
        </div>
        <RelationHub d={home.links_place} width={560} height={340} />
      </div>
    </section>
  );
}

function SourcesSection() {
  const res = useResource('datasets', api.datasets);
  return (
    <section className="hsec" id="sources" aria-labelledby="sources-h">
      <div className="wrap">
        <h2 id="sources-h" className="hsec__h2">공공데이터 6종</h2>
        <p className="hsec__lead">장소는 아래 원천에서만 가져옵니다. 이용 조건이 확인되지 않은 자료는 그대로 표시합니다.</p>
        {res.status === 'ready' ? (
          <ul className="rows rows--sources">
            {res.data.rows.filter((r: DatasetRow) => r.place_registered || r.gunsan_count !== null).map((r) => (
              <li key={r.dataset_id} className="rows__row">
                <span className="rows__state">{r.title}</span>
                <span>{r.provider}</span>
                <span className="nowrap">수집일 {r.retrieved_at}</span>
                <span className="num">군산 {r.gunsan_count === null ? '—' : fmt(r.gunsan_count)}</span>
                <span>
                  {r.license} {r.license_status === 'unconfirmed' && <VerificationTag>확인 필요</VerificationTag>}
                </span>
              </li>
            ))}
          </ul>
        ) : res.status === 'error' ? (
          <ErrorState error={res.error} onRetry={res.retry} />
        ) : (
          <LoadingState rows={3} />
        )}
        <Link className="link" to="/data/datasets">데이터셋 전체 보기</Link>
      </div>
    </section>
  );
}

export default function HomePage() {
  const meta = useMeta();
  const home = useResource<HomeData>('home', api.home);
  return (
    <div className="shell shell--home">
      <SkipLinks links={[{ href: '#main', label: '본문으로 건너뛰기' }]} />
      <Header variant="home" />
      <SampleBanner />
      <main id="main" tabIndex={-1}>
        {meta.status === 'error' ? (
          <div className="wrap"><ErrorState error={meta.error} onRetry={meta.retry} /></div>
        ) : home.status === 'error' ? (
          <div className="wrap"><ErrorState error={home.error} onRetry={home.retry} /></div>
        ) : !meta.data || !home.data ? (
          <div className="wrap"><LoadingState /></div>
        ) : (
          <>
            <Hero meta={meta.data} home={home.data} />
            <PlacesSection home={home.data} />
            <StatusSection home={home.data} meta={meta.data} />
            <LinksSection home={home.data} />
            <SourcesSection />
            <section className="hsec hsec--close" aria-labelledby="close-h">
              <div className="wrap">
                <h2 id="close-h" className="hsec__h2">조건에 맞는 군산 장소</h2>
                <p className="hsec__lead">반려동물·무장애·주차 조건을 고르면 해당 정보가 있는 곳부터 보여 줍니다.</p>
                <Link to="/places" className="btn btn--solid btn--lg">장소 찾기</Link>
              </div>
            </section>
          </>
        )}
      </main>
      <Footer />
    </div>
  );
}
