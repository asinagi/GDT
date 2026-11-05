// 장소 상세(블루프린트 6.3, 핸드오프 5.3·6.6). 데스크톱 패널과 휴대폰·태블릿 전체 페이지가 같은 본문을 쓴다.
import { useEffect, useRef, useState, type ReactNode, type Ref } from 'react';
import { Link } from 'react-router';
import { ChevronLeft } from 'lucide-react';
import { CONFIG } from '../config';
import type { ConditionView, Meta, PlaceDetail, Status } from '../data/types';
import {
  ACC_FIXED_NOTE, ACC_ITEM_RULE, CONDITION_NAME, INDETERMINATE_SUBTITLE, PARKING_LIST_NOTE, STATUS_NAME, accCopy, hoursCopy,
  parkingCopy, parkingDistanceText, petCopy,
} from '../domain/conditions';
import {
  ADDR_TYPE_LABEL, ADDR_VALIDATION_LABEL, CRS_LABEL, LEVEL_LABEL, LICENSE_TYPE_LABEL, LINK_STATE_LABEL, RESOLUTION_LABEL,
  SOURCE_LABEL, SOURCE_LONG, SOURCE_ORDER, addressSearchable, areaText, fmt,
} from '../domain/labels';
import { CopyButton, ExternalLink, Section } from './Common';
import { RelationHub } from './RelationHub';
import { StatusGlyph, VerificationTag } from './Status';

export function SourceChips({ d }: { d: { sources: string[] } }) {
  const sorted = [...d.sources].sort((a, b) => SOURCE_ORDER.indexOf(a as never) - SOURCE_ORDER.indexOf(b as never));
  return (
    <ul className="srcchips" aria-label="붙은 원천">
      {sorted.map((s) => (
        <li key={s} className="srcchip">
          {SOURCE_LABEL[s as keyof typeof SOURCE_LABEL]}
        </li>
      ))}
    </ul>
  );
}

/** 원본 비율 틀, object-fit: contain, 캡션 없음. 라이선스가 없으면 그리지 않고, 실패하면 자리를 거둔다. */
export function ImageWithLicense({ image, name }: { image: PlaceDetail['image']; name: string }) {
  const [failed, setFailed] = useState(false);
  if (!image || !image.license_code || failed) return null;
  return (
    <div className={`photo${image.license_code === 'Type3' ? ' photo--type3' : ''}`}>
      <img src={image.url} alt={`${name} 대표 사진`} loading="lazy" decoding="async" referrerPolicy="no-referrer" onError={() => setFailed(true)} />
    </div>
  );
}

function obsList(c: ConditionView) {
  return c.observations ?? [];
}

/** 근거 펼침: 원문 값, 원천 이름과 레코드 키, 원천 필드, 사유, 해소 규칙, 관측 ID. 즉시 펼친다(높이 애니메이션 없음). */
export function EvidenceDisclosure({ c, meta, extra, label = '근거' }: { c: ConditionView; meta: Meta; extra?: ReactNode; label?: string }) {
  const obs = obsList(c);
  return (
    <details className="evidence">
      <summary>{label}</summary>
      <dl className="evidence__dl">
        {obs.map((o) => (
          <div key={o.observation_id} className="evidence__obs">
            {o.raw_value && (
              <div>
                <dt>원문</dt>
                <dd className="evidence__raw">“{o.raw_value}”</dd>
              </div>
            )}
            <div>
              <dt>원천</dt>
              <dd>
                {SOURCE_LONG[o.source_record_key.split(':')[0] as keyof typeof SOURCE_LONG] ?? o.source_record_key}{' '}
                <code className="mono">{o.source_record_key}</code>
                {o.source_field && (
                  <>
                    {' '}
                    · 필드 <code className="mono">{o.source_field}</code>
                  </>
                )}
              </dd>
            </div>
            <div>
              <dt>관측 ID</dt>
              <dd>
                <code className="mono">{o.observation_id}</code>
              </dd>
            </div>
          </div>
        ))}
        <div>
          <dt>사유</dt>
          <dd>
            {meta.reason_codes[c.reason] ?? c.reason} <code className="mono">{c.reason}</code>
          </dd>
        </div>
        <div>
          <dt>해소 규칙</dt>
          <dd>
            {c.derived === 'default' ? '관측 없음 · 기본 규칙' : RESOLUTION_LABEL[c.resolution_rule] ?? c.resolution_rule}{' '}
            <code className="mono">{c.resolution_rule}</code>
          </dd>
        </div>
        {extra}
      </dl>
    </details>
  );
}

