// 데이터 영역 /data/*(블루프린트 6.4·11장, 핸드오프 5.5~5.9). 메뉴와 라우팅은 기능 등록부(meta.features)만 읽는다.
import { useMemo, useState, type ReactNode } from 'react';
import { Link, NavLink, Outlet, useLocation, useNavigate, useOutletContext, useParams, useSearchParams } from 'react-router';
import { api } from '../data/client';
import { PHONE, useMedia, useMeta, useResource } from '../data/hooks';
import type {
  BuildInfo, CandidateRow, ColumnRow, Coverage, DatasetRow, EvaluationRow, FeatureEntry, FieldMapRow, FormatDoc, FormatsIndex, Meta, NearbyRow,
  Quality, SourceLinkRow, Status,
} from '../data/types';
import { CONDITION_NAME, STATUSES } from '../domain/conditions';
import { LINK_STATE_LABEL, SOURCE_LABEL, fmt } from '../domain/labels';
import { PageShell } from '../components/AppShell';
import { CodePane } from '../components/CodePane';
import { ErrorState, ExternalLink, LoadingState, NotFoundState, shortHash } from '../components/Common';
import { StatusDistributionBar, StatusName, VerificationTag } from '../components/Status';
import { TabPanel, Tabs } from '../components/Tabs';
import { conditionLabel } from './PlaceData';

const STATUS_ORDER = ['live', 'needs-data', 'planned'] as const;
const STATUS_TAG = { live: '사용 가능', 'needs-data': '자료 필요', planned: '예정' } as const;

function DataNav({ features }: { features: FeatureEntry[] }) {
  const phone = useMedia('(max-width: 1023.98px)');
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const groups = STATUS_ORDER.map((s) => ({ s, items: features.filter((f) => f.status === s) })).filter((g) => g.items.length);
  if (phone) {
    return (
      <label className="datanav-select">
        <span className="sr-only">데이터 화면 고르기</span>
        <select className="select select--block" value={pathname} onChange={(e) => navigate(e.target.value)}>
          <option value="/data">데이터 홈</option>
          {groups.map((g) => (
            <optgroup key={g.s} label={STATUS_TAG[g.s]}>
              {g.items.map((f) => (
                <option key={f.id} value={f.route}>
                  {f.label}
                  {f.stage ? ` (${f.stage})` : ''}
                </option>
              ))}
            </optgroup>
          ))}
        </select>
      </label>
    );
  }
  return (
    <nav className="datanav" aria-label="데이터 메뉴">
      <NavLink end to="/data" className={({ isActive }) => `datanav__link${isActive ? ' is-current' : ''}`}>
        데이터 홈
      </NavLink>
      {groups.map((g) => (
        <div key={g.s} className="datanav__group">
          <p className="datanav__head">{STATUS_TAG[g.s]}</p>
          {g.items.map((f) => (
            <NavLink key={f.id} to={f.route} className={({ isActive }) => `datanav__link${isActive ? ' is-current' : ''}${f.status === 'planned' ? ' is-planned' : ''}`}>
              {f.label}
              {f.stage && <span className="datanav__stage">{f.stage}</span>}
            </NavLink>
          ))}
        </div>
      ))}
    </nav>
  );
}

export function DataLayout() {
  const meta = useMeta();
  return (
    <PageShell variant="data">
      <div className="datalayout">
        {meta.data && <DataNav features={meta.data.features} />}
        <div className="datalayout__main">
          {meta.status === 'error' ? <ErrorState error={meta.error} onRetry={meta.retry} /> : meta.data ? <Outlet context={meta.data} /> : <LoadingState />}
        </div>
      </div>
    </PageShell>
  );
}

function PageTitle({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="ptitle">
      <h1 className="title">{title}</h1>
      {children && <p className="lead-sm">{children}</p>}
    </div>
  );
}

export function DataHome() {
  const m = useOutletContext<Meta>();
  const build = useResource<BuildInfo>('build', api.build);
  return (
    <>
      <PageTitle title="데이터">원천 자료, 연결 관계, XML·JSON-LD 표현과 검증 결과를 확인합니다.</PageTitle>
      <p className="versionline">
        계약 v{m.contract_version} · 데이터 생성 {build.data ? build.data.generated_at.replace('T', ' ').slice(0, 16) : '…'} · 매니페스트{' '}
        <code className="mono">{shortHash(m.contract_manifest_sha256)}</code> · 화면 데이터 <code className="mono">{m.dataset === 'sample' ? '표본' : '전체'}</code>
      </p>
      <ul className="toolcards">
        {STATUS_ORDER.flatMap((s) => m.features.filter((f) => f.status === s)).map((f) => (
          <li key={f.id}>
            <Link to={f.route} className={`toolcard${f.status === 'planned' ? ' toolcard--planned' : ''}`}>
              <span className="toolcard__name">{f.label}</span>
              <span className="vtag">{f.status === 'planned' ? `예정 ${f.stage}` : STATUS_TAG[f.status]}</span>
              <span className="toolcard__desc">{FEATURE_DESC[f.id] ?? f.purpose ?? ''}</span>
            </Link>
          </li>
        ))}
      </ul>
    </>
  );
}

