// 장소 원천 데이터 /places/{place_id}/data(블루프린트 6.4, 핸드오프 5.4). 좌표·IRI·해시는 Mono와 복사 버튼.
import { useMemo } from 'react';
import { Link, useParams, useSearchParams } from 'react-router';
import { api } from '../data/client';
import { useMeta, useResource } from '../data/hooks';
import type { FormatDoc, Meta, PlaceDetail } from '../data/types';
import { CONDITION_NAME, STATUS_NAME } from '../domain/conditions';
import { CRS_LABEL, LEVEL_LABEL, LINK_STATE_LABEL, RESOLUTION_LABEL, SOURCE_LABEL, areaText, fmt } from '../domain/labels';
import { PageShell } from '../components/AppShell';
import { CodePane } from '../components/CodePane';
import { ErrorState, LoadingState, Mono, NotFoundState } from '../components/Common';
import { StatusName, VerificationTag } from '../components/Status';
import { TabPanel, Tabs } from '../components/Tabs';

const TABS = [
  { id: 'summary', label: '요약' },
  { id: 'records', label: '원천 레코드' },
  { id: 'observations', label: '조건 관측' },
  { id: 'relations', label: '관계' },
  { id: 'xml', label: 'XML' },
  { id: 'jsonld', label: 'JSON-LD' },
];

export function conditionLabel(name: string, meta: Meta): string {
  if (name.startsWith('ACCESSIBILITY.')) {
    const f = name.slice(14);
    const it = meta.acc_groups.flatMap((g) => g.items).find((i) => i.field === f);
    return `무장애 · ${it?.label ?? f}`;
  }
  return CONDITION_NAME[name] ?? name;
}

export default function PlaceDataPage() {
  const { placeId = '' } = useParams();
  const [params, setParams] = useSearchParams();
  const tab = TABS.some((t) => t.id === params.get('tab')) ? params.get('tab')! : 'summary';
  const meta = useMeta();
  const res = useResource<PlaceDetail>(`place:${placeId}`, () => api.place(placeId));
  const fmtRes = useResource<FormatDoc | null>(
    res.data?.formats.xml ? `fmt:${placeId}` : null,
    () => api.format(placeId),
  );
  return (
    <PageShell variant="data">
      <div className="wrap wrap--data">
        {res.status === 'loading' || !meta.data ? (
          <LoadingState rows={4} />
        ) : res.status === 'error' ? (
          res.error.kind === 'not-found' ? <NotFoundState /> : <ErrorState error={res.error} onRetry={res.retry} />
        ) : (
          <>
            <p className="crumbs">
              <Link className="link" to={`/places/${encodeURIComponent(placeId)}`}>
                ← {res.data.name}
              </Link>
            </p>
            <h1 className="title">{res.data.name} · 원천 데이터</h1>
            <p className="lead-sm muted">
              {res.data.category.label} · {areaText(res.data.area)} · <Mono>{res.data.place_id}</Mono>
            </p>
            <Tabs tabs={TABS} value={tab} label="원천 데이터 보기" onChange={(t) => setParams(t === 'summary' ? {} : { tab: t }, { replace: true })} />
            <TabPanel id={tab}>
              {tab === 'summary' && <SummaryTab d={res.data} />}
              {tab === 'records' && <RecordsTab d={res.data} />}
              {tab === 'observations' && <ObservationsTab d={res.data} meta={meta.data} />}
              {tab === 'relations' && <RelationsTab d={res.data} />}
              {(tab === 'xml' || tab === 'jsonld') &&
                (!res.data.formats.xml ? (
                  <p className="state__title">
                    이 장소의 {tab === 'xml' ? 'XML' : 'JSON-LD'} 조각은 화면 데이터에 넣지 않았습니다. 전체 파일(
                    <code className="mono">{tab === 'xml' ? 'data/xml/jdt_places_full.xml' : 'data/entities.json'}</code>)에는 있습니다. 표본 16곳은{' '}
                    <Link className="link" to="/data/formats">
                      표현 비교
                    </Link>
                    에서 볼 수 있습니다.
                  </p>
                ) : fmtRes.status === 'ready' && fmtRes.data ? (
                  <CodePane
                    title={tab === 'xml' ? 'XML' : 'JSON-LD'}
                    file={tab === 'xml' ? fmtRes.data.meta.xml_file : fmtRes.data.meta.jsonld_file}
                    snippets={tab === 'xml' ? fmtRes.data.xml : fmtRes.data.jsonld}
                    lang={tab === 'xml' ? 'xml' : 'json'}
                    highlight={[]}
                  />
                ) : fmtRes.status === 'error' ? (
                  <ErrorState error={fmtRes.error} onRetry={fmtRes.retry} />
                ) : (
                  <LoadingState rows={3} />
                ))}
            </TabPanel>
          </>
        )}
      </div>
    </PageShell>
  );
}