function ConditionRow({ name, status, text, subtitle, children, aside }: { name: string; status: Status; text: string; subtitle?: string; children?: ReactNode; aside?: ReactNode }) {
  return (
    <li className={`crow crow--${status.toLowerCase()}`}>
      <p className="crow__name">{name}</p>
      <div className="crow__main">
        <p className="crow__text">
          <StatusGlyph status={status} size={20} />
          <span>
            <span className="sr-only">{STATUS_NAME[status]}. </span>
            {text}
            {subtitle && <span className="crow__sub">{subtitle}</span>}
          </span>
        </p>
        {aside}
        {children}
      </div>
    </li>
  );
}

function find(d: PlaceDetail, name: string) {
  return d.conditions.find((c) => c.condition === name);
}

export function ConditionSummary({ d, meta }: { d: PlaceDetail; meta: Meta }) {
  const pet = find(d, 'PET_ACCOMPANY');
  const hours = find(d, 'OPERATING_HOURS');
  const park = find(d, 'PUBLIC_PARKING_WITHIN_300M');
  const acc = d.cond.ACCESSIBILITY;
  const petRaw = pet ? obsList(pet).find((o) => o.raw_value)?.raw_value ?? '' : '';
  const hoursRaw = hours ? obsList(hours).find((o) => o.raw_value)?.raw_value ?? '' : '';
  return (
    <Section title="조건 요약" id="conditions">
      <ul className="crows">
        {pet && (
          <ConditionRow
            name={CONDITION_NAME.PET_ACCOMPANY}
            status={pet.status}
            text={petCopy({ status: pet.status, reason: pet.reason, qualifier: pet.qualifier ?? '' }, petRaw).detail}
            subtitle={pet.status === 'INDETERMINATE' ? INDETERMINATE_SUBTITLE[pet.reason] : undefined}
          >
            <EvidenceDisclosure
              c={pet}
              meta={meta}
              extra={
                d.pet_detail && (
                  <>
                    {(['acmpy_type', 'acmpy_psbl_cpam', 'acmpy_need_mtr', 'etc_acmpy_info'] as const).map((k) =>
                      d.pet_detail?.[k] ? (
                        <div key={k}>
                          <dt>{{ acmpy_type: '동반 구분', acmpy_psbl_cpam: '동반 가능 동물', acmpy_need_mtr: '필요 사항', etc_acmpy_info: '기타 안내' }[k]}</dt>
                          <dd className="evidence__raw prewrap">{d.pet_detail[k]}</dd>
                        </div>
                      ) : null,
                    )}
                  </>
                )
              }
            />
          </ConditionRow>
        )}
        {acc && (
          <ConditionRow
            name={CONDITION_NAME.ACCESSIBILITY}
            status={acc.summary}
            text={accCopy(acc).detail}
            subtitle={acc.not_met_items.length ? `미충족 ${acc.not_met_items.length}항목` : undefined}
            aside={
              acc.text_items.length > 0 ? (
                <a className="link crow__jump" href="#acc-list">
                  원문 보기
                </a>
              ) : undefined
            }
          >
            <details className="evidence">
              <summary>근거</summary>
              <dl className="evidence__dl">
                <div>
                  <dt>항목</dt>
                  <dd>
                    28개 중 원문 {acc.text_items.length} · 정보 없음 {acc.no_information_count} · 미수집 {acc.not_collected_count}
                    {acc.met_items.length ? ` · 충족 ${acc.met_items.length}` : ''}
                  </dd>
                </div>
                <div>
                  <dt>사유</dt>
                  <dd>
                    {meta.reason_codes[acc.reason] ?? acc.reason} <code className="mono">{acc.reason}</code>
                  </dd>
                </div>
                <div>
                  <dt>요약 규칙</dt>
                  <dd>화면 표시용 요약입니다(충족 → 판정 불가 → 정보 없음 → 미수집 순). 계약 판정은 항목별입니다.</dd>
                </div>
              </dl>
            </details>
          </ConditionRow>
        )}
        {park && d.cond.PUBLIC_PARKING_WITHIN_300M && (
          <ConditionRow
            name={CONDITION_NAME.PUBLIC_PARKING_WITHIN_300M}
            status={park.status}
            text={parkingCopy(d.cond.PUBLIC_PARKING_WITHIN_300M).detail}
            subtitle={park.status === 'INDETERMINATE' ? INDETERMINATE_SUBTITLE[park.reason] : undefined}
          >
            <EvidenceDisclosure
              c={park}
              meta={meta}
              extra={d.nearby_parking.map((n) => (
                <div key={n.relation_id}>
                  <dt>후보 {n.rank}</dt>
                  <dd>
                    {n.parking_name ?? '주차장 정보를 불러오지 못했습니다'} · {parkingDistanceText(n.distance_m, n.rank)}
                  </dd>
                </div>
              ))}
            />
          </ConditionRow>
        )}
        {hours && (
          <ConditionRow
            name={CONDITION_NAME.OPERATING_HOURS}
            status={hours.status}
            text={hoursCopy(hours, hoursRaw).detail}
            subtitle={hours.status === 'INDETERMINATE' ? INDETERMINATE_SUBTITLE[hours.reason] : undefined}
          >
            <EvidenceDisclosure c={hours} meta={meta} />
          </ConditionRow>
        )}
      </ul>
    </Section>
  );
}