const FEATURE_DESC: Record<string, string> = {
  datasets: '공공데이터 7종의 제공기관·이용 조건·수집일·건수',
  links: '같은 콘텐츠 ID 연결, 동일 장소 후보, 매칭 평가, 300m 근접 주차',
  formats: 'XML과 JSON-LD 표본 16곳의 필드 대응과 원본 줄',
  coverage: '조건 31개의 적용 대상과 상태별 건수',
  columns: '정제·정규화 파일의 컬럼 명세(한글 이름·검증 상태)',
  quality: '계약·산출물·P4·XML·JSON-LD 검사 기록과 보유율·공식 검증률',
};

// ───────────────────── 데이터셋 ─────────────────────
export function DatasetsPage() {
  const res = useResource('datasets', api.datasets);
  const phone = useMedia(PHONE);
  const [open, setOpen] = useState<string | null>(null);
  return (
    <>
      <PageTitle title="데이터셋">카탈로그(data/metadata/datasets.csv) 7행 그대로입니다. 이용 조건은 원문을 그대로 둡니다.</PageTitle>
      {res.status === 'error' && <ErrorState error={res.error} onRetry={res.retry} />}
      {res.status === 'loading' && <LoadingState rows={4} />}
      {res.status === 'ready' &&
        (phone ? (
          <ul className="dscards">
            {res.data.rows.map((r) => (
              <li key={r.dataset_id} className="dscard">
                <p className="dscard__name">{r.title}</p>
                <p className="muted">{r.provider} · 수집일 {r.retrieved_at}</p>
                <p>건수 {fmt(Number(r.row_count))}{r.gunsan_count !== null ? ` · 군산 범위 ${fmt(r.gunsan_count)}` : ''}</p>
                <p>이용 조건: {r.license} {r.license_status === 'unconfirmed' && <VerificationTag>확인 필요</VerificationTag>}</p>
                {!r.place_registered && <VerificationTag>장소 미등록</VerificationTag>}
                <details className="evidence evidence--plain"><summary>비고</summary><p className="prewrap">{r.notes}</p></details>
              </li>
            ))}
          </ul>
        ) : (
          <div className="tablewrap">
            <table className="table">
              <thead>
                <tr>
                  <th scope="col">데이터셋</th>
                  <th scope="col">제공기관</th>
                  <th scope="col">받는 방식</th>
                  <th scope="col">이용 조건</th>
                  <th scope="col">수집일</th>
                  <th scope="col" className="num">건수</th>
                  <th scope="col">연결키</th>
                  <th scope="col"><span className="sr-only">비고</span></th>
                </tr>
              </thead>
              <tbody>
                {res.data.rows.map((r: DatasetRow) => (
                  <DatasetRowView key={r.dataset_id} r={r} open={open === r.dataset_id} onToggle={() => setOpen(open === r.dataset_id ? null : r.dataset_id)} />
                ))}
              </tbody>
            </table>
          </div>
        ))}
    </>
  );
}

function DatasetRowView({ r, open, onToggle }: { r: DatasetRow; open: boolean; onToggle: () => void }) {
  return (
    <>
      <tr>
        <td>
          {r.title}
          <br />
          <code className="mono muted">{r.dataset_id}</code> {!r.place_registered && <VerificationTag>장소 미등록</VerificationTag>}
        </td>
        <td>{r.provider}</td>
        <td>
          {r.api_or_file}
          {r.portal_href && (
            <>
              <br />
              <ExternalLink href={r.portal_href}>포털</ExternalLink> {r.portal_status === 'unconfirmed' && <VerificationTag>확인 필요</VerificationTag>}
            </>
          )}
        </td>
        <td>
          {r.license} {r.license_status === 'unconfirmed' && <VerificationTag>확인 필요</VerificationTag>}
        </td>
        <td className="nowrap">{r.retrieved_at}</td>
        <td className="num">
          {fmt(Number(r.row_count))}
          {r.gunsan_count !== null && <span className="muted"><br />군산 {fmt(r.gunsan_count)}</span>}
        </td>
        <td><code className="mono">{r.linking_keys}</code></td>
        <td>
          <button type="button" className="linkbtn" aria-expanded={open} onClick={onToggle}>
            비고
          </button>
        </td>
      </tr>
      {open && (
        <tr className="row-detail">
          <td colSpan={8}>
            <p className="prewrap">{r.notes}</p>
            <p className="muted">군산 범위 건수 근거: {r.gunsan_count_basis}</p>
          </td>
        </tr>
      )}
    </>
  );
}