function SummaryTab({ d }: { d: PlaceDetail }) {
  return (
    <dl className="kvs kvs--wide">
      <div className="kv"><dt>place_id</dt><dd><Mono copy>{d.place_id}</Mono></dd></div>
      <div className="kv"><dt>IRI</dt><dd><Mono copy>{d.iri}</Mono> <VerificationTag>BASE 미정</VerificationTag></dd></div>
      <div className="kv"><dt>기준 원천 레코드</dt><dd><Mono>{d.source_records.find((r) => r.link_basis === 'ANCHOR')?.source_record_key ?? ''}</Mono></dd></div>
      <div className="kv"><dt>장소 상태</dt><dd><code className="mono">{d.place_status}</code></dd></div>
      <div className="kv"><dt>법정동 코드</dt><dd><Mono>{d.area.code || '(없음)'}</Mono> · {LEVEL_LABEL[d.area.level] ?? d.area.level} · {areaText(d.area)}</dd></div>
      <div className="kv">
        <dt>좌표</dt>
        <dd>
          {d.location ? (
            <>
              <Mono copy>{`${d.location.lat}, ${d.location.lng}`}</Mono> · {CRS_LABEL[d.location.crs]}
            </>
          ) : (
            '좌표 없음(routable N)'
          )}
        </dd>
      </div>
      <div className="kv"><dt>분류</dt><dd>{d.category.label} <code className="mono">{d.category.concept}</code></dd></div>
      <div className="kv"><dt>주소</dt><dd>{d.address.text || '(없음)'} <code className="mono">{d.address.type}</code></dd></div>
      {d.sample && <div className="kv"><dt>표본 선정 이유</dt><dd>{d.sample.reason}</dd></div>}
    </dl>
  );
}