/** 무장애 안내 원문: 네 묶음, 원문 있는 항목 먼저, 정보 없는 항목은 접는다. 묶음 전체가 미수집이면 대체 문장 하나. */
export function AccessibilityList({ d, meta }: { d: PlaceDetail; meta: Meta }) {
  const items = new Map(d.conditions.filter((c) => c.condition.startsWith('ACCESSIBILITY.')).map((c) => [c.condition.slice(14), c]));
  if (!items.size) return null;
  const rules = [...items.values()].map((c) => ACC_ITEM_RULE[`${c.status}|${c.reason}`] ?? (c.status === 'MET' ? 'met' : undefined));
  const allGroup = rules.every((r) => r === 'group-detail-missing') ? 'detail' : rules.every((r) => r === 'group-not-in-source') ? 'source' : null;
  return (
    <Section title="무장애 안내 원문" id="acc-list">
      {allGroup ? (
        <p className="muted-strong">
          <StatusGlyph status="NOT_COLLECTED" /> {allGroup === 'detail' ? '무장애 목록에는 있지만 상세를 받지 않았습니다.' : '무장애 여행 정보에 이 장소가 없습니다.'}
        </p>
      ) : (
        <>
          <p className="note">{ACC_FIXED_NOTE}</p>
          {meta.acc_groups.map((g) => {
            const list = g.items.map((it) => ({ it, c: items.get(it.field)! })).filter((x) => x.c);
            const text = list.filter((x) => x.c.status === 'INDETERMINATE' || x.c.status === 'MET');
            const notMet = list.filter((x) => x.c.status === 'NOT_MET');
            const empty = list.filter((x) => x.c.status === 'NO_INFORMATION');
            const nc = list.filter((x) => x.c.status === 'NOT_COLLECTED');
            return (
              <div key={g.id} className="accgroup">
                <h3 className="accgroup__title">{g.label}</h3>
                {text.length > 0 && (
                  <ul className="acclist">
                    {text.map(({ it, c }) => (
                      <li key={it.field}>
                        <span className="acclist__name">
                          <StatusGlyph status={c.status} /> {it.label}
                          {c.status === 'MET' && <span className="acclist__tag">충족</span>}
                        </span>
                        <span className="acclist__raw prewrap">{obsList(c).find((o) => o.raw_value)?.raw_value}</span>
                      </li>
                    ))}
                  </ul>
                )}
                {notMet.length > 0 && <p className="muted">미충족 {notMet.length}항목: {notMet.map((x) => x.it.label).join(', ')}</p>}
                {empty.length > 0 && (
                  <details className="evidence evidence--plain">
                    <summary>정보 없는 항목 {empty.length}개</summary>
                    <p className="muted">{empty.map((x) => x.it.label).join(', ')}</p>
                  </details>
                )}
                {nc.length > 0 && <p className="muted">미수집 {nc.length}개</p>}
              </div>
            );
          })}
        </>
      )}
    </Section>
  );
}