// ───────────────────── 연결 관계 ─────────────────────
const LINK_TABS = [
  { id: 'source', label: '원천 연결' },
  { id: 'identity', label: '동일 장소 후보' },
  { id: 'evaluation', label: '매칭 평가' },
  { id: 'nearby', label: '주차 근접' },
];

export function LinksPage() {
  const [params, setParams] = useSearchParams();
  const tab = LINK_TABS.some((t) => t.id === params.get('tab')) ? params.get('tab')! : 'source';
  return (
    <>
      <PageTitle title="연결 관계">상태 이름은 한 가지 쉬운 말로 통일하고, 원래 코드는 마지막 열에 그대로 둡니다. 사람 검토 입력은 없습니다.</PageTitle>
      <Tabs tabs={LINK_TABS} value={tab} label="연결 관계 종류" onChange={(t) => setParams(t === 'source' ? {} : { tab: t }, { replace: true })} />
      <TabPanel id={tab}>
        {tab === 'source' && <SourceLinksTab />}
        {tab === 'identity' && <IdentityTab />}
        {tab === 'evaluation' && <EvaluationTab />}
        {tab === 'nearby' && <NearbyTab />}
      </TabPanel>
    </>
  );
}

function placeLink(id: string, name: string | null) {
  return name ? (
    <Link className="link" to={`/places/${encodeURIComponent(id)}`}>
      {name}
    </Link>
  ) : (
    <code className="mono">{id}</code>
  );
}

function SourceLinksTab() {
  const res = useResource('links:source', () => api.links<{ rows: SourceLinkRow[] }>('source-links'));
  const [src, setSrc] = useState<'all' | 'accessibility' | 'pettour'>('all');
  if (res.status !== 'ready') return res.status === 'error' ? <ErrorState error={res.error} onRetry={res.retry} /> : <LoadingState rows={3} />;
  const rows = res.data.rows.filter((r) => src === 'all' || r.source === src);
  const c = (s: string) => res.data.rows.filter((r) => r.source === s).length;
  return (
    <>
      <div className="seg-inline" role="group" aria-label="원천별">
        {(['all', 'accessibility', 'pettour'] as const).map((s) => (
          <button key={s} type="button" className={`chipbtn${src === s ? ' is-on' : ''}`} aria-pressed={src === s} onClick={() => setSrc(s)}>
            {s === 'all' ? `전체 ${fmt(res.data.rows.length)}` : `${SOURCE_LABEL[s]} ${fmt(c(s))}`}
          </button>
        ))}
      </div>
      <div className="tablewrap">
        <table className="table">
          <thead>
            <tr><th scope="col">장소</th><th scope="col">원천 레코드</th><th scope="col">근거</th><th scope="col">상태</th><th scope="col">원래 코드</th></tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.source_record_key}>
                <td>{placeLink(r.place_id, r.place_name)}</td>
                <td>{SOURCE_LABEL[r.source]} · {r.record_name}<br /><code className="mono">{r.source_record_key}</code></td>
                <td>{r.evidence}</td>
                <td>{LINK_STATE_LABEL.SHARED_CONTENT_ID}</td>
                <td><code className="mono">{r.link_basis} · {r.decision_source}</code></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}