function RecordsTab({ d }: { d: PlaceDetail }) {
  return (
    <div className="tablewrap">
      <table className="table">
        <thead>
          <tr>
            <th scope="col">원천</th>
            <th scope="col">데이터셋</th>
            <th scope="col">원천 ID</th>
            <th scope="col">정제 파일 · 행 ID · 행 해시</th>
            <th scope="col">생애 상태</th>
            <th scope="col">연결 근거</th>
          </tr>
        </thead>
        <tbody>
          {d.source_records.map((r) => (
            <tr key={r.source_record_key}>
              <td>{SOURCE_LABEL[r.source]}<br /><code className="mono">{r.source_record_key}</code></td>
              <td>{r.dataset_title}<br /><code className="mono">{r.dataset_id}</code></td>
              <td><code className="mono">{r.source_id}</code></td>
              <td>
                <code className="mono">{r.clean_file}</code> · <code className="mono">{r.clean_row_id}</code>
                <br />
                <Mono copy>{r.clean_row_sha1}</Mono> {r.row_hash_verified && <VerificationTag>행 해시 일치</VerificationTag>}
              </td>
              <td><code className="mono">{r.lifecycle}</code></td>
              <td>{r.link_basis === 'ANCHOR' ? '기준 원천' : LINK_STATE_LABEL.SHARED_CONTENT_ID}<br /><span className="muted">{r.evidence}</span></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function ObservationsTab({ d, meta }: { d: PlaceDetail; meta: Meta }) {
  const defaults = d.conditions.filter((c) => c.derived === 'default').length;
  return (
    <>
      <p className="muted">
        조건 {fmt(d.conditions.length)}개(적용 대상만) · 관측에서 나온 판정 {fmt(d.conditions.length - defaults)} · 관측 없음 · 기본 규칙 {fmt(defaults)}
      </p>
      <div className="tablewrap">
        <table className="table table--obs">
          <thead>
            <tr>
              <th scope="col">조건</th>
              <th scope="col">판정</th>
              <th scope="col">해소 규칙</th>
              <th scope="col" className="num">관측 수</th>
              <th scope="col">관측 ID · 원문 값</th>
            </tr>
          </thead>
          <tbody>
            {d.conditions.map((c) => {
              const obs = c.observations ?? [];
              return (
                <tr key={c.condition} className={c.derived === 'default' ? 'is-default' : ''}>
                  <td>{conditionLabel(c.condition, meta)}<br /><code className="mono">{c.condition}</code></td>
                  <td>
                    <StatusName status={c.status} />
                    <br />
                    <code className="mono">{c.reason}</code>
                    {c.qualifier && <> · <code className="mono">{c.qualifier}</code></>}
                  </td>
                  <td>{c.derived === 'default' ? '관측 없음 · 기본 규칙(NO_OBSERVATION)' : RESOLUTION_LABEL[c.resolution_rule] ?? c.resolution_rule}</td>
                  <td className="num">{obs.length}</td>
                  <td>
                    {obs.map((o) => (
                      <div key={o.observation_id} className="obsline">
                        <code className="mono">{o.observation_id}</code> <code className="mono muted">{o.source_record_key}</code>
                        {o.raw_value ? <span className="prewrap"> “{o.raw_value}”</span> : <span className="muted"> (원문 없음)</span>}
                      </div>
                    ))}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <p className="muted">상태 이름: {Object.values(STATUS_NAME).join(' · ')}</p>
    </>
  );
}

function RelationsTab({ d }: { d: PlaceDetail }) {
  const rows = useMemo(
    () => [
      ...d.source_records.filter((r) => r.link_basis === 'SHARED_CONTENT_ID').map((r) => ({ kind: LINK_STATE_LABEL.SHARED_CONTENT_ID, target: r.source_record_key, detail: r.evidence, code: 'SHARED_CONTENT_ID · ID_RULE' })),
      ...d.nearby_parking.map((n) => ({ kind: `근접 후보 ${n.rank}`, target: n.parking_name ?? n.parking_place_id, detail: `좌표 간 직선 ${n.distance_m}m(좌표계 미확인)`, code: `SPATIAL_NEARBY · ${n.relation_id}` })),
      ...d.parking_of.map((n) => ({ kind: `이 주차장을 후보 ${n.rank}로 둔 장소`, target: n.place_name ?? n.place_id, detail: `좌표 간 직선 ${n.distance_m}m(좌표계 미확인)`, code: `SPATIAL_NEARBY · ${n.relation_id}` })),
      ...d.identity.map((c) => ({ kind: LINK_STATE_LABEL.IDENTITY_CANDIDATE, target: c.other_name ?? c.other_record, detail: `이름 유사도 ${c.name_similarity}, ${c.distance_m}m · ${c.confidence_grade}${c.ambiguous === 'Y' ? ' · 모호' : ''}`, code: `${c.identity_decision} · ${c.candidate_id}` })),
      ...d.evaluations.map((e) => ({ kind: e.state === 'NOT_EVALUATED' ? LINK_STATE_LABEL.NOT_EVALUATED : '매칭 평가', target: e.subject_record, detail: e.note || e.method, code: `${e.state}${e.outcome ? ` · ${e.outcome}` : ''}` })),
    ],
    [d],
  );
  if (!rows.length) return <p className="muted">이 장소에 연결된 관계가 없습니다.</p>;
  return (
    <div className="tablewrap">
      <table className="table">
        <thead>
          <tr>
            <th scope="col">관계</th>
            <th scope="col">대상</th>
            <th scope="col">근거</th>
            <th scope="col">원래 코드</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>
              <td>{r.kind}</td>
              <td>{r.target}</td>
              <td>{r.detail}</td>
              <td><code className="mono">{r.code}</code></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