export function NearbyParkingList({ d, linkFor }: { d: PlaceDetail; linkFor: (id: string) => string }) {
  if (!d.nearby_parking.length) return null;
  return (
    <Section title="근처 공영주차장 후보" id="parking">
      <ol className="rlist">
        {d.nearby_parking.map((n) => (
          <li key={n.relation_id} className="rlist__row">
            <span className="rank" aria-label={`후보 ${n.rank}`}>
              P{n.rank}
            </span>
            <div className="rlist__body">
              {n.parking_name ? (
                <Link className="link rlist__name" to={linkFor(n.parking_place_id)} state={{ back: { id: d.place_id, name: d.name } }}>
                  {n.parking_name}
                </Link>
              ) : (
                <span className="rlist__name muted-strong">주차장 정보를 불러오지 못했습니다(relation {n.relation_id})</span>
              )}
              {n.parking_name && (
                <span className="rlist__meta">
                  {n.parking_category} · {n.parking_address}
                </span>
              )}
              <details className="evidence evidence--plain">
                <summary>근거</summary>
                <p>{parkingDistanceText(n.distance_m, n.rank)}</p>
                <p className="muted">{n.evidence}</p>
              </details>
            </div>
          </li>
        ))}
      </ol>
      <p className="note">{PARKING_LIST_NOTE}</p>
    </Section>
  );
}

const ANCHOR_PREFIX_RANK = (id: string) => (id.startsWith('P-tourapi-') ? 0 : id.startsWith('P-foodservice-') ? 1 : 2);

export function ParkingOfList({ d, linkFor }: { d: PlaceDetail; linkFor: (id: string) => string }) {
  const [open, setOpen] = useState(false);
  if (d.anchor_source !== 'parking') return null;
  // 이름을 아는 장소 먼저, 관광정보 → 식품접객업, 후보 순위, 이름 순(블루프린트 6.3 예: PARK-0040 → 동국사(군산), 후보 1).
  const known = d.parking_of
    .filter((r) => r.place_name)
    .sort((a, b) => ANCHOR_PREFIX_RANK(a.place_id) - ANCHOR_PREFIX_RANK(b.place_id) || a.rank - b.rank || (a.place_name ?? '').localeCompare(b.place_name ?? '', 'ko'));
  const unknown = d.parking_of.length - known.length;
  const rows = open ? known : known.slice(0, 10);
  return (
    <Section title="이 주차장을 후보로 둔 장소" id="parking-of">
      {d.parking_of.length === 0 ? (
        <p className="muted">이 주차장을 300m 안 후보로 둔 장소가 없습니다.</p>
      ) : (
        <>
          {unknown > 0 && <p className="muted">화면 데이터 범위 밖 장소 {fmt(unknown)}곳은 이름을 불러오지 못했습니다.</p>}
          <ul className="rlist">
            {rows.map((r) => (
              <li key={r.relation_id} className="rlist__row">
                <span className="rank">후보 {r.rank}</span>
                <div className="rlist__body">
                  {r.place_name ? (
                    <Link className="link rlist__name" to={linkFor(r.place_id)} state={{ back: { id: d.place_id, name: d.name } }}>
                      {r.place_name}
                    </Link>
                  ) : (
                    <span className="muted-strong">장소 정보를 불러오지 못했습니다(relation {r.relation_id})</span>
                  )}
                  <span className="rlist__meta">{r.place_category}</span>
                </div>
              </li>
            ))}
          </ul>
          {known.length > 10 && (
            <button type="button" className="linkbtn" onClick={() => setOpen((o) => !o)} aria-expanded={open}>
              {open ? '처음 10곳만 보기' : `전체 ${fmt(known.length)}곳 보기`}
            </button>
          )}
        </>
      )}
    </Section>
  );
}

