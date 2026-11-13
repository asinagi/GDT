// 표시 기준 /guide(블루프린트 6.5, 핸드오프 5.10). 상태 문구는 조건 표시 규칙과 같은 원본에서 만든다(두 번 쓰지 않는다).
import { useMeta } from '../data/hooks';
import { CONDITION_NAME, STATUS_MEANING, STATUSES, allStatusCopy } from '../domain/conditions';
import { LICENSE_TYPE_LABEL, fmt } from '../domain/labels';
import { PageShell } from '../components/AppShell';
import { ExternalLink } from '../components/Common';
import { StatusGlyph, StatusName } from '../components/Status';

export default function GuidePage() {
  const meta = useMeta();
  const copy = allStatusCopy();
  const s = meta.data?.dataset === 'sample' ? meta.data.full_scope : meta.data?.scope;
  return (
    <PageShell variant="doc">
      <article className="wrap wrap--doc guide">
        <h1 className="title">표시 기준</h1>
        <p className="lead-sm">상태 기호와 문구가 무엇을 뜻하는지 정리했습니다. 화면의 모든 조건 문구는 이 페이지와 같은 표에서 나옵니다.</p>

        <section id="status" className="guide__sec">
          <h2 className="dsec__title">1. 정보 상태 다섯 가지</h2>
          <ul className="rows">
            {STATUSES.map((st) => (
              <li key={st} className="rows__row">
                <span className="rows__state"><StatusName status={st} /></span>
                <span>{STATUS_MEANING[st]}</span>
              </li>
            ))}
            <li className="rows__row">
              <span className="rows__state">(표시 없음) 적용 대상 아님</span>
              <span>이 유형의 장소에는 그 조건을 묻지 않습니다(5절).</span>
            </li>
          </ul>
          <p className="muted">원의 채움 정도가 알고 있는 정도입니다. 정보 없음(빈 원)과 미수집(점선 원)은 색이 같고 모양과 문구로 구별합니다.</p>
        </section>

        <section id="copy" className="guide__sec">
          <h2 className="dsec__title">2. 조건별로 쓰는 문구</h2>
          {(['PET_ACCOMPANY', 'ACCESSIBILITY', 'PUBLIC_PARKING_WITHIN_300M', 'OPERATING_HOURS'] as const).map((cond) => (
            <div key={cond} className="guide__cond">
              <h3 className="accgroup__title">{CONDITION_NAME[cond]}</h3>
              <ul className="copylist">
                {copy.filter((c) => c.condition === cond).map((c) => (
                  <li key={c.key}>
                    <span className="copylist__card">
                      <StatusGlyph status={c.status} /> {c.card.replace('{n}', 'n')}
                    </span>
                    <span>{c.detail.replace(/\{n\}/g, 'n').replace('{raw}', '원문')}</span>
                    <code className="mono muted">{c.key.replace(/\|$/, '').replace(/\|/g, ' · ')}</code>
                  </li>
                ))}
              </ul>
            </div>
          ))}
          <p className="note">
            무장애는 원문이 있어도 ‘판정 불가’입니다. 원문은 시설 안내를 옮긴 것이며 조건 충족 판정이 아닙니다. 현재 무장애 충족으로 판정된 장소는{' '}
            {fmt(meta.data?.status_counts.ACCESSIBILITY?.MET ?? 0)}곳입니다. 운영시간은 카드에 넣지 않습니다(모든 장소가 같은 상태라 구별 정보가 없습니다).
          </p>
        </section>

        <section id="location" className="guide__sec">
          <h2 className="dsec__title">3. 위치 표시</h2>
          <ul className="rows">
            <li className="rows__row"><span className="lg lg--solid" aria-hidden /> <span>실선 테두리 마커: 원천이 좌표계(WGS84)를 밝혔습니다(관광정보).</span></li>
            <li className="rows__row"><span className="lg lg--dashed" aria-hidden /> <span>점선 테두리 마커: 좌표계를 가정했습니다(식품접객업·공영주차장, 확인 전).</span></li>
            <li className="rows__row"><span className="lg lg--none" aria-hidden /> <span>지도에 없음: 좌표가 없습니다. 목록에 ‘지도 위치 없음’으로 나옵니다.</span></li>
          </ul>
        </section>

        <section id="links" className="guide__sec">
          <h2 className="dsec__title">4. 연결 표시</h2>
          <ul className="rows">
            <li className="rows__row"><span className="lgline" aria-hidden /> <span>실선: 같은 콘텐츠 ID로 연결(식별자 규칙으로 확정)</span></li>
            <li className="rows__row"><span className="lgline lgline--dash" aria-hidden /> <span>점선: 후보(300m 안 공영주차장 후보, 같은 장소일 수 있는 기록 · 미검토)</span></li>
            <li className="rows__row"><span className="lgdot" aria-hidden /> <span>선 없는 점선 원: 조회하지 않았거나 원천에 없음</span></li>
          </ul>
          <p className="muted">같은 장소일 수 있는 기록은 사람이 검토하기 전까지 합치지 않고 따로 보여 줍니다. 근처 공영주차장 후보는 이 장소의 주차장이 아니며 실제 거리와 이용 가능 여부를 보장하지 않습니다.</p>
        </section>

        <section id="scope" className="guide__sec">
          <h2 className="dsec__title">5. 적용 대상과 범위</h2>
          <p>
            주차장에는 반려동물·무장애·근접 주차 조건을 적용하지 않습니다. 이 조건으로 ‘만’ 거르면 주차장은 결과에서 빠지고, 결과 줄에 빠진 수를 적습니다.
          </p>
          {s && (
            <p>
              범위: 관광정보 {fmt(s.tourapi)}곳 · 식품접객업 {fmt(s.foodservice)}곳 · 공영주차장 {fmt(s.parking)}곳, 데이터 계약 v{meta.data?.contract_version}.
              식품접객업은 주소가 시군구까지만 있어 지역이 ‘군산시(동 미확인)’로 나옵니다.
            </p>
          )}
        </section>

        <section id="license" className="guide__sec">
          <h2 className="dsec__title">6. 출처와 이용 조건</h2>
          <p>
            사진은 한국관광공사 TourAPI 원천 사진만 씁니다. {LICENSE_TYPE_LABEL.Type1}, {LICENSE_TYPE_LABEL.Type3}이 확인된 https 사진만 보이고, 자르거나 덧칠하지 않습니다. 이용 조건이 ‘파일에 미기재(확인 필요)’인 데이터셋은 그 문구를 그대로 보여 줍니다.
          </p>
          <p>
            지도: <ExternalLink href="https://openfreemap.org">OpenFreeMap</ExternalLink> · <ExternalLink href="https://www.openmaptiles.org/">© OpenMapTiles</ExternalLink> ·{' '}
            <ExternalLink href="https://www.openstreetmap.org/copyright">© OpenStreetMap 기여자</ExternalLink>. 지도 앱 주소 검색은 주소 문자열만 넘깁니다.
          </p>
        </section>
      </article>
    </PageShell>
  );
}
