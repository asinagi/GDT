/* GDT 원천–연결–검증 보기 (2026-12-04 재설계)
   - 모든 수치·결론 문장의 숫자는 data/*.js(빌더 산출)에서 읽는다. 브라우저는 통계를 새로 계산하지 않는다
     (막대 길이·위치 같은 도형 계산과 목록 거르기만 한다).
   - 장면 A·B·C·D와 P1은 같은 선택 상태(S.place, S.cand)를 공유하고 주소 해시로 저장된다(뒤로 가기 동작). */
(function () {
  'use strict';
  const META = window.GDTR_META, IDX = window.GDTR_INDEX, A = window.GDTR_A, B = window.GDTR_B, D = window.GDTR_D, P1 = window.GDTR_P1;
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = n => (n == null || n === '' ? '—' : Number(n).toLocaleString('ko-KR'));
  const clip = (s, n) => { s = String(s ?? ''); return s.length > n ? s.slice(0, n - 1) + '…' : s; };
  const byId = {};
  IDX.rows.forEach(r => { const o = {}; IDX.cols.forEach((c, i) => o[c] = r[i]); byId[o.id] = o; });
  const FULL = META.scope.find(s => s.key === 'full');
  const SPECS = META.specs, DESC = META.desc, KEYMAP = META.keymap, STEP = META.stepCodes;
  const BASE = 'https://knowledgemap.kr';
  const absIri = i => (i && i.startsWith('/kogdt/') ? BASE + i : i);
  const SRC = META.srcShort;
  const REP = [
    ['/kogdt/place/tourapi/2568281', '갈비스토리 (TourAPI)'],
    ['/kogdt/place/foodservice/2010001002181158', '갈비스토리 (식품접객업)'],
    ['/kogdt/place/tourapi/2605528', '경암동 철길마을'],
    ['/kogdt/place/parking/PARK-0040', '주차장 PARK-0040'],
  ].filter(x => byId[x[0]]);
  const S = { scene: 'A', place: null, prop: null, cand: null, sub: 'd1', aSeg: null, aType: false, bExp: [], exc: null, row: null, all: false, cf: 'all' };

  /* ───── 주소 해시 ───── */
  function readHash() {
    const h = new URLSearchParams(location.hash.slice(1));
    S.scene = ['A', 'B', 'C', 'D', 'P'].includes(h.get('s')) ? h.get('s') : 'A';
    S.place = h.get('p') && byId[h.get('p')] ? h.get('p') : null;
    S.prop = h.get('f') || null;
    S.cand = h.get('c') || null;
    S.sub = h.get('d') === 'd2' ? 'd2' : 'd1';
    S.exc = h.get('x') || null;
    S.row = h.get('r') != null ? +h.get('r') : null;
    S.aSeg = h.get('a') || null;
    S.aType = h.get('t') === '1';
    S.bExp = (h.get('e') || '').split(',').filter(Boolean);
  }
  function writeHash(push) {
    const h = new URLSearchParams();
    h.set('s', S.scene);
    if (S.place) h.set('p', S.place);
    if (S.prop) h.set('f', S.prop);
    if (S.cand) h.set('c', S.cand);
    if (S.scene === 'D') h.set('d', S.sub);
    if (S.exc) h.set('x', S.exc);
    if (S.row != null) h.set('r', S.row);
    if (S.aSeg) h.set('a', S.aSeg);
    if (S.aType) h.set('t', '1');
    if (S.bExp.length) h.set('e', S.bExp.join(','));
    const u = '#' + h.toString();
    if (u === location.hash) return;
    if (push) history.pushState(null, '', u); else history.replaceState(null, '', u);
  }

  /* ───── 장소 데이터 지연 로드 ───── */
  const PL = {}, waiting = {};
  window.GDTR_PLACES = (k, data) => { Object.assign(PL, data); (waiting[k] || []).forEach(f => f()); delete waiting[k]; };
  function loadPlace(id) {
    return new Promise((res, rej) => {
      if (PL[id]) return res(PL[id]);
      const r = byId[id];
      if (!r) return rej(new Error('알 수 없는 장소 ' + id));
      const k = r.shard;
      const first = !waiting[k];
      (waiting[k] = waiting[k] || []).push(() => res(PL[id]));
      if (!first) return;
      const s = document.createElement('script');
      s.src = 'data/places/p' + String(k).padStart(2, '0') + '.js';
      s.onerror = () => rej(new Error('장소 데이터 로드 실패'));
      document.head.appendChild(s);
    });
  }

  /* ───── 공통 UI ───── */
  function head(q, insight, basis) {
    return `<section class="head"><div class="q"><span class="ql">질문</span>${esc(q)}</div><p class="insight" id="insight">${insight}</p>
      <div class="basis"><span class="scope">${esc(FULL.label)} · ${esc(FULL.asOf)}</span>${basis}</div></section>`;
  }
  function openDrawer(title, html) {
    $('#dr-title').textContent = title;
    $('#dr-body').innerHTML = html;
    $('#drawer').hidden = false;
    document.body.classList.add('with-drawer');
    bindGoto($('#dr-body'));
  }
  function closeDrawer() { $('#drawer').hidden = true; document.body.classList.remove('with-drawer'); }
  function toast(t) { const d = document.createElement('div'); d.className = 'toast'; d.textContent = t; document.body.appendChild(d); setTimeout(() => d.remove(), 1800); }
  function kv(rows) { return '<table>' + rows.filter(r => r && r[1] != null && r[1] !== '').map(([k, v]) => `<tr><th>${esc(k)}</th><td>${v}</td></tr>`).join('') + '</table>'; }
  const stBadge = (k, t) => `<span class="st ${k}">${esc(t)}</span>`;
  const VERD = { PASS: ['pass', 'PASS'], PARTIAL: ['partial', '부분 검증'], MISMATCH: ['fail', 'FAIL'], NOT_TRACEABLE: ['nv', 'NOT VERIFIED'], EMPTY: ['empty', '값 없음'], NV: ['nv', 'NOT VERIFIED'] };
  const verdict = k => stBadge(...(VERD[k] || ['nv', k]));
  function bindGoto(root) {
    $$('[data-goto]', root).forEach(b => b.onclick = () => {
      const [scene, id, extra] = b.dataset.goto.split('|');
      if (scene === 'D') { S.sub = 'd1'; S.cand = id; }
      else if (id) { selectPlace(id, false); }
      if (extra) S.prop = extra;
      go(scene);
    });
  }
  function selectPlace(id, rerender = true) {
    if (S.place !== id) { S.place = id; S.prop = null; S.bExp = []; }
    syncSel();
    if (rerender) { writeHash(true); render(); }
  }
  function syncSel() {
    const c = $('#sel-chip');
    if (S.place && byId[S.place]) { c.hidden = false; $('b', c).textContent = byId[S.place].name + ' · ' + (SRC[byId[S.place].src] || ''); }
    else c.hidden = true;
  }
  function go(scene) { S.scene = scene; closeDrawer(); writeHash(true); render(); $('#main').focus({ preventScroll: true }); window.scrollTo(0, 0); }
  function currentPlace() { return S.place || META.rep.place; }

  /* ═════════════ 장면 A: 연결 공백 ═════════════ */
  const SEG_NOTE = { none: '연결 없음', absent: '원천에 없음', not_collected: '미수집', not_queried: '미조회' };
  function sceneA(main) {
    const h = A.headline, n = A.denominator.n;
    let html = head(A.question,
      `TourAPI 장소 <b class="num">${fmt(n)}곳</b> 중 <b class="num">${fmt(h.noneN)}곳(${h.nonePct}%)</b>은 무장애·반려동물 원천과 하나도 연결되지 않았다.
       <span class="sub2">연결된 ${fmt(h.linkedN)}곳도 내용은 드물다 — 반려동물 동반 ‘가능’ 명시 <b>${fmt(h.petAllowed)}곳</b>, 무장애 항목 ‘충족’ 판정 <b>${fmt(h.accMet)}곳</b>.
       반려동물 공백 ${fmt(h.petNotQueried)}곳은 ‘정보 없음’이 아니라 <b>‘조회하지 않음’</b>이다.</span>`,
      `분모 TourAPI 장소 ${fmt(n)}곳 · 연결 = 같은 contentid(계약 SHARED_CONTENT_ID) · 내용 = JSON-LD 조건 판정(ConditionAssertion) · <button class="link" id="a-src">계산 근거·교차 확인 ${A.checks.filter(c => c[1]).length}/${A.checks.length}</button>`);
    html += `<div class="a-grid"><section class="card" aria-labelledby="a-h1"><h2 id="a-h1">${fmt(n)}곳의 보완 정보 상태 <span class="small">— 막대를 누르면 해당 장소 목록</span></h2>`;
    A.rows.forEach(r => {
      html += `<div class="hb"><div class="lab">${esc(r.label)}<span>${esc(r.sub)}</span></div><div class="bar" role="group" aria-label="${esc(r.label)}">` +
        r.segs.filter(s => s[2] > 0).map(([k, lab, c, p]) => {
          const w = 100 * c / n, on = S.aSeg === r.key + ':' + k;
          const txt = w >= 16 ? `${esc(lab)} ${fmt(c)}` : (w >= 4 ? fmt(c) : '');
          return `<button class="seg k-${k}" style="width:${w}%" data-seg="${r.key}:${k}" aria-pressed="${on}" aria-label="${esc(r.label)} — ${esc(lab)} ${c}곳 (${p}%)" title="${esc(lab)} ${fmt(c)}곳 (${p}%)">${txt}</button>`;
        }).join('') + `</div><div class="leg">` +
        r.segs.map(([k, lab, c, p]) => `<button data-seg="${r.key}:${k}" aria-pressed="${S.aSeg === r.key + ':' + k}" ${c ? '' : 'disabled'}><span class="sw k-${k}"></span>${esc(lab)} <b>${fmt(c)}</b>${c ? ` (${p}%)` : ''}</button>`).join('') +
        `</div></div>`;
    });
    html += `<div class="hb" style="margin:-4px 0 0"><div></div><div class="small">0 ─────── 공통 기준선: ${fmt(n)}곳 = 100% ───────▶</div></div>
      <div class="note">회색 = 공백, <span class="sw k-not_queried" style="vertical-align:-2px"></span> 빗금 = <b>수집하지 않은 공백</b>(데이터가 없다는 뜻이 아님), 파랑이 진할수록 실제 내용이 있다.
      ‘연결됨’은 원천 레코드가 붙었다는 뜻이고, 무장애 시설을 ‘이용할 수 있다’는 뜻이 아니다.</div></section>`;
    html += `<section class="card" aria-labelledby="a-h2"><div class="row" style="justify-content:space-between"><h2 id="a-h2">${S.aType ? '유형별 연결 공백(공백 비율 높은 순)' : '네 가지 연결 조합(정렬)'}</h2>
      <button class="btn" id="a-type" aria-pressed="${S.aType}">${S.aType ? '조합으로 보기' : '유형별로 나누기'}</button></div>`;
    if (!S.aType) {
      const combo = A.rows[0].segs.slice().sort((a, b) => b[2] - a[2]);
      const max = combo[0][2];
      html += `<table class="combo"><thead><tr><th>무장애</th><th>반려</th><th style="text-align:left">장소 수(공통 기준선)</th></tr></thead><tbody>` +
        combo.map(([k, lab, c, p]) => `<tr class="${S.aSeg === 'combo:' + k ? 'sel' : ''}"><td class="dot ${k === 'acc' || k === 'both' ? 'on' : 'off'}" aria-label="무장애 ${k === 'acc' || k === 'both' ? '있음' : '없음'}">${k === 'acc' || k === 'both' ? '●' : '○'}</td>
          <td class="dot ${k === 'pet' || k === 'both' ? 'on' : 'off'}" aria-label="반려 ${k === 'pet' || k === 'both' ? '있음' : '없음'}">${k === 'pet' || k === 'both' ? '●' : '○'}</td>
          <td class="cb"><button class="k-${k}" data-seg="combo:${k}" style="width:${52 * c / max}%" aria-label="${esc(lab)} ${c}곳"></button><span class="v" style="left:calc(${52 * c / max}% + 6px)">${fmt(c)} <span class="small">${esc(lab)} · ${p}%</span></span></td></tr>`).join('') +
        `</tbody></table><div class="note">원천 레코드 연결 <b>${fmt(A.linkNote.records)}건</b>(무장애 ${A.linkNote.acc} + 반려 ${A.linkNote.pet})은 장소 <b>${fmt(A.linkNote.places)}곳</b>에 붙어 있다 — ${A.linkNote.both}곳에는 두 원천이 모두 붙어 있어 연결 ${fmt(A.linkNote.records)}건이 장소 ${fmt(A.linkNote.places)}곳으로 줄어든다(연결 건수 ≠ 장소 수).
        이름·좌표가 비슷한 ‘동일 장소 후보’는 이 집계에 넣지 않았다(장면 D).</div>`;
    } else {
      const bt = A.byType;
      html += `<div class="byt" role="list">` + bt.rows.map(r => {
        const o = {}; bt.cols.forEach((c, i) => o[c] = r[i]);
        return `<div role="listitem" style="display:contents"><span>${esc(o.type)} <span class="muted">${o.n}</span></span><div class="bar">` +
          ['none', 'pet', 'acc', 'both'].filter(k => o[k]).map(k => `<span class="seg k-${k}" style="width:${100 * o[k] / o.n}%" title="${esc(o.type)} ${k} ${o[k]}곳"></span>`).join('') +
          `</div><span class="small">공백 <b>${o.nonePct}%</b></span></div>`;
      }).join('') + (() => {
        // 빌더가 준 유형별 값에서 고르기만 한다(새 수치 계산 없음). 장소 30곳 미만 유형은 비율이 크게 흔들려 따로 말한다.
        const objs = bt.rows.map(r => { const o = {}; bt.cols.forEach((c, i) => o[c] = r[i]); return o; });
        const big = objs.filter(o => o.n >= 30).sort((a, b) => b.nonePct - a.nonePct)[0];
        const small = objs.filter(o => o.n < 30 && o.nonePct >= 80).map(o => `${o.type}(${o.n}곳)`);
        return `</div><div class="note">막대는 유형마다 100%(분모 = 그 유형 장소 수, 회색 숫자). 회색 = 연결 없음.
          ${big ? `장소 30곳 이상 유형 중 공백 비율이 가장 높은 것은 <b>${esc(big.type)}</b>(${big.n}곳 중 ${big.none}곳, ${big.nonePct}%)이다. ` : ''}${small.length ? `${esc(small.join('·'))}은 장소 수가 적어 비율만으로 판단하지 않는다.` : ''}</div>`;
      })();
    }
    html += `</section></div>`;
    main.innerHTML = html;
    $$('[data-seg]', main).forEach(b => b.onclick = () => { S.aSeg = b.dataset.seg; writeHash(false); $$('[data-seg]', main).forEach(x => x.setAttribute('aria-pressed', x.dataset.seg === S.aSeg)); aSegDrawer(); });
    $('#a-type').onclick = () => { S.aType = !S.aType; writeHash(false); render(); };
    $('#a-src').onclick = () => openDrawer('장면 A 계산 근거', `<p class="small">화면의 모든 수치는 빌더가 아래 파일에서 계산했고, 서로 다른 파일로 교차 확인했다.</p>
      <h3>입력</h3><ul class="small">${A.sources.map(s => `<li class="mono">${esc(s)}</li>`).join('')}</ul>
      <h3>교차 확인</h3>${kv(A.checks.map(c => [c[0], (c[1] ? stBadge('pass', '일치') : stBadge('fail', '불일치')) + ' <span class="small">' + esc(c[2]) + '</span>']))}
      <p class="small">파생 표: <span class="mono">data/derived/sceneA_*.csv</span></p>`);
    if (S.aSeg) aSegDrawer();
  }
  function aSegDrawer() {
    const [row, seg] = S.aSeg.split(':');
    const R = A.rows.find(r => r.key === row), sg = R && R.segs.find(s => s[0] === seg);
    if (!sg) return;
    const cols = A.places.cols, ci = cols.indexOf(row);
    const list = A.places.rows.filter(r => r[ci] === seg);
    openDrawer(`${R.label} · ${sg[1]} — ${fmt(sg[2])}곳`,
      `<p>${esc(A.segMeaning[seg] || '')}</p><p class="small">분모 ${fmt(A.denominator.n)}곳 중 ${sg[3]}% · 이 목록 ${fmt(list.length)}곳(빌더 집계 ${fmt(sg[2])}곳과 같아야 함)</p>
      <ul class="pl">${list.map(r => `<li><span>${esc(r[1])} <span class="muted small">${esc(r[2])}</span></span><span>
        <button class="btn" data-goto="B|${esc(r[0])}" title="관계 보기">관계 B</button> <button class="btn" data-goto="C|${esc(r[0])}" title="사실 검증">검증 C</button></span></li>`).join('')}</ul>`);
  }

  /* ═════════════ 장면 B: 관계 확실성(의미 레인) ═════════════ */
  const NW = 220, NH = 42, ROWH = 54, TOPY = 52, LANE_X = [16, 356, 696, 1036, 1376, 1716];
  const LANE_SHORT = { ref: '공통 허브 — 장소 간 연결 아님', place: '선택 장소(kogdt:Place)', rec: 'hasSourceRecord — 확정', cand: '미결정 후보(동일성·근접)', far: '후보의 반대편(펼친 경우)' };
  function sceneB(main) {
    const pid = currentPlace();
    main.innerHTML = head(B.question, '불러오는 중…', '') + '<div id="b-body"></div>';
    loadPlace(pid).then(P => { if (S.scene === 'B' && currentPlace() === pid) drawB(main, P); }).catch(e => { $('#b-body').textContent = e.message; });
  }
  function bInsight(P) {
    const n = P.n, recs = P.rec.filter(r => r.basis === 'SHARED_CONTENT_ID').map(r => r.srcLabel);
    const sp = n.spatialOut ? ` · 근접 주차 후보 <b>${n.spatialOut}건</b>` : (n.spatialIn ? ` · 이 주차장을 근접 후보로 둔 장소 <b>${fmt(n.spatialIn)}곳</b>` : '');
    return `${esc(P.p.name)}(${esc(P.p.srcLabel)})은 원천 레코드 <b>${n.records}건</b>과 확정 연결되어 있다${recs.length ? ` — 기준 레코드 + 같은 contentid의 ${esc(recs.join('·'))}` : ' — 기준 레코드 하나뿐, 다른 데이터셋과 확정 연결 없음'}.
      <span class="sub2">다른 장소와의 <b>확정 동일성은 0건</b>이고, ${n.cands ? `동일 장소 후보 <b>${n.cands}건</b>(모두 미결정)` : '동일 장소 후보 <b>0건</b>'}${sp}이 있다. 분류·행정구역은 공통 허브 참조일 뿐 다른 장소와의 연결이 아니다.</span>`;
  }
  /* 배치: 레인(열) 고정 + 행 번호. 원천 레코드는 위에서부터, 동일성 후보는 자기 레코드와 같은 행,
     근접 후보는 레코드 아래 행에 두고 장소에서 아래로 내려가 레코드 레인 밑을 지나는 꺾인 선으로 잇는다(레코드 상자를 가로지르지 않게). */
  function buildB(P) {
    const N = [], E = [], used = [0, 0, 0, 0, 0, 0];
    const taken = {};
    const put = (lane, row, o) => { while (taken[lane + ':' + row]) row++; taken[lane + ':' + row] = 1; o.lane = lane; o.row = row; used[lane] = 1; N.push(o); return o; };
    const nRec = Math.max(P.rec.length, 1);
    const place = put(1, 0, { id: P.p.id, kind: 'place', t1: `장소 · ${P.p.srcLabel}`, t2: P.p.name, data: P.p });
    place.row = (nRec - 1) / 2;
    let r0 = 0;
    if (P.p.cat.iri) { const c = put(0, r0++, { id: P.p.cat.iri, kind: 'ref', t1: '분류 개념 · 공통 허브', t2: P.p.cat.label || P.p.cat.iri, data: P.p.cat }); E.push({ a: c, b: place, cat: 'ref', pred: 'kogdt:category' }); }
    if (P.p.admin.iri) { const c = put(0, r0++, { id: P.p.admin.iri, kind: 'ref', t1: `행정구역 · 공통 허브 · ${P.p.admin.level || ''}`, t2: P.p.admin.name || P.p.admin.iri, data: P.p.admin }); E.push({ a: c, b: place, cat: 'ref', pred: 'kogdt:inAdminArea' }); }
    Object.entries(P.cond).forEach(([st, items]) => {
      const c = put(0, r0++, { id: 'cond:' + st, kind: 'cond', t1: '조건 판정 묶음(화면 요소)', t2: `${st} ${items.length}건`, data: { st, items }, aux: true });
      E.push({ a: c, b: place, cat: 'condition', pred: `hasCondition ×${items.length}`, aux: true });
    });
    const recNode = {};
    P.rec.forEach((r, i) => {
      const o = put(2, i, { id: r.iri, kind: 'rec', t1: `원천 레코드 · ${r.srcLabel} · ${r.basis === 'SHARED_CONTENT_ID' ? '같은 contentid' : '기준'}`, t2: r.name || r.iri.split('/').pop(), data: r });
      recNode[r.iri] = o;
      E.push({ a: place, b: o, cat: 'confirmed', pred: 'hasSourceRecord', data: r });
    });
    let maxIdent = -1;
    P.cand.forEach(c => {
      const via = recNode[c.via];
      const o = put(3, via ? via.row : 0, { id: c.iri, kind: 'ident', t1: `동일 장소 후보 · ${c.grade} · ${c.distanceM} m`, t2: `◇ ${c.decision}`, data: c });
      maxIdent = Math.max(maxIdent, o.row);
      E.push({ a: via || place, b: o, cat: 'identity', pred: c.pred.replace('kogdt:', ''), data: c });
      if (S.bExp.includes(c.iri)) {
        const orec = put(4, o.row, { id: c.otherRecord, kind: 'rec far', t1: `원천 레코드 · ${SRC[c.otherSrc] || c.otherSrc}`, t2: c.otherName, data: { iri: c.otherRecord, far: true } });
        const opl = put(5, o.row, { id: c.otherPlace, kind: 'place far', t1: `다른 장소 · ${SRC[c.otherSrc] || c.otherSrc}`, t2: c.otherName, data: { id: c.otherPlace, far: true } });
        E.push({ a: o, b: orec, cat: 'identity', pred: c.otherPred.replace('kogdt:', ''), data: c });
        E.push({ a: orec, b: opl, cat: 'confirmed', pred: 'hasSourceRecord ←', data: { iri: c.otherRecord, place: c.otherPlace } });
      }
    });
    let sr = Math.max(nRec, maxIdent + 1);
    const spat = (s, dir) => {
      const o = put(3, sr++, { id: s.iri, kind: 'spat', t1: dir === 'out' ? `근접 주차 후보 · ${s.rank}위 · ${s.status}` : `근접 관계 · 상대 장소 기준 ${s.rank}위 · ${s.status}`, t2: `${s.dist} m · ${clip(s.otherName, 9)}`, data: { ...s, dir } });
      E.push({ a: place, b: o, cat: 'spatial', pred: dir === 'out' ? 'relationSubject' : 'relationObject', bus: true, data: { ...s, dir } });
      if (S.bExp.includes(s.iri)) {
        const op = put(5, o.row, { id: s.other, kind: 'place far', t1: dir === 'out' ? '주차장(후보)' : '이 주차장을 후보로 둔 장소', t2: s.otherName, data: { id: s.other, far: true } });
        E.push({ a: o, b: op, cat: 'spatial', pred: dir === 'out' ? 'relationObject' : 'relationSubject', data: { ...s, dir } });
      }
    };
    P.sp.out.forEach(s => spat(s, 'out'));
    P.sp.in.forEach(s => spat(s, 'in'));
    const more = (P.sp.outN - P.sp.out.length) + (P.sp.inN - P.sp.in.length);
    if (more > 0) { const o = put(3, sr++, { id: 'more:spatial', kind: 'aux', t1: '화면 요소 · 표시 생략', t2: `근접 후보 +${fmt(more)}건`, data: { more }, aux: true }); E.push({ a: place, b: o, cat: 'spatial', pred: `+${fmt(more)}`, bus: true, aux: true }); }
    N.forEach(o => { o.x = LANE_X[o.lane]; o.y = TOPY + o.row * ROWH; });
    const maxRow = Math.max(...N.map(o => o.row));
    const far = used[4] || used[5];
    return { N, E, H: TOPY + (maxRow + 1) * ROWH + 6, W: (far ? LANE_X[5] : LANE_X[3]) + NW + 16, far };
  }
  function edgePath(e) {
    const a = e.a, b = e.b;
    if (e.bus) { // 장소 아래로 내려가 레코드 레인 밑을 지나 후보로
      const px = a.x + NW - 26, py = a.y + NH, ty = b.y + NH / 2;
      return { d: `M${px},${py} V${ty - 10} Q${px},${ty} ${px + 10},${ty} H${b.x}`, lx: b.x - 6, ly: ty - 5, anchor: 'end' };
    }
    const L = a.x <= b.x ? a : b, R = a.x <= b.x ? b : a;
    const x1 = L.x + NW, y1 = L.y + NH / 2, x2 = R.x, y2 = R.y + NH / 2, dx = Math.max(30, (x2 - x1) / 2);
    return { d: `M${x1},${y1} C${x1 + dx},${y1} ${x2 - dx},${y2} ${x2},${y2}`, lx: (x1 + x2) / 2, ly: (y1 + y2) / 2 - 5, anchor: 'middle' };
  }
  function drawB(main, P) {
    const G = buildB(P), glob = B.global;
    $('#insight').innerHTML = bInsight(P);
    $('.head .basis', main).innerHTML = `<span class="scope">${esc(FULL.label)} · ${esc(FULL.asOf)}</span>장소 IRI <span class="mono">${esc(P.p.id)}</span> · 레인 배치 고정(힘 기반 배치 아님) · 기본은 1단계 이웃, 후보를 누르면 2단계`;
    const icon = st => ({ confirmed: '<line x1="2" y1="17" x2="32" y2="17" class="ed confirmed"/>', zero: '<text x="17" y="23" text-anchor="middle" font-size="17" font-weight="700" fill="#16323f">0</text>', candidate: '<line x1="2" y1="17" x2="32" y2="17" class="ed identity"/>', spatial: '<line x1="2" y1="17" x2="32" y2="17" class="ed spatial"/>' }[st]);
    let h = `<div class="cases">대표 사례: ${REP.map(([id, t]) => `<button class="btn" data-goto="B|${esc(id)}" aria-pressed="${id === P.p.id}">${esc(t)}</button>`).join('')}
      ${S.place ? '' : '<span class="muted">(선택한 장소가 없어 대표 사례 표시 중 — 위 검색창에서 다른 장소 선택)</span>'}</div>
      <div class="b-top" aria-label="전체 그래프의 연결 종류별 수(단위·분모가 서로 다름)">${glob.map(g => `<div class="gstat"><svg viewBox="0 0 34 34" width="34" height="34" aria-hidden="true">${icon(g.style)}</svg><div class="v">${fmt(g.value)} <small>${esc(g.unit)}</small></div><div class="l">${esc(g.label)}<br><i>${esc(g.note)}</i></div></div>`).join('')}</div>`;
    h += `${G.far ? '<p class="small" style="margin:4px 0">2단계 펼침 — 도식이 화면보다 넓어 오른쪽(후보·반대편)으로 맞춰 두었다. 왼쪽 레인은 가로 스크롤로 본다.</p>' : ''}<div class="lanes"><svg class="${G.far ? 'wide' : ''}" width="${G.W}" viewBox="0 0 ${G.W} ${G.H}" role="img" aria-label="${esc(P.p.name)} 관계 레인 도식">`;
    B.lanes.forEach((l, i) => {
      if (i === 4 && !G.far) return;
      const x0 = LANE_X[i] - 8, w = (i < 4 ? NW : LANE_X[5] - LANE_X[4] + NW) + 16;
      h += `<rect class="lane-bg" x="${x0}" y="4" width="${w}" height="${G.H - 6}" rx="8"/><text class="lane-h" x="${x0 + 8}" y="21">${esc(l.label)}</text><text class="lane-n" x="${x0 + 8}" y="36">${esc(LANE_SHORT[l.key] || '')}</text>`;
    });
    G.E.forEach((e, i) => {
      const p = edgePath(e);
      h += `<path class="ed ${e.cat}" d="${p.d}"/><path class="ed-hit" d="${p.d}" tabindex="0" role="button" data-edge="${i}" aria-label="관계 ${esc(e.pred)}: ${esc(e.a.t2)} — ${esc(e.b.t2)}"/><text class="ed-lab ${e.cat}" x="${p.lx}" y="${p.ly}" text-anchor="${p.anchor}">${esc(clip(e.pred, 22))}</text>`;
    });
    G.N.forEach((o, i) => {
      h += `<g class="nd ${o.kind}${o.aux ? ' aux' : ''}" transform="translate(${o.x},${o.y})" tabindex="0" role="button" data-node="${i}" aria-label="${esc(o.t1)}: ${esc(o.t2)}"><rect width="${NW}" height="${NH}" rx="7"/>
        <text class="t1" x="9" y="15">${esc(clip(o.t1, 31))}</text><text class="t2" x="9" y="33">${esc(clip(o.t2, 20))}</text><title>${esc(o.t1)} — ${esc(o.t2)}</title></g>`;
    });
    h += `</svg></div>
      <div class="legend-line"><span><svg width="34" height="10"><line x1="0" y1="5" x2="34" y2="5" class="ed confirmed"/></svg>확정 원천 연결</span>
      <span><svg width="34" height="10"><line x1="0" y1="5" x2="34" y2="5" class="ed ref"/></svg>분류·행정 참조</span>
      <span><svg width="34" height="10"><line x1="0" y1="5" x2="34" y2="5" class="ed identity"/></svg>동일 장소 후보(미결정)</span>
      <span><svg width="34" height="10"><line x1="0" y1="5" x2="34" y2="5" class="ed spatial"/></svg>근접 후보</span>
      <span><svg width="34" height="10"><line x1="0" y1="5" x2="34" y2="5" class="ed condition"/></svg>조건 판정</span>
      <span class="badge-aux">점선 테두리·기울임 글자 = 화면 보조 요소(묶음·생략) — 실제 RDF 트리플이 아님</span></div>
      <p class="small">rdf:type이 같다(예: 둘 다 schema:FoodEstablishment)는 것은 같은 클래스라는 뜻일 뿐, 두 장소가 같다는 진술이 아니다. 노드·선을 누르면 근거(파일·행·술어·대상 @id·규칙)가 열린다. 후보 노드를 누르면 2단계(반대편 레코드·장소)를 펼칠 수 있다.</p>
      <details><summary>관계 표 보기(그래프와 같은 내용 · 키보드·화면낭독기용)</summary><table class="mrows"><thead><tr><th>범주</th><th>한쪽</th><th>술어</th><th>다른 쪽</th><th>실제 RDF</th></tr></thead><tbody>` +
      G.E.map(e => `<tr><td>${esc(B.relStyle[e.cat] ? B.relStyle[e.cat].label : e.cat)}</td><td>${esc(e.a.t2)}</td><td class="mono">${esc(e.pred)}</td><td>${esc(e.b.t2)}</td><td>${e.aux ? '<span class="badge-aux">화면 요약</span>' : '트리플'}</td></tr>`).join('') + `</tbody></table></details>`;
    $('#b-body').innerHTML = h;
    if (G.far) { const L = $('#b-body .lanes'); L.scrollLeft = L.scrollWidth; }
    bindGoto($('#b-body'));
    $$('#b-body [data-node]').forEach(g => { const f = () => { $$('#b-body .nd.sel').forEach(x => x.classList.remove('sel')); g.classList.add('sel'); bNodeEv(G.N[+g.dataset.node], P); }; g.onclick = f; g.onkeydown = ev => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); f(); } }; });
    $$('#b-body [data-edge]').forEach(g => { const f = () => bEdgeEv(G.E[+g.dataset.edge], P); g.onclick = f; g.onkeydown = ev => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); f(); } }; });
  }
  function specFor(src, term) { return SPECS.find(s => s.src === src && s.term === term); }
  function bNodeEv(o, P) {
    const d = o.data;
    if (o.kind === 'place') return openDrawer('장소 노드', kv([['@id', `<span class="mono">${esc(absIri(d.id))}</span>`], ['@type', esc((d.cls || []).join(', '))], ['계약 행', d.contractRow ? `data/contract/places.csv ${d.contractRow}행 (${esc(d.placeId)})` : null], ['좌표계 상태', esc(d.crs || '(없음)')], ['표본(11-24)에 있음', d.inSample ? '예' : '아니오']]) +
      `<p><button class="btn" data-goto="C|${esc(d.id)}">이 장소의 사실 검증(C)</button></p>`);
    if (o.kind.startsWith('place') && d.far) return openDrawer('다른 장소(2단계)', kv([['@id', `<span class="mono">${esc(absIri(d.id))}</span>`], ['이름', esc(o.t2)]]) + `<p class="small">이 장소는 선택 장소와 <b>확정 연결이 아니다</b>. 후보 관계의 반대편일 뿐이다.</p><p><button class="btn" data-goto="B|${esc(d.id)}">이 장소를 중심으로 보기</button></p>`);
    if (o.kind.startsWith('rec') && d.far) return openDrawer('원천 레코드(2단계)', kv([['@id', `<span class="mono">${esc(absIri(d.iri))}</span>`]]) + '<p class="small">후보 관계의 반대편 원천 레코드.</p>');
    if (o.kind === 'rec') return openDrawer('원천 레코드 — 확정 연결', kv([['@id', `<span class="mono">${esc(absIri(d.iri))}</span>`], ['데이터셋(isPartOf)', `<span class="mono">${esc(d.dataset)}</span>`],
      ['연결 근거', `${esc(d.basis)} · ${esc(d.decision)} · ${esc(d.status)}`], ['근거 문구', esc(d.evidence)], ['계약 행', `data/contract/place_source_links.csv ${d.linkRow}행`], ['정제본', `<span class="mono">${esc(d.cleanFile)}</span> · 행 ID ${esc(d.cleanRowId)}`]]) +
      `<h3>이 선이 나타내는 RDF 트리플</h3><pre>&lt;${esc(absIri(P.p.id))}&gt;\n  kogdt:hasSourceRecord\n  &lt;${esc(absIri(d.iri))}&gt; .</pre><p class="small">${d.basis === 'SHARED_CONTENT_ID' ? '같은 contentid(ID 규칙)로 만든 확정 연결 — 이름·좌표 추정이 아니다.' : '이 장소를 만든 기준(앵커) 원천 레코드.'}</p>`);
    if (o.kind === 'ref') {
      const isCat = o.t1.startsWith('분류'), sp = specFor(P.p.src, isCat ? 'category' : 'inAdminArea');
      return openDrawer(isCat ? '분류 개념(공통 허브)' : '행정구역(공통 허브)', kv([['@id', `<span class="mono">${esc(d.iri)}</span>`], ['표시 이름', esc(d.label || d.name)], ['수준', esc(d.level)],
        ['생성 규칙', sp ? esc(sp.rules.join(' / ')) : '—'], ['계보 대조', sp ? Object.entries(sp.totals).map(([k, v]) => verdict(k) + ' ' + fmt(v)).join(' ') : '—']]) +
        `<p class="small">같은 허브를 가리키는 다른 장소가 많다. <b>허브 공유는 장소끼리의 관계가 아니다.</b>${!isCat ? ' 법정동 판정 규칙은 이 화면에서 재현하지 않아 ‘부분 검증’이다.' : ''}</p>`);
    }
    if (o.kind === 'ident') {
      const exp = S.bExp.includes(d.iri);
      return openDrawer('동일 장소 후보(MatchCandidate)', `<p>${stBadge('undecided', d.decision)} ${esc(d.review)} — 병합 안 함 · owl:sameAs 없음</p>` + kv([['@id', `<span class="mono">${esc(absIri(d.iri))}</span>`],
        ['후보 근거', esc(d.basis)], ['신뢰등급', `${esc(d.grade)} <span class="small">(후보 생성 규칙의 강도이며 확정이 아님)</span>`], ['원천 거리', `${esc(d.distanceM)} m <span class="small">(원천 좌표 기준 산출값. 그래프 좌표(소수 6자리)로 다시 재면 최대 0.12 m 다름 — 근접 주차 거리는 그래프 좌표 기준)</span>`], ['이름 유사도', esc(d.nameSim)],
        ['이쪽 레코드', `<span class="mono">${esc(d.via)}</span> (${esc(d.pred)})`], ['반대편', `${esc(d.otherName)} · <span class="mono">${esc(d.otherRecord)}</span>`]]) +
        `<h3>RDF 트리플</h3><pre>&lt;…/candidate/${esc(d.iri.split('/').pop())}&gt; ${esc(d.pred)} &lt;${esc(d.via)}&gt; ;\n  ${esc(d.otherPred)} &lt;${esc(d.otherRecord)}&gt; .</pre>
        <p><button class="btn" id="b-exp">${exp ? '2단계 접기' : '2단계 펼치기(반대편 레코드·장소)'}</button> <button class="btn" data-goto="D|${esc(d.iri)}">D에서 비교</button></p>`), $('#b-exp').onclick = () => { toggleExp(d.iri); };
    }
    if (o.kind === 'spat') {
      const exp = S.bExp.includes(d.iri);
      return openDrawer('근접 주차 후보(SpatialRelation)', kv([['@id', `<span class="mono">${esc(absIri(d.iri))}</span>`], ['상태', esc(d.status)], ['직선거리', `${esc(d.dist)} m (원천 산출, 순위 ${esc(d.rank)})`], ['좌표계', esc(d.crs)],
        ['상대', `${esc(d.otherName)} <span class="mono">${esc(d.other)}</span>`]]) + `<p class="small">반경 300m 직선거리 후보다. 주차장이 이용 가능하거나 전용이라는 뜻이 아니며, 좌표계가 검증되지 않았다.</p>
        <p><button class="btn" id="b-exp">${exp ? '2단계 접기' : '2단계 펼치기(상대 장소)'}</button></p>`), $('#b-exp').onclick = () => toggleExp(d.iri);
    }
    if (o.kind === 'cond') return openDrawer(`조건 판정 묶음 — ${d.st}`, `<p class="badge-aux">화면에서 상태별로 묶은 요소다. 실제 RDF는 ConditionAssertion 노드 ${d.items.length}개이며 각각 kogdt:hasCondition으로 이어진다.</p>` +
      `<table><thead><tr><th>조건</th><th>사유 코드</th></tr></thead><tbody>${d.items.map(x => `<tr><td class="mono">${esc(x[0])}</td><td class="mono">${esc(x[1])}</td></tr>`).join('')}</tbody></table>`);
    if (o.kind === 'aux') return openDrawer('표시 생략', `<p class="badge-aux">화면 보조 요소 — 근접 후보 ${fmt(d.more)}건을 그리지 않았다. 이 화면 데이터에는 장소당 가까운 순 상위 건만 싣는다(나가는 3건·들어오는 5건).</p>`);
  }
  function toggleExp(iri) { S.bExp = S.bExp.includes(iri) ? S.bExp.filter(x => x !== iri) : [...S.bExp, iri]; writeHash(false); closeDrawer(); render(); }
  function bEdgeEv(e, P) {
    const st = B.relStyle[e.cat] || { label: e.cat };
    openDrawer(`관계 — ${st.label}`, kv([['범주', esc(st.label)], ['술어', `<span class="mono">${esc(e.pred)}</span>`], ['한쪽', esc(e.a.t2) + ` <span class="mono small">${esc(e.a.id)}</span>`], ['다른 쪽', esc(e.b.t2) + ` <span class="mono small">${esc(e.b.id)}</span>`],
      ['실제 RDF', e.aux ? '<span class="badge-aux">아님 — 화면에서 묶거나 생략을 표시한 선</span>' : '트리플 1개(위 술어)']]) +
      (e.cat === 'confirmed' && e.data && e.data.linkRow ? `<p class="small">근거: data/contract/place_source_links.csv ${e.data.linkRow}행 · ${esc(e.data.basis)} · ${esc(e.data.evidence)}</p>` : '') +
      (e.cat === 'identity' ? '<p class="small">후보 관계는 MatchCandidate 노드가 두 원천 레코드를 가리키는 구조다. 장소와 장소를 직접 잇는 술어는 그래프에 0건이다.</p>' : ''));
  }

  /* ═════════════ 장면 C: 사실 검증(5단계 계보) ═════════════ */
  function decodeNode(n, pid) {
    if (n == null) return null;
    if (n[0] === '~') return pid + n.slice(1);
    if (n[0] === '@') { const m = n.slice(1).match(/^([a-z]+)(.*)$/); return `/kogdt/source/${m[1]}/${pid.split('/').slice(4).join('/')}${m[2]}`; }
    return n;
  }
  function laneObj(l, P) {
    const c = META.laneCols, o = {}; c.forEach((k, i) => o[k] = l[i]);
    let prev = null;
    ['raw', 'clean', 'contract', 'jsonld'].forEach(k => { if (o[k] === 1) o[k] = prev; if (o[k] != null) prev = o[k]; });
    o.nodeIri = decodeNode(o.node, P.p.id); o.sp = SPECS[o.spec];
    // 엔진이 JSON-LD 값이 없는 계보에 서술자 -1을 준다(예: 전화가 없는 장소) — 명세의 술어로 대신하고 값은 지어내지 않는다
    o.d = DESC[o.desc] || [o.sp.term, 'literal', null, null];
    return o;
  }
  function factsOf(P, covered) {
    const out = [], SKIP = new Set(['@id', '@type', 'hasCondition', 'hasSourceRecord']);
    Object.entries(P.json).forEach(([nid, n]) => Object.entries(n).forEach(([k, v]) => {
      if (SKIP.has(k)) return;
      const km = KEYMAP[k] || [k, null, null], curie = km[0];
      if (covered.has(nid + '|' + curie)) return;
      (Array.isArray(v) ? v : [v]).forEach(x => {
        const isIri = (x && typeof x === 'object' && '@id' in x) || km[1] === '@id' || km[1] === '@vocab';
        const val = x && typeof x === 'object' ? (x['@value'] ?? x['@id']) : x;
        const dt = x && typeof x === 'object' && x['@type'] ? x['@type'] : (x && typeof x === 'object' && x['@language'] ? '@' + x['@language'] : (isIri ? 'IRI' : (km[1] || (km[2] ? '@' + km[2] : null))));
        out.push({ key: 'F:' + nid + '|' + curie, node: nid, curie, k, val: String(val), dt, isIri });
      });
    }));
    return out;
  }
  const STEP_SHORT = { S: '같음', R: '규칙 변환', U: '설명 안 됨', N: '규칙 미재현', M: '불일치', T: '추적 불가', '-': '단계 없음', E: '값 없음' };
  function sceneC(main) {
    const pid = currentPlace();
    main.innerHTML = head('생성된 사실 하나를 원천 파일·행·컬럼·변환 규칙까지 되짚어 검증할 수 있는가?', '불러오는 중…', '') + '<div id="c-body"></div>';
    loadPlace(pid).then(P => { if (S.scene === 'C' && currentPlace() === pid) drawC(main, P); }).catch(e => { $('#c-body').textContent = e.message; });
  }
  function drawC(main, P) {
    const lanes = P.lin.map(l => laneObj(l, P));
    const covered = new Set(lanes.map(o => o.nodeIri + '|' + o.d[0]));
    const facts = factsOf(P, covered);
    const keyOf = o => 'L:' + o.sp.id;
    let sel = S.prop;
    if (!sel || !(lanes.some(o => keyOf(o) === sel) || facts.some(f => f.key === sel))) sel = lanes.length ? keyOf(lanes.find(o => o.sp.label === '이름' || o.sp.term === 'name') || lanes[0]) : (facts[0] || {}).key;
    S.prop = sel; writeHash(false);
    const L = lanes.find(o => keyOf(o) === sel), F = !L && facts.find(f => f.key === sel);
    // 왼쪽 속성 목록
    const groups = {};
    lanes.forEach(o => { const g = o.nodeIri === P.p.id || o.nodeIri.startsWith(P.p.id + '/') ? '장소 노드' : '원천 레코드 · ' + (SRC[o.nodeIri.split('/')[3]] || ''); (groups[g] = groups[g] || []).push(o); });
    let left = `<section class="card"><h2>속성 고르기</h2><input type="search" id="c-q" placeholder="속성 검색 (예: 인허가, name)" aria-label="속성 검색" style="width:100%;padding:5px 8px;border:1px solid var(--line);border-radius:6px"><ul class="plist" id="c-list">`;
    Object.entries(groups).forEach(([g, os]) => { left += `<li class="grp">${esc(g)} — 원천 대조 있음</li>` + os.map(o => `<li data-txt="${esc((o.sp.label + ' ' + o.d[0] + ' ' + (o.sp.rawCol || '')).toLowerCase())}"><button data-prop="${esc(keyOf(o))}" aria-current="${keyOf(o) === sel}"><span>${esc(o.sp.label)} <span class="muted mono">${esc(o.d[0])}</span></span>${verdict(o.overall)}</button></li>`).join(''); });
    if (facts.length) left += `<li class="grp">계보 명세 없음 — 원천 대조 안 함</li>` + facts.map(f => `<li data-txt="${esc((f.curie + ' ' + f.val).toLowerCase())}"><button data-prop="${esc(f.key)}" aria-current="${f.key === sel}"><span class="mono">${esc(f.curie)}</span>${verdict('NV')}</button></li>`).join('');
    left += `</ul></section>`;
    // 오른쪽 5단계
    let ins, path, extra = '';
    const shortF = f => (f || '').replace(/^data\//, '').replace(/^docs\/data_design\//, '');
    if (L) {
      const sp = L.sp, pred = L.d[0];
      const rawRef = sp.rawRef === '행' ? `데이터 ${fmt(L.rawRow)}행` : (L.rawRow != null ? `items[${L.rawRow}]` : '');
      const vrd = VERD[L.overall] || ['nv', L.overall];
      const reason = { PASS: '원천·정제·계약·JSON-LD 값이 같거나, 재현한 규칙으로 설명된다', PARTIAL: '재현하지 않은 규칙 단계가 있다' + (sp.id.endsWith('adminArea') ? ' — 법정동 판정(K1)은 이 화면이 다시 계산하지 않았다' : ''), MISMATCH: '원천값과 JSON-LD 값이 다르다', EMPTY: '원천과 JSON-LD 모두 값이 없다(일관)', NOT_TRACEABLE: '원천 행을 찾지 못했다' }[L.overall] || '';
      const s = c => `<div class="arr code-${esc(c)}"><span title="${esc(STEP[c] || '')}">${esc(STEP_SHORT[c] || c)}</span></div>`;
      const d2 = D.d2.rows.find(r => (r.specs || []).includes(sp.id));
      ins = `${esc(P.p.name)}의 <b>${esc(sp.label)}</b> ‘${esc(clip(L.jsonld, 40))}’(<span class="mono">${esc(pred)}</span>)은 ${sp.rawFile ? `<span class="mono">${esc(shortF(sp.rawFile).split('/').pop())}</span> ${esc(rawRef)} <span class="mono">${esc(sp.rawCol)}</span> ‘${esc(clip(L.raw, 30))}’에서 만들어졌고` : '원천 컬럼 없이 정제 단계에서 만들어졌고'}, 원천 대조 결과는 ${stBadge(vrd[0], vrd[1])}다.`;
      path = `<div class="path" role="list" aria-label="5단계 계보">
        <div class="stp ${L.raw == null && !sp.rawFile ? 'nv' : ''}" role="listitem"><span class="n">① 원천 값</span><span class="v">${esc(L.raw ?? '(원천 컬럼 없음)')}</span><span class="m mono">${esc(shortF(sp.rawFile) || '—')}</span><span class="m">${esc(rawRef)} · 열 <b class="mono">${esc(sp.rawCol || '—')}</b>${sp.rawKey ? ` · 키 ${esc(sp.rawKey)}` : ''}</span>${sp.rawNote ? `<span class="m muted">${esc(clip(sp.rawNote, 90))}</span>` : ''}</div>${s(L.s1)}
        <div class="stp" role="listitem"><span class="n">② 정제 · 계약</span><span class="v">${esc(L.clean ?? '—')}</span><span class="m"><span class="mono">${esc(shortF(sp.cleanFile))}</span> ${L.cleanRow != null ? fmt(L.cleanRow) + '행' : ''} · 열 <b class="mono">${esc(sp.cleanCol || '—')}</b></span><span class="m">계약 ${sp.contract ? `<span class="mono">${esc(sp.contract[0])}.${esc(sp.contract[1])}</span> ${L.contractRow != null ? fmt(L.contractRow) + '행' : ''} = ${esc(clip(L.contract ?? '—', 40))} (${esc(STEP_SHORT[L.s2] || L.s2)})` : '단계 없음'}</span><span class="m muted">${esc(clip((sp.rules || [])[0], 110))}</span></div><div class="arr"><span>어휘 선택</span></div>
        <div class="stp" role="listitem"><span class="n">③ 어휘표 매핑</span><span class="v mono">${esc(pred)}</span><span class="m">${esc(L.d[1] === 'IRI' ? '객체: IRI' : '리터럴 ' + (L.d[2] || '') + (L.d[3] ? ' @' + L.d[3] : ''))}</span>
          <span class="m">${sp.wb ? (sp.wb.out ? '<b>어휘표에 행 없음</b>(구현만 있음)' : `매핑어휘표 ${sp.wb.xlsxRow}행 · ${esc(sp.wb.review)} · ‘그래프 반영’ 기재: <b>${esc(sp.wb.wbGraph || '—')}</b>`) : '어휘표 연결 없음'}</span>${d2 && d2.flags.includes('claim') ? '<span class="m"><span class="st partial">기재≠실제</span></span>' : ''}</div>${s(L.s3)}
        <div class="stp" role="listitem"><span class="n">④ JSON-LD</span><span class="v">${esc(L.jsonld ?? '—')}</span><span class="m mono">@id ${esc(L.nodeIri)}</span><span class="m mono">${esc(pred)}${L.d[2] ? ' ^^' + esc(L.d[2]) : ''}${L.d[3] ? ' @' + esc(L.d[3]) : ''}</span></div><div class="arr"><span>원천 대조</span></div>
        <div class="stp verdict ${vrd[0]}" role="listitem"><span class="n">⑤ 대조 판정</span><span class="v">${stBadge(vrd[0], vrd[1])}</span><span class="m">${esc(reason)}</span><span class="m muted">단계: 원천→정제 ${esc(STEP_SHORT[L.s1] || L.s1)} · 정제→계약 ${esc(STEP_SHORT[L.s2] || L.s2)} · 계약→JSON-LD ${esc(STEP_SHORT[L.s3] || L.s3)}</span></div></div>`;
      const tot = sp.totals, totN = Object.values(tot).reduce((a, b) => a + b, 0);
      const tc = { PASS: 'a-pass', PARTIAL: 'a-partial', EMPTY: 'a-no', MISMATCH: 'a-fail', NOT_TRACEABLE: 'a-none' };
      extra += `<div class="tot"><span>이 속성 전체(${esc(SRC[sp.src] || sp.src)} 장소, 현행) 대조:</span><div class="bar">${Object.entries(tot).map(([k, v]) => `<span class="seg ${tc[k] || 'a-none'}" style="width:${100 * v / totN}%" title="${k} ${v}"></span>`).join('')}</div><span>${Object.entries(tot).map(([k, v]) => verdict(k) + ' ' + fmt(v)).join(' ')}</span></div>`;
      extra += `<details><summary>변환 규칙 3단계·생성 코드</summary><ol class="small">${(sp.rules || []).map(r => `<li>${esc(r)}</li>`).join('')}</ol><p class="small mono">${esc(sp.code || '')}</p></details>`;
    } else if (F) {
      const d2 = D.d2.rows.filter(r => (r.terms || '').split('\n').some(t => t.trim() === F.curie) && (r.ds || '').toLowerCase().startsWith(F.node.split('/')[3] || '-'));
      ins = `${esc(P.p.name)}의 <span class="mono">${esc(F.curie)}</span> ‘${esc(clip(F.val, 40))}’은 JSON-LD에 있지만, 이 사실의 <b>계보 명세가 없어 원천 대조를 하지 않았다</b> ${stBadge('nv', 'NOT VERIFIED')}.`;
      const nvBox = (n, t) => `<div class="stp nv" role="listitem"><span class="n">${n}</span><span class="v">검증 불가</span><span class="m">${t}</span></div>`;
      path = `<div class="path" role="list" aria-label="5단계 계보">${nvBox('① 원천 값', '이 속성의 원천 파일·컬럼·행을 잇는 명세가 없다(값을 만들어 채우지 않음)')}<div class="arr"></div>${nvBox('② 정제 · 계약', '정제 규칙과 연결되지 않음')}<div class="arr"></div>
        <div class="stp ${d2.length ? '' : 'nv'}" role="listitem"><span class="n">③ 어휘표 매핑</span><span class="v mono">${esc(F.curie)}</span><span class="m">${d2.length ? d2.map(r => `매핑어휘표 ${r.xlsxRow ?? '—'}행 (${esc(r.ds)} ${esc(r.raw)}) · ${esc(r.review)}`).join('<br>') : '이 데이터셋의 어휘표 행에서 찾지 못함'}</span></div><div class="arr"></div>
        <div class="stp" role="listitem"><span class="n">④ JSON-LD</span><span class="v">${esc(clip(F.val, 80))}</span><span class="m mono">@id ${esc(F.node)}</span><span class="m mono">${esc(F.curie)} ${F.dt ? esc(F.dt) : ''}</span></div><div class="arr"></div>
        <div class="stp verdict" role="listitem"><span class="n">⑤ 대조 판정</span><span class="v">${stBadge('nv', 'NOT VERIFIED')}</span><span class="m">원천과 비교할 수 없어 PASS로 표시하지 않는다</span></div></div>`;
    } else { ins = '이 장소에는 표시할 속성이 없다.'; path = ''; }
    const pickNode = L ? L.nodeIri : (F ? F.node : P.p.id), pickKey = L ? Object.entries(KEYMAP).filter(([k, v]) => v[0] === L.d[0]).map(x => x[0]) : (F ? [F.k] : []);
    const js = JSON.stringify(P.json[pickNode] || P.json[P.p.id], null, 2);
    const hl = esc(js).split('\n').map(line => pickKey.some(k => line.trim().startsWith('&quot;' + esc(k) + '&quot;')) ? `<mark>${line}</mark>` : line).join('\n');
    extra += `<details><summary>JSON-LD 원문 — <span class="mono">${esc(pickNode)}</span> (해당 술어 강조)</summary><pre>${hl}</pre></details>`;
    if (P.sample) {
      const sv = (P.sample[pickNode] || {})[L ? L.d[0] : (F ? F.curie : '')];
      extra += `<details><summary>11-24 표본 JSON-LD에서의 같은 술어(다른 스냅샷 — 현행 값과 섞지 않음)</summary><p class="small">${sv ? sv.map(v => `<span class="mono">${esc(v)}</span>`).join(', ') : '표본에 같은 노드·술어의 리터럴 값이 없다'}</p><p class="small muted">출처: docs/data_design/GDT_매핑_JSON-LD_표본.jsonld (2026-11-24)</p></details>`;
    }
    $('#insight').innerHTML = ins;
    $('.head .basis', main).innerHTML = `<span class="scope">${esc(FULL.label)} · ${esc(FULL.asOf)}</span>장소 <b>${esc(P.p.name)}</b> <span class="mono">${esc(P.p.id)}</span> · 계보 대조는 이 보고서 빌더의 규칙 재현(전수 감사 아님) · <button class="link" id="c-pick">다른 장소: 위 검색창</button>`;
    $('#c-body').innerHTML = `<div class="cases">대표 사례: ${REP.map(([id, t]) => `<button class="btn" data-goto="C|${esc(id)}" aria-pressed="${id === P.p.id}">${esc(t)}</button>`).join('')}${S.place ? '' : ' <span class="muted">(선택한 장소가 없어 대표 사례 표시 중)</span>'}</div>
      <div class="c-grid">${left}<section class="card"><h2>원천 → 정제·계약 → 어휘표 → JSON-LD → 대조</h2>${path}${extra}</section></div>`;
    bindGoto($('#c-body'));
    $('#c-pick').onclick = () => $('#q').focus();
    $$('#c-list [data-prop]').forEach(b => b.onclick = () => { S.prop = b.dataset.prop; writeHash(true); drawC(main, P); });
    $('#c-q').oninput = ev => { const q = ev.target.value.trim().toLowerCase(); $$('#c-list li[data-txt]').forEach(li => li.hidden = q && !li.dataset.txt.includes(q)); };
  }

  /* ═════════════ 장면 D: 판단 보류·불일치 ═════════════ */
  function sceneD(main) {
    const tabs = `<div class="d-sub" role="tablist" aria-label="장면 D 하위 화면"><button class="btn" role="tab" data-sub="d1" aria-selected="${S.sub === 'd1'}" aria-pressed="${S.sub === 'd1'}">D-1 동일 장소 후보</button><button class="btn" role="tab" data-sub="d2" aria-selected="${S.sub === 'd2'}" aria-pressed="${S.sub === 'd2'}">D-2 매핑 불일치</button></div>`;
    if (S.sub === 'd1') d1(main, tabs); else d2(main, tabs);
    $$('[data-sub]', main).forEach(b => b.onclick = () => { S.sub = b.dataset.sub; closeDrawer(); writeHash(true); render(); });
  }
  const REL_KO = { same: '같음', diff: '다름', na: '비교 불가' };
  function d1(main, tabs) {
    const DD = D.d1, sm = DD.summary;
    let rows = DD.rows;
    if (!S.cand || !rows.some(r => r.id === S.cand)) {
      const fromPlace = S.place && rows.find(r => r.left.place === S.place || r.right.place === S.place);
      S.cand = (fromPlace || rows.find(r => r.id === META.rep.cand) || rows[0]).id; writeHash(false);
    }
    const c = rows.find(r => r.id === S.cand);
    const rel = k => c.rows.find(r => r.key === k);
    const KEYT = { address: '주소 정밀도', crs: '좌표계', admin: '법정동 코드', id: '원천 식별자', category: '분류', name: '이름', license: '인허가일' };
    // 이유 문장: 관계 값(same/diff/na)과 원천 산출 근거로만 만든다(새 수치 없음)
    const REASON = { address: { na: '주소: 한쪽이 시군구 수준이라 대조할 수 없음', diff: '주소: 서로 다름' },
      crs: { na: '좌표계: 한쪽 이상 미검증이라 거리는 추정치', diff: '좌표계: 서로 다름' },
      admin: { na: '법정동: 시군구까지만 같음', diff: '법정동: 서로 다름' },
      id: { na: '식별자: 공유 키 없음', diff: '식별자: 서로 다름' }, category: { diff: '분류: 서로 다름', na: '분류: 한쪽 없음' },
      name: { diff: '이름: 서로 다름', na: '이름: 한쪽 없음' }, license: { na: '인허가일: 한쪽에만 있음', diff: '인허가일: 서로 다름' } };
    const reason = k => (REASON[k] && REASON[k][rel(k).rel]) || `${KEYT[k]}: ${REL_KO[rel(k).rel]}`;
    const ins = `${esc(c.left.placeName)}(${esc(c.left.dataset)}) ↔ ${esc(c.right.placeName)}(${esc(c.right.dataset)})은 이름이 ${rel('name').rel === 'same' ? '같고' : '다르고'} 원천 거리 ${esc(c.distanceM)} m지만 ${stBadge('undecided', c.decision)}이다 — 병합하지 않았다.
      <span class="sub2">${c.keyDiffs.map(k => esc(reason(k))).join(' · ')}. ${sm.addrNA === sm.n && sm.crsUnverified === sm.n && sm.adminNA === sm.n ? `후보 ${sm.n}쌍 모두 이 세 가지 이유가 똑같이 걸려 있다` : `주소 대조 불가 ${sm.addrNA} · 좌표계 미검증 포함 ${sm.crsUnverified} · 법정동 시군구까지만 ${sm.adminNA} (후보 ${sm.n}쌍 중)`} · 사람 검토 기록 ${DD.reviewsRows}건.</span>`;
    const filt = { all: () => true, HIGH: r => r.grade === 'HIGH', MEDIUM: r => r.grade === 'MEDIUM', sample: r => r.inSample };
    const shown = rows.filter(filt[S.cf] || filt.all);
    const maxD = Math.max(...rows.map(r => +r.distanceM || 0), 1);
    let h = head(DD.question, ins, `후보 ${sm.n}쌍(현행 전체) · 판정값 = JSON-LD identityDecision 그대로 · 거리 = 원천 산출값(재계산 안 함) · 보기 전용(승인·병합 기능 없음)`) + tabs;
    h += `<div class="d1-grid"><section class="card"><h2>후보 ${sm.n}쌍</h2><div class="cases" role="group" aria-label="후보 거르기">${[['all', `전체 ${sm.n}`], ['HIGH', `HIGH ${sm.grade.HIGH || 0}`], ['MEDIUM', `MEDIUM ${sm.grade.MEDIUM || 0}`], ['sample', `표본(11-24)에도 있음 ${sm.sampleN}`]].map(([k, t]) => `<button class="btn" data-cf="${k}" aria-pressed="${S.cf === k}">${esc(t)}</button>`).join('')}</div>
      <p class="small">막대 = 원천 좌표 기준 거리(47쌍 모두 좌표계 미검증, 추정)</p><ul class="clist">${shown.map(r => `<li><button data-cand="${esc(r.id)}" aria-current="${r.id === c.id}"><b>${esc(clip(r.left.placeName, 12))}</b> ↔ ${esc(clip(r.right.placeName, 12))}<span class="db">${esc(r.grade)} · <i style="width:${Math.max(2, 90 * (+r.distanceM || 0) / maxD)}px"></i> ${esc(r.distanceM)} m${r.inSample ? ' · 표본' : ''}</span></button></li>`).join('')}</ul></section>`;
    h += `<section class="card"><div class="verdict-box"><span class="big">◇ ${esc(c.decision)}</span><span>${stBadge('undecided', c.review)}</span><span>병합 안 함 · owl:sameAs 없음</span><span class="small">신뢰 <b>${esc(c.grade)}</b> = 후보 생성 규칙(${esc(c.basis)})의 강도 — 동일성 증명이 아니다</span></div>
      <h3>확정하지 못한 핵심 이유 ${c.keyDiffs.length}가지</h3><div class="keys">${c.keyDiffs.map(k => { const r = rel(k); return `<div class="key"><div class="kt"><span>${esc(KEYT[k])}</span><span class="rel ${r.rel}">${REL_KO[r.rel]}</span></div><div class="kv">${esc(clip(r.l, 26))} / ${esc(clip(r.r || '—', 26))}</div><div class="small">${esc(r.why)}</div></div>`; }).join('')}</div>
      <h3>확정하려면 필요한 증거 <span class="small">(화면 규칙에 따른 제안 — 데이터가 아님)</span></h3><ol class="small" style="margin:2px 0 0 18px;padding:0">${c.needed.map(x => `<li>${esc(x)}</li>`).join('')}</ol>
      <table class="cmp"><thead><tr><th>항목</th><th>왼쪽 · ${esc(c.left.dataset)} <span class="mono small">${esc(c.left.record)}</span></th><th style="text-align:center">관계</th><th>오른쪽 · ${esc(c.right.dataset)} <span class="mono small">${esc(c.right.record)}</span></th><th>근거</th></tr></thead><tbody>` +
      c.rows.map(r => `<tr class="${c.keyDiffs.includes(r.key) ? 'key-row' : ''}"><td>${esc(r.label)}</td><td>${esc(r.l)}</td><td class="c"><span class="rel ${r.rel}">${REL_KO[r.rel]}</span></td><td>${esc(r.r || '')}</td><td class="small">${esc(r.why)}</td></tr>`).join('') + `</tbody></table>
      <div class="cases" style="margin-top:8px"><button class="btn" data-goto="B|${esc(c.left.place)}">왼쪽 장소 관계(B)</button><button class="btn" data-goto="B|${esc(c.right.place)}">오른쪽 장소 관계(B)</button><button class="btn" data-goto="C|${esc(c.right.place)}">오른쪽 장소 사실 검증(C)</button></div>
      <details><summary>원천 근거 — MatchCandidate JSON-LD · 계약 표 행 · 과거(legacy) 판정</summary><pre>${esc(JSON.stringify(c.jsonld, null, 2))}</pre>${kv(Object.entries(c.contractRow).map(([k, v]) => [k, esc(v)]))}<p class="small">과거 판정(legacy): ${esc(JSON.stringify(c.legacy))}</p>${c.k1 ? `<p class="small">K1 재확인(data/review/place_match_k1_recheck.csv): ${esc(JSON.stringify(c.k1))}</p>` : ''}</details></section></div>`;
    main.innerHTML = h;
    bindGoto(main);
    $$('[data-cand]', main).forEach(b => b.onclick = () => { S.cand = b.dataset.cand; writeHash(true); render(); });
    $$('[data-cf]', main).forEach(b => b.onclick = () => { S.cf = b.dataset.cf; render(); });
  }
  const FLAG_KO = { unverified: '생성·미검증', claim: '기재≠실제', partial: '부분 검증', datatype: '자료형', sparse: '빈 값 많음', review: '검토 표시', outside: '어휘표 밖', fail: '불일치' };
  const AX_KO = { claimed: '반영됨', not_claimed: '미반영', other: '기타', yes: '생성됨', cond: '조건 판정으로만', no: '트리플 없음', pass: 'PASS', audit: '재감사 대조', partial: '부분', fail: '불일치', none: '대조 없음' };
  function d2(main, tabs) {
    const X = D.d2, hl = X.headline, n = X.denominator.wbRows;
    if (!S.exc || !X.exceptions.some(e => e.key === S.exc)) S.exc = X.exceptions[0].key;
    const ex = X.exceptions.find(e => e.key === S.exc);
    const ins = `매핑어휘표 ${fmt(n)}행 중 <b>${fmt(hl.claim)}행</b>은 ‘그래프 반영’ 기재가 실제 JSON-LD와 다르고, <b>${fmt(hl.unverifiedGen)}행</b>은 JSON-LD로 생성됐지만 원천 대조가 없다.
      <span class="sub2">원천 대조: 화면 계보 대조 ${fmt(hl.checked)}행 + 독립 재감사 대조 ${fmt(hl.auditChecked || 0)}행(일치) · 설계 어휘 없이 조건 판정으로만 들어간 행 ${fmt(hl.condOnly || 0)} · 대조 대상 아님 ${fmt(hl.none)}행(생성되지 않은 행). 자료형 불일치 ${fmt(hl.datatype)}행 · 대조 불일치 ${fmt(hl.fail)}행 — ‘어휘표 반영’ ≠ ‘JSON-LD 생성’ ≠ ‘원천 사실 검증’.</span>`;
    let h = head(X.question, ins, `분모: 매핑어휘표 주 시트 컬럼 행 ${n} (데이터셋 제목 행 ${X.denominator.titleRows} 제외) · 어휘표 밖 구현 ${X.denominator.outRows}행은 따로 · 예외 유형은 겹칠 수 있어 합 ≠ ${n}`) + tabs;
    h += `<div class="d2-grid"><section class="card"><h2>세 축은 서로 다른 질문이다 <span class="small">(같은 ${n}행, 공통 기준선)</span></h2>` +
      X.axes.map(ax => `<div class="ax"><div class="lab">${esc(ax.label)}</div><div class="bar">${ax.segs.filter(s => s[2]).map(([k, lab, c, p]) => `<span class="seg a-${k}" style="width:${100 * c / n}%" title="${esc(lab)} ${c}행 (${p}%)">${100 * c / n >= 9 ? esc(lab) + ' ' + c : (100 * c / n >= 3 ? c : '')}</span>`).join('')}</div>
        <div></div><div class="leg" style="grid-column:2">${ax.segs.map(([k, lab, c, p]) => `<span><span class="sw a-${k}"></span>${esc(lab)} <b>${c}</b></span>`).join('')}</div></div>`).join('') +
      `<p class="small">① 사람이 어휘표에 적은 값 · ② 현행 JSON-LD에서 센 값(귀속 규칙: 주어 경로·조건 판정의 wasDerivedFrom·원천 레코드 목적어) · ③ 이 보고서의 원천→JSON-LD 대조. 셋은 독립이다.</p></section>
      <section class="card"><h2>무엇부터 검토할까 — 예외 유형(영향 트리플 순)</h2><table class="exc" role="grid"><thead><tr><th>예외 유형</th><th>행 수</th><th>영향 트리플</th></tr></thead><tbody>` +
      (() => { const mr = Math.max(...X.exceptions.map(e => e.rows), 1), mi = Math.max(...X.exceptions.map(e => e.impact), 1); return X.exceptions.map(e => `<tr data-exc="${e.key}" tabindex="0" aria-selected="${e.key === S.exc}"><td><b>${esc(e.label)}</b><div class="small">${esc(e.meaning)}</div></td>
        <td class="bc"><i style="width:${60 * e.rows / mr}%"></i><span style="left:calc(${60 * e.rows / mr}% + 4px)">${fmt(e.rows)}</span></td><td class="bc"><i class="imp" style="width:${60 * e.impact / mi}%"></i><span style="left:calc(${60 * e.impact / mi}% + 4px)">${fmt(e.impact)}</span></td></tr>`).join(''); })() +
      `</tbody></table><p class="small">행 수와 영향 트리플은 단위가 달라 막대를 따로 그렸다(한 축 공유 안 함). 0인 유형도 ‘검사했고 0’이라 남긴다.</p></section></div>`;
    const rows = S.all ? X.rows : ex.rowIdx.map(i => X.rows.find(r => r.i === i));
    h += `<section class="card" style="margin-top:12px"><div class="row" style="justify-content:space-between"><h2>${S.all ? `전체 ${X.rows.length}행(어휘표 ${n} + 어휘표 밖 ${X.denominator.outRows})` : `${esc(ex.label)} — ${fmt(ex.rows)}행`}</h2><button class="btn" id="d2-all" aria-pressed="${S.all}">${S.all ? '예외 행만 보기' : '전체 행 보기'}</button></div>
      ${ex.key === 'claim' && !S.all ? '<p class="small">수정 전(2026-12-04 오전)에는 이 지표가 19행이었다. 19행 모두 값 오류가 아니라 어휘표 O열이 생성기보다 먼저 저장된 기재 미갱신이었고, 같은 날 O열을 ‘반영됨’으로 고쳐 0행이 됐다. 근거: reports/gdt-rdf-remediation-2026-12-04/evidence/mapping_workbook_changes.csv</p>' : ''}
      <div class="scroll"><table class="mrows"><thead><tr><th>어휘표 행</th><th>데이터셋</th><th>원천 컬럼</th><th>어휘</th><th>① 기재</th><th>② 생성(트리플)</th><th>③ 대조</th><th>예외</th></tr></thead><tbody>` +
      (rows.length ? rows.map(r => `<tr data-row="${r.i}" tabindex="0" aria-selected="${S.row === r.i}"><td>${r.xlsxRow ?? '<span class="small">어휘표 밖</span>'}</td><td>${esc(r.ds)}</td><td class="mono">${esc(clip(r.raw, 28))}</td><td class="mono">${esc(clip((r.terms || '').split('\n')[0], 26))}</td><td>${esc(r.wbGraph || '—')}</td><td>${r.gen === 'yes' ? fmt(r.triples) : (r.gen === 'cond' ? `<span class="small">조건 판정 ${fmt(r.condN)}</span>` : '<span class="muted">없음</span>')}</td><td>${{ pass: verdict('PASS'), audit: '<span class="flag">재감사 대조</span>', partial: verdict('PARTIAL'), fail: verdict('MISMATCH'), none: verdict('NV') }[r.ver]}</td><td>${r.flags.map(f => `<span class="flag">${esc(FLAG_KO[f])}</span>`).join('')}</td></tr>`).join('')
        : `<tr><td colspan="8" class="small">이 유형에 해당하는 행이 없다 — 검사는 했고 0건.</td></tr>`) + `</tbody></table></div></section>`;
    main.innerHTML = h;
    $$('[data-exc]', main).forEach(t => { const f = () => { S.exc = t.dataset.exc; S.all = false; S.row = null; writeHash(true); render(); }; t.onclick = f; t.onkeydown = ev => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); f(); } }; });
    $('#d2-all').onclick = () => { S.all = !S.all; render(); };
    $$('[data-row]', main).forEach(t => { const f = () => { S.row = +t.dataset.row; writeHash(false); $$('[data-row]', main).forEach(x => x.setAttribute('aria-selected', x === t)); d2RowEv(X.rows.find(r => r.i === S.row)); }; t.onclick = f; t.onkeydown = ev => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); f(); } }; });
    if (S.row != null) { const r = X.rows.find(x => x.i === S.row); if (r) d2RowEv(r); }
  }
  function d2RowEv(r) {
    const ex = Object.entries(r.examples || {})[0];
    const FL = Object.fromEntries(D.d2.exceptions.map(e => [e.key, e]));
    openDrawer(`매핑 행 — ${r.ds} ${r.raw}`, `<h3>설계(매핑어휘표${r.xlsxRow ? ' ' + r.xlsxRow + '행' : ' — 행 없음'})</h3>` + kv([['원천 컬럼', `<span class="mono">${esc(r.raw)}</span>`], ['설명', esc(r.desc)], ['어휘', `<span class="mono">${esc(r.terms).replace(/\n/g, '<br>')}</span>`], ['치역', esc(r.range).replace(/\n/g, '<br>')], ['검토상황', esc(r.review)], ['그래프 반영 기재', esc(r.wbGraph || '—')], ['규칙', esc(r.rule).replace(/\n/g, '<br>')], ['비고', esc(r.note).replace(/\n/g, '<br>')]]) +
      `<h3>실측(현행 파일)</h3>` + kv([['원천 머리글에 컬럼', r.rawExists == null ? '—' : (r.rawExists ? '있음' : '없음')], ['정제본에 컬럼', r.cleanExists == null ? '—' : (r.cleanExists ? '있음' : '없음')], ['정제 컬럼 값 있는 행', r.nonEmpty ? `${fmt(r.nonEmpty[0])} / ${fmt(r.nonEmpty[1])}` : '—'],
        ['JSON-LD 트리플(귀속 규칙)', r.gen === 'yes' ? fmt(r.triples) : (r.gen === 'cond' ? `설계 어휘 트리플 없음 — 원천 값은 조건 판정(kogdt:ConditionAssertion) ${fmt(r.condN)}건으로만 반영` : '없음')], ['원천 대조(화면 계보)', Object.keys(r.checkCounts).length ? Object.entries(r.checkCounts).map(([k, v]) => verdict(k) + ' ' + fmt(v)).join(' ') : verdict('NV') + ' 화면 대조 명세 없음'],
        ['원천 대조(독립 재감사)', r.audit ? `${esc(r.audit.status)} · 비교 ${fmt(r.audit.compared)}건 · 불일치 ${fmt(r.audit.bad)} <span class="small mono">${esc(r.audit.checks)}</span>` : '해당 없음'],
        ['자료형', r.dt.length ? `<pre>${esc(JSON.stringify(r.dt, null, 1))}</pre>` : '치역 xsd와 실제가 맞거나 비교 대상 아님']]) +
      `<h3>예외</h3><ul class="small">${r.flags.map(f => `<li><b>${esc(FL[f].label)}</b> — ${esc(FL[f].meaning)}</li>`).join('') || '<li>없음</li>'}</ul>` +
      (ex && ex[1] ? `<h3>대표 계보 사례</h3><p class="small">${Object.entries(ex[1]).map(([st, xs]) => xs.slice(0, 2).map(x => `<button class="link" data-goto="C|${esc(x[0])}|L:${esc(ex[0])}">${esc(x[1])}</button> ${verdict(st)}`).join(' · ')).join(' · ')}</p>` : ''));
  }

  /* ═════════════ P1 보조: 제외 흐름 · 품질 매트릭스 ═════════════ */
  function sceneP(main) {
    const F = P1.flow, src = F.source, parts = F.parts, ok = F.checks.every(c => c[1]);
    let h = head('무엇이 서비스 데이터에서 빠졌고, 빠진 것은 어디에 남아 있는가? (보조 P1)',
      `식품접객업 군산 원천 <b>${fmt(src.n)}행</b> 중 서비스에 포함된 것은 <b>${fmt(parts[0].n)}행(${F.pct.included}%)</b>뿐이다. 나머지는 폐업 ${fmt(parts.find(p => p.key === 'SCOPE_closed').n)}행 · 서비스 업종 아님 ${fmt(parts.find(p => p.key !== 'included' && p.key !== 'SCOPE_closed').n)}행이며 삭제되지 않고 검토 파일에 보존된다.`,
      `흐름의 세 갈래는 원천 키(BSN_LCNS_LEDG_NO)로 서로 겹치지 않고 합이 원천과 같음을 확인했다(${F.checks.filter(c => c[1]).length}/${F.checks.length}). ${esc(F.note)}`);
    // Sankey(직접 그림): 왼쪽 원천 → 오른쪽 세 갈래, 띠 두께 = 행 수
    const W = 760, H = 318, top = 20, hgt = 250, sc = hgt / src.n, gap = 18;
    let y = top, ry = top;
    const totalGap = gap * (parts.length - 1), rsc = (hgt - totalGap) / src.n;
    let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="식품접객업 제외 흐름"><rect x="30" y="${top}" width="16" height="${hgt}" fill="#16323f"/><text x="54" y="${top - 6}" font-size="12" fill="#16323f">원천 ${fmt(src.n)}행</text>`;
    parts.forEach((p, i) => {
      const h0 = p.n * sc, h1 = Math.max(2, p.n * rsc);
      const col = p.key === 'included' ? 'var(--lv2)' : 'var(--lv0)';
      svg += `<path d="M46,${y} C300,${y} 300,${ry} 520,${ry} L520,${ry + h1} C300,${ry + h1} 300,${y + h0} 46,${y + h0} Z" fill="${col}" opacity=".75"><title>${esc(p.label)} ${fmt(p.n)}행</title></path>
        <rect x="520" y="${ry}" width="16" height="${h1}" fill="${p.key === 'included' ? 'var(--lv3)' : '#8a9aa3'}"/><text x="544" y="${h1 >= 34 ? ry + h1 / 2 - 4 : ry + 10}" font-size="12.5" fill="#16323f"><tspan x="544" font-weight="700">${fmt(p.n)}행 (${F.pct[p.key]}%)</tspan><tspan x="544" dy="16">${esc(p.label)}</tspan></text>`;
      y += h0; ry += h1 + gap;
    });
    svg += `</svg>`;
    h += `<div class="p1-grid"><section class="card"><h2>식품접객업: 원천 → 포함 / 제외(보존)</h2>${svg}
      <table class="mrows"><thead><tr><th>갈래</th><th>행</th><th>남아 있는 곳</th></tr></thead><tbody>${parts.map(p => `<tr><td>${esc(p.label)}</td><td>${fmt(p.n)}</td><td class="mono small">${esc(p.file)}</td></tr>`).join('')}</tbody></table>
      <p class="small">업종 제외 내역: ${esc(Object.entries(parts.find(p => p.detail) ? parts.find(p => p.detail).detail : {}).map(([k, v]) => k + ' ' + v).join(' · '))}. 판정 순서: ${esc(F.ruleOrder)}</p>
      <details><summary>상호 배타·완전성 검증 ${ok ? '— 모두 통과' : '— 실패 있음'}</summary>${kv(F.checks.map(c => [c[0], (c[1] ? stBadge('pass', '통과') : stBadge('fail', '실패')) + ' ' + esc(c[2])]))}</details>
      <p class="small">RDF 관계량은 흐름이 아니므로 Sankey로 그리지 않았다.</p></section>`;
    h += `<section class="card"><h2>데이터셋 × 검증 수준</h2><table class="qm"><thead><tr><th>데이터셋</th><th>장소</th><th>원천 레코드</th><th>사실 대조 PASS</th><th>부분 검증</th><th>값 없음</th><th>어휘표 행(대조 없음)</th><th>좌표계 WGS84 선언</th></tr></thead><tbody>` +
      P1.quality.map(q => `<tr><td>${esc(q.label)}</td><td>${fmt(q.places)}</td><td>${fmt(q.records)}</td><td>${fmt(q.lanes.PASS || 0)}</td><td>${fmt(q.lanes.PARTIAL || 0)}</td><td>${fmt(q.lanes.EMPTY || 0)}</td><td>${fmt(q.wbRows)} (${fmt(q.wbUnverified)})</td><td>${q.places ? fmt(q.crs.declared_wgs84 || 0) + ' / ' + fmt(q.places) : '—'}</td></tr>`).join('') +
      `</tbody></table><p class="small">사실 대조·부분 검증·값 없음의 단위는 ‘장소×속성’ 사실 수(장소 수가 아님). 파싱: 트리플 ${fmt(P1.parse.triples)} (생성 로그와 일치) · 형식 오류 리터럴 ${P1.parse.illTyped}. ${esc(P1.parse.note)}.</p>
      <h3>만들지 않은 시각화와 이유</h3><ul class="small"><li><b>지도</b> — 식품접객업·주차장 좌표계가 검증되지 않았다(WGS84 선언은 TourAPI뿐). 미검증 좌표로 위치·거리를 확정처럼 보일 수 있어 만들지 않았다.</li>
      <li><b>전체 force-directed 그래프</b> — 트리플 ${fmt(FULL.counts.triples)}·IRI 관계 ${fmt(FULL.counts.iriRelations)}을 한 화면에 그리면 허브(분류·행정·데이터셋)가 모든 장소를 이어 붙인 것처럼 보인다. 기본 화면에서 배제.</li>
      <li><b>NodeTrix</b> — GDT는 밀집 공동체 그래프가 아니라 출처→장소 허브 구조라 이득이 없다.</li>
      <li><b>UpSet 전체판</b> — 보완 원천이 2종이라 4개 조합 막대가 더 간결하다. 원천이 4종 이상이 되면 도입.</li></ul></section></div>`;
    main.innerHTML = h;
  }

  /* ═════════════ 범위 대화상자·검색·탭 ═════════════ */
  function scopeDialog() {
    const d = $('#scope-dlg');
    $('.box', d).innerHTML = `<div class="row" style="justify-content:space-between"><h2>데이터 범위 — 세 스냅샷을 섞지 않는다</h2><button class="btn" id="sc-close">닫기 ✕</button></div>
      <table><thead><tr><th>범위</th><th>이 화면에서 쓰는 곳</th><th>기준 시점</th><th>파일 · SHA-256(앞 16)</th><th>수치</th><th>검증 수준</th></tr></thead><tbody>` +
      META.scope.map(s => `<tr><td><b>${esc(s.label)}</b></td><td>${esc(s.role)}</td><td>${esc(s.asOf)}</td><td>${s.files.map(f => `<div class="mono">${esc(f.path)}${f.exists ? ` · ${esc(f.sha256.slice(0, 16))} · ${fmt(f.bytes)} B` : ' · (없음)'}</div>`).join('')}</td>
        <td class="small">${Object.entries(s.counts).filter(([k, v]) => v != null).map(([k, v]) => `${({ triples: '트리플', places: '장소', iriRelations: 'IRI 관계', candidates: '동일성 후보', sharedLinks: '같은 contentid 연결' })[k] || k} ${fmt(v)}`).join('<br>')}</td><td class="small">${esc(s.verification)}</td></tr>`).join('') +
      `</tbody></table><p class="small">IRI 기준: <span class="mono">${esc(META.iri.base)}</span> · ${esc(META.iri.hostsFull)} · localhost ${esc(META.iri.localhost)} · ${esc(META.iri.excluded)}</p>
      <p class="small">화면 데이터 생성 ${esc(META.generatedAt)} · 생성기 <span class="mono">${esc(META.builder)}</span> · 계보 엔진 <span class="mono">${esc(META.engine.file)}</span>(12-04에 주소·우편번호·기준일 대조 명세를 새 그래프 구조에 맞춰 고친 판을 그대로 불러 씀)</p>`;
    d.hidden = false; $('#sc-close').focus();
    $('#sc-close').onclick = () => { d.hidden = true; $('#scope-chip').focus(); };
  }
  function setupSearch() {
    const inp = $('#q'), ul = $('#q-list');
    let items = [], cur = -1;
    const close = () => { ul.hidden = true; inp.setAttribute('aria-expanded', 'false'); cur = -1; };
    inp.oninput = () => {
      const q = inp.value.trim().toLowerCase();
      if (!q) return close();
      items = IDX.rows.filter(r => String(r[1]).toLowerCase().includes(q)).slice(0, 40);
      ul.innerHTML = items.length ? items.map((r, i) => `<li role="option" id="qo${i}" data-id="${esc(r[0])}" aria-selected="false"><span>${esc(r[1])}</span><span class="small">${esc(SRC[r[2]] || r[2])}${r[4] ? ' · 표본' : ''}</span></li>`).join('') : '<li class="small">결과 없음</li>';
      ul.hidden = false; inp.setAttribute('aria-expanded', 'true'); cur = -1;
      $$('li[data-id]', ul).forEach(li => li.onmousedown = ev => { ev.preventDefault(); pick(li.dataset.id); });
    };
    const pick = id => {
      inp.value = ''; close(); selectPlace(id, false);
      if (S.scene === 'A' || S.scene === 'P' || (S.scene === 'D' && (S.sub === 'd2' || !byId[id].nCand))) S.scene = 'B';
      if (S.scene === 'D') S.cand = null;
      closeDrawer(); writeHash(true); render();
    };
    inp.onkeydown = ev => {
      const lis = $$('li[data-id]', ul);
      if (ev.key === 'ArrowDown' || ev.key === 'ArrowUp') { ev.preventDefault(); if (!lis.length) return; cur = (cur + (ev.key === 'ArrowDown' ? 1 : -1) + lis.length) % lis.length; lis.forEach((li, i) => li.setAttribute('aria-selected', i === cur)); inp.setAttribute('aria-activedescendant', 'qo' + cur); lis[cur].scrollIntoView({ block: 'nearest' }); }
      else if (ev.key === 'Enter') { const li = lis[cur >= 0 ? cur : 0]; if (li) pick(li.dataset.id); }
      else if (ev.key === 'Escape') close();
    };
    inp.onblur = () => setTimeout(close, 150);
  }
  function render() {
    syncSel();
    $$('#tabs [role=tab]').forEach(t => { const on = t.dataset.scene === S.scene; t.setAttribute('aria-selected', on); t.tabIndex = on ? 0 : -1; });
    const main = $('#main');
    ({ A: sceneA, B: sceneB, C: sceneC, D: sceneD, P: sceneP })[S.scene](main);
  }
  function init() {
    $('#scope-chip').innerHTML = `범위: <b>${esc(FULL.label)}</b> · ${esc(FULL.asOf)} · 트리플 ${fmt(FULL.counts.triples)} ▾`;
    $('#scope-chip').title = `장소 ${fmt(FULL.counts.places)} · 눌러서 표본(11-24)·중간발표(11-10) 수치와 구분해 보기`;
    $('#scope-chip').onclick = scopeDialog;
    $('#sel-chip button').onclick = () => { S.place = null; S.prop = null; S.cand = null; S.bExp = []; S.aSeg = null; closeDrawer(); writeHash(true); render(); toast('선택을 해제했습니다'); };
    $('#dr-close').onclick = closeDrawer;
    const tabs = $$('#tabs [role=tab]');
    tabs.forEach((t, i) => {
      t.onclick = () => go(t.dataset.scene);
      t.onkeydown = ev => { if (ev.key === 'ArrowRight' || ev.key === 'ArrowLeft') { ev.preventDefault(); const n = tabs[(i + (ev.key === 'ArrowRight' ? 1 : -1) + tabs.length) % tabs.length]; n.focus(); n.click(); } };
    });
    document.addEventListener('keydown', ev => { if (ev.key === 'Escape') { if (!$('#scope-dlg').hidden) { $('#scope-dlg').hidden = true; } else closeDrawer(); } });
    setupSearch();
    window.addEventListener('popstate', () => { readHash(); closeDrawer(); render(); });
    readHash(); render();
    window.GDTR_API = { S, loadPlace, byId };
  }
  init();
})();