export function IdentityCandidateNote({ d, linkFor }: { d: PlaceDetail; linkFor: (id: string) => string }) {
  const notEvaluated = d.evaluations.filter((e) => e.state === 'NOT_EVALUATED');
  const noCand = d.evaluations.filter((e) => e.state === 'EVALUATED' && e.outcome === 'NO_CANDIDATE');
  if (!d.identity.length && !notEvaluated.length && !noCand.length) return null;
  return (
    <Section title="같은 장소일 수 있는 기록" id="identity">
      {d.identity.map((c) => (
        <div key={c.candidate_id} className="idnote">
          <p>
            <span className="vtag vtag--dash">후보</span> {SOURCE_LABEL[c.other_source]} 기록 ‘{c.other_name ?? c.other_record}’이 같은 장소일 수 있습니다.
          </p>
          <p className="muted">
            근거: 이름 유사도 {c.name_similarity || '—'}, 좌표 {c.distance_m || '—'}m 차이 · 미검토
            {c.ambiguous === 'Y' && ' · 같은 점수의 다른 후보가 있어 모호함'}
          </p>
          <p className="muted">두 기록을 합쳐 보여 주지 않습니다.</p>
          {c.other_name && (
            <Link className="link" to={linkFor(c.other_place_id)} state={{ back: { id: d.place_id, name: d.name } }}>
              {c.other_name}({SOURCE_LABEL[c.other_source]}) 보기
            </Link>
          )}
          <details className="evidence evidence--plain">
            <summary>근거</summary>
            <dl className="evidence__dl">
              <div><dt>방법</dt><dd><code className="mono">{c.basis}</code> · 신뢰 등급 {c.confidence_grade}</dd></div>
              <div><dt>결정</dt><dd><code className="mono">{c.identity_decision}</code> · 검토 <code className="mono">{c.review_state}</code></dd></div>
              {c.legacy_status && (
                <div>
                  <dt>구형 상태</dt>
                  <dd><code className="mono">{c.legacy_status}</code> {c.legacy_note}</dd>
                </div>
              )}
              <div><dt>후보 ID</dt><dd><code className="mono">{c.candidate_id}</code></dd></div>
            </dl>
          </details>
        </div>
      ))}
      {notEvaluated.map((e) => (
        <p key={e.evaluation_id} className="idnote muted-strong">
          인허가 정보와 대조하지 않았습니다. <span className="muted">{e.note}</span>
        </p>
      ))}
      {noCand.map((e) => (
        <p key={e.evaluation_id} className="idnote muted-strong">
          인허가 정보와 대조했지만 기준을 넘는 후보가 없었습니다(다르다는 판정이 아닙니다).
        </p>
      ))}
    </Section>
  );
}

function Row({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="kv">
      <dt>{label}</dt>
      <dd>{children}</dd>
    </div>
  );
}