function IdentityTab() {
  const res = useResource('links:identity', () => api.links<{ rows: CandidateRow[] }>('identity-candidates'));
  const [sel, setSel] = useState<string | null>(null);
  if (res.status !== 'ready') return res.status === 'error' ? <ErrorState error={res.error} onRetry={res.retry} /> : <LoadingState rows={3} />;
  const rows = [...res.data.rows].sort((a, b) => (a.ambiguous === 'Y' ? 0 : 1) - (b.ambiguous === 'Y' ? 0 : 1) || a.candidate_id.localeCompare(b.candidate_id));
  const cur = rows.find((r) => r.candidate_id === sel) ?? null;
  return (
    <div className="linkview">
      <div className="tablewrap">
        <table className="table table--select">
          <thead>
            <tr><th scope="col">양쪽 레코드</th><th scope="col">근거</th><th scope="col">신뢰 등급</th><th scope="col">모호</th><th scope="col">결정 · 검토</th><th scope="col">원래 코드</th></tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.candidate_id} className={sel === r.candidate_id ? 'is-on' : ''}>
                <td>
                  <button type="button" className="linkbtn" onClick={() => setSel(r.candidate_id)} aria-pressed={sel === r.candidate_id}>
                    {r.left_name ?? r.left_record} ↔ {r.right_name ?? r.right_record}
                  </button>
                </td>
                <td>이름 유사도 {r.name_similarity} · {r.distance_m}m</td>
                <td>{r.confidence_grade}</td>
                <td>{r.ambiguous === 'Y' ? '모호' : '—'}</td>
                <td>{LINK_STATE_LABEL.IDENTITY_CANDIDATE}</td>
                <td><code className="mono">{r.identity_decision} · {r.legacy_mapping_status}</code></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <aside className="evpanel" aria-live="polite">
        {cur ? (
          <>
            <p className="evpanel__title">근거</p>
            <dl className="kvs">
              <div className="kv"><dt>왼쪽</dt><dd>{placeLink(cur.left_place_id, cur.left_name)} <code className="mono">{cur.left_record}</code></dd></div>
              <div className="kv"><dt>오른쪽</dt><dd>{placeLink(cur.right_place_id, cur.right_name)} <code className="mono">{cur.right_record}</code></dd></div>
              <div className="kv"><dt>방법</dt><dd><code className="mono">{cur.basis}</code> · {cur.legacy_method}</dd></div>
              <div className="kv"><dt>점수·거리</dt><dd>구형 점수 {cur.legacy_score} · 이름 유사도 {cur.name_similarity} · {cur.distance_m}m</dd></div>
              <div className="kv"><dt>구형 상태</dt><dd><code className="mono">{cur.legacy_mapping_status}</code> {cur.legacy_status_note}</dd></div>
              <div className="kv"><dt>결정</dt><dd><code className="mono">{cur.identity_decision}</code>(사람 검토 {cur.review_state === 'NOT_REVIEWED' ? '없음' : cur.review_state})</dd></div>
            </dl>
            <p className="muted">두 기록은 장소로 합치지 않았습니다. 검토 기록(match_reviews.csv)은 사람만 쓰며 지금은 빈 양식입니다.</p>
          </>
        ) : (
          <p className="muted">행을 고르면 양쪽 원천 레코드와 근거가 여기 나옵니다. 모호한 후보를 먼저 보입니다.</p>
        )}
      </aside>
    </div>
  );
}

function EvaluationTab() {
  const res = useResource('links:eval', () => api.links<{ rows: EvaluationRow[] }>('evaluations'));
  const [onlyNot, setOnlyNot] = useState(true);
  if (res.status !== 'ready') return res.status === 'error' ? <ErrorState error={res.error} onRetry={res.retry} /> : <LoadingState rows={3} />;
  const not = res.data.rows.filter((r) => r.evaluation_state === 'NOT_EVALUATED').length;
  const rows = res.data.rows.filter((r) => !onlyNot || r.evaluation_state === 'NOT_EVALUATED');
  return (
    <>
      <div className="seg-inline" role="group" aria-label="평가 상태">
        <button type="button" className={`chipbtn${onlyNot ? ' is-on' : ''}`} aria-pressed={onlyNot} onClick={() => setOnlyNot(true)}>평가 안 함 {fmt(not)}</button>
        <button type="button" className={`chipbtn${!onlyNot ? ' is-on' : ''}`} aria-pressed={!onlyNot} onClick={() => setOnlyNot(false)}>전체 {fmt(res.data.rows.length)}</button>
      </div>
      <div className="tablewrap">
        <table className="table">
          <thead><tr><th scope="col">대상 레코드</th><th scope="col">평가 상태</th><th scope="col">결과</th><th scope="col">방법</th><th scope="col">기록일 · 비고</th><th scope="col">원래 코드</th></tr></thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.evaluation_id}>
                <td>{placeLink(r.subject_place_id, r.subject_name)}<br /><code className="mono">{r.subject_record}</code></td>
                <td>{r.evaluation_state === 'NOT_EVALUATED' ? LINK_STATE_LABEL.NOT_EVALUATED : LINK_STATE_LABEL.EVALUATED}</td>
                <td>{r.outcome ? LINK_STATE_LABEL[r.outcome] ?? r.outcome : '—'}</td>
                <td><code className="mono">{r.method || '—'}</code></td>
                <td>{r.legacy_recorded_on || '—'}<br /><span className="muted">{r.note}</span></td>
                <td><code className="mono">{r.evaluation_state}{r.outcome ? ` · ${r.outcome}` : ''}</code></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}