export function PlaceFacts({ d }: { d: PlaceDetail }) {
  if (d.parking_attrs) {
    const a = d.parking_attrs;
    const fee = a.fee_type === '유료' && a.base_fee ? `${a.fee_type} · 기본 ${a.base_time_min}분 ${a.base_fee}원` : a.fee_type || '정보 없음';
    return (
      <Section title="주차장 정보" id="facts">
        <dl className="kvs">
          <Row label="구분">{[a.parking_division, a.parking_type].filter(Boolean).join(' · ')}</Row>
          <Row label="면수">{a.capacity ? `${a.capacity}면` : '정보 없음'}</Row>
          <Row label="요금">{fee}</Row>
          <Row label="장애인 주차구역">{a.disabled_parking === 'Y' ? '있음(원천 값 Y)' : a.disabled_parking === 'N' ? '없음(원천 값 N)' : '정보 없음'}</Row>
          <Row label="관리기관">{a.manager_name || '정보 없음'}</Row>
          <Row label="데이터 기준일">{a.data_reference_date || '정보 없음'}</Row>
        </dl>
      </Section>
    );
  }
  if (d.food_attrs) {
    const f = d.food_attrs;
    return (
      <Section title="업소 정보" id="facts">
        <dl className="kvs">
          <Row label="업종">{f.business_type || '정보 없음'}</Row>
          <Row label="인허가일">{f.license_date || '정보 없음'}</Row>
          <Row label="위생등급">{f.hygiene_grade || '정보 없음'}</Row>
        </dl>
      </Section>
    );
  }
  return null;
}

export function SourceAttribution({ d }: { d: PlaceDetail }) {
  const v = d.verification;
  return (
    <Section title="출처와 검증 상태" id="sources">
      <ul className="srclist">
        {d.source_records.map((r) => (
          <li key={r.source_record_key} className="srclist__row">
            <p className="srclist__name">
              {r.dataset_title}
              <span className="muted"> · {r.provider}</span>
            </p>
            <p className="srclist__meta">
              <span>{r.link_basis === 'ANCHOR' ? '기준 원천' : LINK_STATE_LABEL.SHARED_CONTENT_ID}</span>
              <span>
                원천 ID <code className="mono">{r.source_id}</code>
              </span>
              <span>수집일 {r.retrieved_at}</span>
            </p>
            <p className="srclist__meta">
              <span>이용 조건: {r.license}</span>
              {r.license_status === 'unconfirmed' && <VerificationTag>확인 필요</VerificationTag>}
            </p>
          </li>
        ))}
        {d.image && (
          <li className="srclist__row">
            <p className="srclist__meta">
              사진: 한국관광공사, {LICENSE_TYPE_LABEL[d.image.license_code] ?? d.image.license_label}
            </p>
          </li>
        )}
        {!d.image && d.image_status?.status === 'http_only' && (
          <li className="srclist__row">
            <p className="srclist__meta muted">
              대표 사진은 원천 주소가 https가 아니어서 표시하지 않았습니다({LICENSE_TYPE_LABEL[d.image_status.license_code ?? ''] ?? '이용 조건 미상'}).
            </p>
          </li>
        )}
      </ul>
      <dl className="kvs">
        {d.updated_at && <Row label="정보 수정일">{d.updated_at.value.slice(0, 10)} · 운영시간이 아님</Row>}
        {d.parking_attrs?.data_reference_date && <Row label="데이터 기준일">{d.parking_attrs.data_reference_date}</Row>}
        <Row label="위치 좌표계">
          {d.location ? CRS_LABEL[d.location.crs] : '좌표 없음'}{' '}
          <VerificationTag>{d.location?.crs === 'declared_wgs84' ? '확정' : d.location ? '가정' : '확인 전'}</VerificationTag>
        </Row>
        <Row label="주소 공식 검증">
          {ADDR_VALIDATION_LABEL[v.addr_validation] ?? v.addr_validation} · {ADDR_TYPE_LABEL[v.addr_type] ?? v.addr_type}{' '}
          <VerificationTag>{v.addr_validation === 'validated' ? '확정' : '확인 전'}</VerificationTag>
        </Row>
        <Row label="지역 수준">{LEVEL_LABEL[v.area_level] ?? v.area_level}</Row>
      </dl>
    </Section>
  );
}

export function PlaceHeader({ d, back, onBack, headingRef }: { d: PlaceDetail; back?: { label: string }; onBack?: () => void; headingRef?: Ref<HTMLHeadingElement> }) {
  return (
    <div className="phead">
      <div className="phead__bar">
        {onBack && (
          <button type="button" className="linkbtn phead__back" onClick={onBack}>
            <ChevronLeft size={18} aria-hidden />
            {back?.label ?? '목록'}
          </button>
        )}
        <CopyButton text={typeof window !== 'undefined' ? window.location.href : ''} label="링크 복사" className="linkbtn" />
      </div>
      <h1 className="phead__name" id={`pd-${d.place_id}`} ref={headingRef} tabIndex={-1}>
        {d.name}
      </h1>
      <p className="phead__meta">
        {d.category.label} · {areaText(d.area)}
      </p>
      {/* 장소 주소는 원천 그대로(블루프린트 3.3). 좌표는 원천 데이터 탭에만 둔다. */}
      <p className="phead__addr">{d.address.text || '주소 없음'}</p>
      <SourceChips d={d} />
    </div>
  );
}

export function PlaceActions({ d }: { d: PlaceDetail }) {
  const searchable = addressSearchable(d.address.type) && d.address.text;
  return (
    <div className="pactions">
      {d.address.text && <CopyButton text={d.address.text} label="주소 복사" />}
      {searchable && (
        <ExternalLink className="btn btn--outline btn--sm" href={CONFIG.addressSearch.url.replace('{q}', encodeURIComponent(d.address.text))}>
          지도 앱에서 주소 검색
        </ExternalLink>
      )}
    </div>
  );
}

export function StatusBanner({ d }: { d: PlaceDetail }) {
  if (d.place_status === 'MERGED') return <p className="banner">다른 장소에 합쳐졌습니다.</p>;
  if (d.place_status === 'RETIRED') return <p className="banner">원천에서 사라진 장소입니다. 아래는 마지막 기록입니다.</p>;
  return null;
}

/** 상세 본문. variant=panel은 데스크톱 목록 패널 자리, page는 휴대폰·태블릿 전체 화면. */
export function PlaceDetailBody({
  d,
  meta,
  linkFor,
  back,
  onBack,
  focusOnMount,
}: {
  d: PlaceDetail;
  meta: Meta;
  linkFor: (id: string) => string;
  back?: { label: string };
  onBack?: () => void;
  focusOnMount?: boolean;
}) {
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    if (focusOnMount) heading.current?.focus({ preventScroll: false });
  }, [d.place_id, focusOnMount]);
  return (
    <article className="pdetail" aria-labelledby={`pd-${d.place_id}`}>
      <PlaceHeader d={d} back={back} onBack={onBack} headingRef={heading} />
      <StatusBanner d={d} />
      <ImageWithLicense image={d.image} name={d.name} />
      <PlaceActions d={d} />
      <ConditionSummary d={d} meta={meta} />
      <AccessibilityList d={d} meta={meta} />
      <NearbyParkingList d={d} linkFor={linkFor} />
      <ParkingOfList d={d} linkFor={linkFor} />
      <IdentityCandidateNote d={d} linkFor={linkFor} />
      <PlaceFacts d={d} />
      <Section title="연결된 자료" id="links">
        <RelationHub d={d} />
      </Section>
      <SourceAttribution d={d} />
      <p className="pdetail__data">
        <Link className="link" to={`/places/${encodeURIComponent(d.place_id)}/data`}>
          원천 데이터 보기 →
        </Link>
      </p>
    </article>
  );
}