function NearbyTab() {
  const res = useResource('links:nearby', () => api.links<{ rows: NearbyRow[]; constants: Record<string, string>; evidence_by_rank: Record<string, string> }>('parking-nearby'));
  const [page, setPage] = useState(0);
  const collator = useMemo(() => new Intl.Collator('ko', { ignorePunctuation: true, numeric: true }), []);
  const rows = useMemo(
    () => (res.data ? [...res.data.rows].sort((a, b) => collator.compare(a.subject_name ?? '', b.subject_name ?? '') || a.rank - b.rank) : []),
    [res.data, collator],
  );
  if (res.status !== 'ready') return res.status === 'error' ? <ErrorState error={res.error} onRetry={res.retry} /> : <LoadingState rows={3} />;
  const per = 100;
  const pages = Math.max(1, Math.ceil(rows.length / per));
  const cur = rows.slice(page * per, page * per + per);
  return (
    <>
      <p className="muted">
        {fmt(rows.length)}건 · 기준 장소 이름순 · 거리 계산: {res.data.constants.distance_method} · 상태 {LINK_STATE_LABEL.SPATIAL_NEARBY}
      </p>
      <div className="tablewrap">
        <table className="table">
          <thead><tr><th scope="col">기준 장소</th><th scope="col">주차장</th><th scope="col" className="num">순위</th><th scope="col" className="num">좌표 간 직선거리(좌표계 미확인)</th><th scope="col">원래 코드</th></tr></thead>
          <tbody>
            {cur.map((r) => (
              <tr key={r.relation_id}>
                <td>{placeLink(r.subject_place_id, r.subject_name)}</td>
                <td>{placeLink(r.object_place_id, r.object_name)}</td>
                <td className="num">{r.rank}</td>
                <td className="num">{r.distance_m}m</td>
                <td><code className="mono">{r.crs_status} · {r.relation_id}</code></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <nav className="pager" aria-label="쪽">
        <button type="button" className="btn btn--outline btn--sm" disabled={page === 0} onClick={() => setPage((p) => p - 1)}>이전</button>
        <span>{page + 1} / {pages}쪽</span>
        <button type="button" className="btn btn--outline btn--sm" disabled={page >= pages - 1} onClick={() => setPage((p) => p + 1)}>다음</button>
      </nav>
    </>
  );
}

// ───────────────────── 표현 비교 ─────────────────────
export function FormatsPage() {
  const [params, setParams] = useSearchParams();
  const idx = useResource<FormatsIndex>('formats:index', api.formatsIndex);
  const phone = useMedia('(max-width: 1023.98px)');
  const placeId = params.get('place') ?? idx.data?.places.find((p) => p.place_id === 'P-tourapi-2605528')?.place_id ?? idx.data?.places[0]?.place_id ?? null;
  const doc = useResource<FormatDoc>(placeId ? `format:${placeId}` : null, () => api.format(placeId!));
  const [row, setRow] = useState<number | null>(null);
  const [diffOnly, setDiffOnly] = useState(false);
  const [mtab, setMtab] = useState('map');
  if (idx.status === 'error') return <ErrorState error={idx.error} onRetry={idx.retry} />;
  if (idx.status === 'loading') return <LoadingState />;
  const d = doc.data;
  const rows: FieldMapRow[] = d ? d.field_map.filter((r) => !diffOnly || r.compare !== '같음') : [];
  const cur = row !== null && d ? d.field_map[row] : null;
  const v = d?.meta.validation;
  const panes = d && (
    <>
      <CodePane title="XML" file={d.meta.xml_file} snippets={d.xml} lang="xml" highlight={cur?.xml_lines ?? []} />
      <CodePane title="JSON-LD" file={d.meta.jsonld_file} snippets={d.jsonld} lang="json" highlight={cur?.jsonld_lines ?? []} emptyText="해당 요소 없음" />
    </>
  );
  const table = d && (
    <div className="tablewrap">
      <table className="table table--select fieldmap">
        <thead><tr><th scope="col">정보</th><th scope="col">XML</th><th scope="col">JSON-LD</th><th scope="col">비교</th></tr></thead>
        <tbody>
          {rows.map((r) => {
            const i = d.field_map.indexOf(r);
            return (
              <tr key={r.info} className={row === i ? 'is-on' : ''}>
                <td>
                  <button type="button" className="linkbtn" aria-pressed={row === i} onClick={() => { setRow(i); if (phone) setMtab(r.xml_lines.length ? 'xml' : 'jsonld'); }}>
                    {r.info}
                  </button>
                </td>
                <td><code className="mono">{r.xml}</code>{!r.xml_lines.length && r.compare !== 'JSON-LD에만' && <span className="muted"> · 이 장소에 없음</span>}</td>
                <td><code className="mono">{r.jsonld}</code></td>
                <td>{r.compare}{r.value_check && <span className="muted"> · {r.value_check}</span>}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
  return (
    <>
      <PageTitle title="표현 비교">같은 장소를 XML과 JSON-LD가 어떻게 담는지 비교합니다. 표본 파일에 있는 16곳만 고를 수 있습니다.</PageTitle>
      <div className="fmtbar">
        <label className="fmtbar__place">
          <span>장소</span>
          <select className="select" value={placeId ?? ''} onChange={(e) => { setRow(null); setParams({ place: e.target.value }, { replace: true }); }}>
            {idx.data.places.map((p) => (
              <option key={p.place_id} value={p.place_id}>{p.name} ({p.place_id})</option>
            ))}
          </select>
        </label>
        <label className="fopt fopt--inline">
          <input type="checkbox" checked={diffOnly} onChange={(e) => setDiffOnly(e.target.checked)} />
          <span>차이만 보기</span>
        </label>
      </div>
      {d && v && (
        <div className="fmtmeta">
          <p>
            <b>XML</b> 계약 v{d.meta.xml_contract_version} · 매니페스트 <code className="mono">{shortHash(d.meta.xml_manifest_sha256)}</code> · 네임스페이스 <code className="mono">{d.meta.xml_namespace}</code> ·{' '}
            {v.generated.xsd ? (
              <>
                XSD 검증 {v.generated.xsd === 'PASS' ? '통과' : '실패'}·DTD 검증 {v.generated.dtd === 'PASS' ? '통과' : '실패'}(화면 데이터 생성 때 lxml로 다시 검증)
              </>
            ) : (
              'XSD 검증 결과 미연결'
            )}
          </p>
          <p>
            <b>JSON-LD</b> 계약 버전 표기 없음 · context <code className="mono">{d.meta.jsonld_context}</code>{d.meta.jsonld_context_protected ? '(@protected)' : ''}
          </p>
          {v.logs.length > 0 && (
            <details className="evidence evidence--plain">
              <summary>검사 기록</summary>
              {v.logs.map((l) => (
                <p key={l.check_id}><code className="mono">{l.check_id}</code> {l.result} · {l.item} — <span className="muted">{l.detail}</span> <code className="mono muted">{l.log}</code></p>
              ))}
            </details>
          )}
        </div>
      )}
      {doc.status === 'loading' && <LoadingState rows={3} />}
      {doc.status === 'error' && <ErrorState error={doc.error} onRetry={doc.retry} />}
      {d &&
        (phone ? (
          <>
            <Tabs tabs={[{ id: 'map', label: '대응표' }, { id: 'xml', label: 'XML' }, { id: 'jsonld', label: 'JSON-LD' }]} value={mtab} onChange={setMtab} label="표현 비교 보기" />
            <TabPanel id={mtab}>
              {mtab === 'map' && table}
              {mtab === 'xml' && <CodePane title="XML" file={d.meta.xml_file} snippets={d.xml} lang="xml" highlight={cur?.xml_lines ?? []} />}
              {mtab === 'jsonld' && <CodePane title="JSON-LD" file={d.meta.jsonld_file} snippets={d.jsonld} lang="json" highlight={cur?.jsonld_lines ?? []} />}
            </TabPanel>
          </>
        ) : (
          <>
            <h2 className="dsec__title">필드 대응표</h2>
            {table}
            <div className="codepanes">{panes}</div>
          </>
        ))}
    </>
  );
}

// ───────────────────── 조건 집계 ─────────────────────
export function CoveragePage() {
  const meta = useMeta();
  const res = useResource<Coverage>('coverage', api.coverage);
  if (res.status !== 'ready' || !meta.data) return res.status === 'error' ? <ErrorState error={res.error} onRetry={res.retry} /> : <LoadingState />;
  const c = res.data;
  const pl = c.place_level;
  const acc = c.conditions.filter((r) => r.group === 'ACCESSIBILITY');
  const other = c.conditions.filter((r) => r.group !== 'ACCESSIBILITY');
  return (
    <>
      <PageTitle title="조건 집계">조건마다 적용 대상 수와 상태별 건수입니다. 주차장은 반려동물·무장애·근접 주차 조건의 적용 대상이 아닙니다.</PageTitle>
      <h2 className="dsec__title">장소 단위</h2>
      <div className="dists">
        {(['PET_ACCOMPANY', 'ACCESSIBILITY', 'PUBLIC_PARKING_WITHIN_300M', 'OPERATING_HOURS'] as const).map((k) => (
          <StatusDistributionBar
            key={k}
            title={`${CONDITION_NAME[k]}${k === 'ACCESSIBILITY' ? '(화면 요약)' : ''}`}
            denominator={pl[k].applicable_places}
            counts={pl[k].counts}
            note={pl[k].excluded_places ? `적용 대상 아님 ${fmt(pl[k].excluded_places)}곳(주차장)` : undefined}
          />
        ))}
      </div>
      <p className="muted">
        반려동물 충족의 구역: {Object.entries(c.pet_met_qualifiers).map(([q, n]) => `${q === 'ALL_AREAS' ? '전 구역' : '일부 구역'} ${n}`).join(' · ') || '없음'} · 출처 {c.source}
      </p>
      <h2 className="dsec__title">조건별(계약 판정 31개)</h2>
      <CoverageTable rows={[...other, ...acc]} meta={meta.data} />
    </>
  );
}

function CoverageTable({ rows, meta }: { rows: Coverage['conditions']; meta: Meta }) {
  return (
    <div className="tablewrap">
      <table className="table">
        <thead>
          <tr>
            <th scope="col">조건</th>
            <th scope="col" className="num">적용 대상</th>
            {STATUSES.map((s) => <th key={s} scope="col" className="num"><StatusName status={s} /></th>)}
            <th scope="col" className="num">적용 대상 아님</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.condition}>
              <td>{conditionLabel(r.condition, meta)}<br /><code className="mono muted">{r.condition}</code></td>
              <td className="num">{fmt(r.applicable_places)}</td>
              {STATUSES.map((s: Status) => <td key={s} className={`num${r.counts[s] ? '' : ' muted'}`}>{fmt(r.counts[s])}</td>)}
              <td className="num muted">{fmt(r.excluded_places)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

// ───────────────────── 컬럼 명세 ─────────────────────
export function ColumnsPage() {
  const res = useResource('columns', api.columns);
  const [ds, setDs] = useState('');
  const [q, setQ] = useState('');
  const sets = useMemo(() => (res.data ? [...new Set(res.data.rows.map((r) => r.dataset_id))] : []), [res.data]);
  if (res.status !== 'ready') return res.status === 'error' ? <ErrorState error={res.error} onRetry={res.retry} /> : <LoadingState />;
  const cur = ds || sets[0];
  const rows = res.data.rows.filter((r: ColumnRow) => r.dataset_id === cur && (!q || `${r.column_name} ${r.korean_name} ${r.description}`.toLowerCase().includes(q.toLowerCase())));
  return (
    <>
      <PageTitle title="컬럼 명세">
        <code className="mono">{res.data.source}</code>의 {fmt(res.data.rows.length)}행입니다. 검증 상태(확정·추정)를 함께 보입니다.
      </PageTitle>
      <div className="fmtbar">
        <label className="fmtbar__place">
          <span>파일</span>
          <select className="select" value={cur} onChange={(e) => setDs(e.target.value)}>
            {sets.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
        </label>
        <label className="fmtbar__place">
          <span>찾기</span>
          <input className="input" value={q} onChange={(e) => setQ(e.target.value)} placeholder="컬럼 이름·설명" />
        </label>
      </div>
      <div className="tablewrap">
        <table className="table">
          <thead><tr><th scope="col">컬럼</th><th scope="col">한글 이름</th><th scope="col">형식</th><th scope="col">연결키</th><th scope="col">원천 컬럼 · 처리</th><th scope="col">설명</th><th scope="col">검증 상태</th></tr></thead>
          <tbody>
            {rows.map((r) => (
              <tr key={`${r.dataset_id}-${r.column_order}-${r.column_name}`}>
                <td><code className="mono">{r.column_name}</code></td>
                <td>{r.korean_name}</td>
                <td>{r.logical_type}<br /><span className="muted">결측 {r.null_rate}</span></td>
                <td>{r.linking_key}</td>
                <td><code className="mono">{r.source_column}</code><br /><span className="muted">{r.transformation}</span></td>
                <td>{r.description}</td>
                <td><VerificationTag>{r.verification_status || '미기재'}</VerificationTag></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="muted">파일 {rows[0]?.file_path ?? ''} · 단계 {rows[0]?.stage ?? ''}</p>
    </>
  );
}

// ───────────────────── 품질·검증 ─────────────────────
export function QualityPage() {
  const res = useResource<Quality>('quality', api.quality);
  if (res.status !== 'ready') return res.status === 'error' ? <ErrorState error={res.error} onRetry={res.retry} /> : <LoadingState />;
  const qd = res.data;
  return (
    <>
      <PageTitle title="품질·검증">저장소에 남은 검사 기록입니다. 이 화면은 검사를 다시 실행하지 않습니다. 결과 옆에 기록 파일과 명령을 둡니다.</PageTitle>
      <h2 className="dsec__title">보유율과 공식 검증률</h2>
      <p className="muted">값이 있는 것(보유)과 공식 기준으로 확인한 것(검증)을 다른 열로 둡니다. K1 시군구 코드 보유는 장소별 식별이 아닙니다. 기록 {qd.k_metrics_path}</p>
      <div className="tablewrap">
        <table className="table">
          <thead><tr><th scope="col">데이터셋</th><th scope="col">연결키</th><th scope="col" className="num">보유율</th><th scope="col">보유 지표</th><th scope="col" className="num">공식 검증률</th><th scope="col">검증 지표</th></tr></thead>
          <tbody>
            {qd.k_metric_pairs.map((p) => (
              <tr key={`${p.dataset}-${p.key}`}>
                <td>{p.dataset}</td>
                <td>{p.key}</td>
                <td className="num">{p.holding ? `${p.holding.rate_pct}%` : '—'}<br /><span className="muted">{p.holding ? `${fmt(Number(p.holding.numerator))}/${fmt(Number(p.holding.denominator))}` : ''}</span></td>
                <td><code className="mono">{p.holding?.metric}</code><br /><span className="muted">{p.holding?.note}</span></td>
                <td className="num">{p.validation ? `${p.validation.rate_pct}%` : '—'}<br /><span className="muted">{p.validation ? `${fmt(Number(p.validation.numerator))}/${fmt(Number(p.validation.denominator))}` : ''}</span></td>
                <td>{p.validation_label}<br /><code className="mono">{p.validation?.metric}</code> <span className="muted">{p.validation?.note}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {qd.logs.map((lg) => {
        const counts = lg.rows.reduce<Record<string, number>>((a, r) => ({ ...a, [r.result]: (a[r.result] ?? 0) + 1 }), {});
        return (
          <section key={lg.id} className="logsec">
            <h2 className="dsec__title">{lg.title}</h2>
            <p className="muted">
              {Object.entries(counts).map(([k, n]) => `${k} ${n}`).join(' · ')} · 기록 <code className="mono">{lg.path}</code> · 명령 <code className="mono">{lg.command}</code> · SHA-256 <code className="mono">{shortHash(lg.sha256)}</code>
            </p>
            <details className="evidence evidence--plain">
              <summary>항목 {lg.rows.length}개 보기</summary>
              <div className="tablewrap">
                <table className="table table--compact">
                  <thead><tr><th scope="col">ID</th><th scope="col">항목</th><th scope="col">결과</th><th scope="col">내용</th></tr></thead>
                  <tbody>
                    {lg.rows.map((r) => (
                      <tr key={r.check_id}><td><code className="mono">{r.check_id}</code></td><td>{r.item}</td><td>{r.result}</td><td className="small">{r.detail}</td></tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </details>
          </section>
        );
      })}
    </>
  );
}

// ───────────────────── 예정 기능 ─────────────────────
/** 설명 페이지만 있다. 입력란·실행 버튼·결과 표·그래프 그림·대기열·"곧 제공" 배너를 두지 않는다(핸드오프 5.9). */
export function PlannedPage() {
  const { featureId = '' } = useParams();
  const meta = useMeta();
  const f = meta.data?.features.find((x) => x.route === `/data/${featureId}`);
  if (!meta.data) return <LoadingState />;
  if (!f) return <NotFoundState what="이 데이터 화면을 찾을 수 없습니다" />;
  if (f.status !== 'planned') return <NotFoundState what="이 화면은 데이터 메뉴에서 여세요" />;
  return (
    <article className="planned">
      <PageTitle title={f.label}>{f.purpose}</PageTitle>
      <p className="planned__state">
        <VerificationTag>예정 {f.stage}</VerificationTag> 아직 만들지 않았습니다.
      </p>
      <h2 className="dsec__title">필요한 것</h2>
      <ul className="bullets">
        {f.needs.map((n) => <li key={n}>{n}</li>)}
      </ul>
      {f.rule && <p className="note">{f.rule}</p>}
      <h2 className="dsec__title">역량 질문 예(질문만)</h2>
      <ul className="bullets">
        {(f.questions ?? []).map((q) => <li key={q}>“{q}”</li>)}
      </ul>
      {f.model && (
        <>
          <h2 className="dsec__title">따를 관계 모델(데이터 계약 6장)</h2>
          <div className="tablewrap">
            <table className="table table--compact">
              <thead><tr><th scope="col">클래스</th><th scope="col">뜻</th></tr></thead>
              <tbody>
                {Object.entries(f.model.classes).map(([k, v]) => <tr key={k}><td><code className="mono">{k}</code></td><td>{v}</td></tr>)}
              </tbody>
            </table>
          </div>
          <div className="tablewrap">
            <table className="table table--compact">
              <thead><tr><th scope="col">속성</th><th scope="col">정의역 → 치역</th><th scope="col">뜻</th></tr></thead>
              <tbody>
                {Object.entries(f.model.properties).map(([k, [d, r, v]]) => <tr key={k}><td><code className="mono">{k}</code></td><td><code className="mono">{d} → {r}</code></td><td>{v}</td></tr>)}
              </tbody>
            </table>
          </div>
          <ul className="bullets">
            {f.model.rules.map((r) => <li key={r}>{r}</li>)}
          </ul>
        </>
      )}
      <p>
        <Link className="link" to="/data">← 데이터 홈</Link>
      </p>
    </article>
  );
}
