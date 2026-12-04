/* GDT 매핑 보기 확장: 연동된 다중 뷰
   E 개요 · A 데이터 계보 · B RDF 관계 그래프 · C 매핑 매트릭스 · D 동일 장소 후보
   - 외부 라이브러리·CDN 없이 동작한다(file:// 로 열어도 됨). 장소 상세는 data/shards/*.js 를 필요할 때만 읽는다.
   - 기존 화면 스크립트가 전역 함수(render, graph, raw …)를 쓰므로 이 파일은 즉시 실행 함수 안에 둔다.
   - 보기 전용: 판정 저장·병합·owl:sameAs 생성 기능이 없다. */
(function () {
  'use strict';
  const ASSET = (document.currentScript && document.currentScript.src.replace(/[^/]*$/, '')) || 'GDT_매핑_보기_assets/';
  const M = window.GDTV_META, IDX = window.GDTV_INDEX, MX = window.GDTV_MATRIX, CANDS = window.GDTV_CANDS;
  const root = document.getElementById('gdtv'), nav = document.getElementById('gdtv-nav');
  const legacyMain = document.getElementById('legacy-main');
  if (!root || !nav) return;
  if (!M || !IDX || !MX || !CANDS) {
    root.innerHTML = '<div class="empty"><b>확장 보기 데이터 파일을 찾지 못했습니다.</b><br>저장소 루트에서 <span class="mono">py -3.12 -I -X utf8 reports/gdt-rdf-visualization-2026-12-03/visualization/tools/build_viz_data.py</span> 를 실행한 뒤 새로고침하세요. 기존 매핑 보기 탭은 그대로 쓸 수 있습니다.</div>';
    return;
  }

  // ───────── 공통 도우미 ─────────
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const esc = x => String(x ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = n => (n === null || n === undefined || n === '') ? '—' : Number(n).toLocaleString('ko-KR');
  const BASE = M.context.base;               // https://knowledgemap.kr/kogdt/
  const HOST = BASE.replace(/\/kogdt\/$/, ''); // https://knowledgemap.kr
  const full = iri => { if (!iri) return ''; if (/^https?:/.test(iri)) return iri; if (iri.startsWith('/')) return HOST + iri; const i = iri.indexOf(':'); if (i > 0 && M.context.prefixes[iri.slice(0, i)]) return M.context.prefixes[iri.slice(0, i)] + iri.slice(i + 1); return BASE + iri; };
  const short = iri => String(iri || '').replace(/^\/kogdt\//, '');
  const tail = v => String(v || '').split('/').pop();
  const refOf = v => (v && typeof v === 'object') ? (v['@id'] ?? v['@value']) : v;
  const litOf = v => (v && typeof v === 'object') ? (v['@value'] ?? v['@id']) : v;
  const asList = v => v === undefined || v === null ? [] : Array.isArray(v) ? v : [v];
  const SRC = M.srcLabels, BITS = M.srcBits;
  const SPECS = M.lineageSpecs;

  const COLS = IDX.cols, ROWS = IDX.rows.map(r => Object.fromEntries(COLS.map((c, i) => [c, r[i]])));
  const byId = Object.fromEntries(ROWS.map(r => [r.id, r]));
  ROWS.sort((a, b) => String(a.name).localeCompare(String(b.name), 'ko'));
  const candById = Object.fromEntries(CANDS.rows.map(c => [c.id, c]));
  const SAMPLE = new Set(M.scopes.sample.ids);

  const ST = { PASS: ['pass', 'PASS'], PARTIAL: ['partial', '부분 검증'], NOT_TRACEABLE: ['na', '추적 불가'], MISMATCH: ['mismatch', 'MISMATCH'], EMPTY: ['na', '값 없음'] };
  const stBadge = s => { const v = ST[s] || ['na', s || '—']; return '<span class="st ' + v[0] + '">' + esc(v[1]) + '</span>'; };
  const STEP = M.stepCodes;
  const stepSym = { S: '=', R: '⇄', U: '?', N: '?', M: '✗', T: '–', '-': '·', E: '∅' };

  // ───────── 상태·주소 ─────────
  const VIEWS = {
    legacy: { q: '' },
    overview: { q: '데이터가 어느 단계에서 얼마나 남았고, RDF의 연결은 어떤 종류인가?', list: false },
    lineage: { q: '이 JSON-LD 속성은 어디서 왔으며 어떤 변환을 거쳤나?', list: 'place' },
    graph: { q: '선택 장소가 무엇과, 어떤 근거로 연결되는가?', list: 'place' },
    matrix: { q: '매핑어휘표의 컬럼 중 실제 JSON-LD까지 연결·검증된 것은 무엇인가?', list: false },
    er: { q: '왜 같은 장소의 후보이며, 왜 아직 확정되지 않았는가?', list: 'cand' },
  };
  const S = {
    view: 'overview', scope: 'full', ds: '', flag: '', q: '', sel: null, cand: null, row: null, col: null, lane: null, laneStage: null,
    linFilter: 'all', mx: { ds: '', review: '', check: '', q: '', sort: 'order' }, erFilter: '',
    g: { cats: { provenance: true, semantic: true, identity: true, spatial: true, condition: false, attribute: false }, spatialMax: 8, expanded: [], focus: null, vb: null, labels: true },
  };

  function readHash() {
    const h = new URLSearchParams(location.hash.slice(1));
    if (!h.get('v')) { return (h.get('tab') || h.get('only')) ? { view: 'legacy' } : {}; }
    return { view: h.get('v'), sel: h.get('id') || null, cand: h.get('c') || null, row: h.get('r') ? +h.get('r') : null, scope: h.get('s') === 'sample' ? 'sample' : 'full' };
  }
  function writeHash(push) {
    if (S.view === 'legacy') return;
    const h = new URLSearchParams();
    h.set('v', S.view);
    if (S.sel) h.set('id', S.sel);
    if (S.cand) h.set('c', S.cand);
    if (S.row !== null && S.row !== undefined) h.set('r', S.row);
    if (S.scope === 'sample') h.set('s', 'sample');
    const url = '#' + h.toString();
    if (url === location.hash) return;
    (push ? history.pushState : history.replaceState).call(history, null, '', url);
  }
  window.addEventListener('popstate', () => { applyHash(); renderAll(); });
  function applyHash() {
    const h = readHash();
    if (h.view && VIEWS[h.view]) S.view = h.view;
    if ('sel' in h) S.sel = h.sel && byId[h.sel] ? h.sel : null;
    if ('cand' in h) S.cand = h.cand && candById[h.cand] ? h.cand : null;
    if ('row' in h) S.row = h.row;
    if ('scope' in h) S.scope = h.scope;
  }

  // ───────── 샤드 지연 로드 ─────────
  const shardCache = {}, shardWait = {};
  window.GDTV_SHARD = function (k, d) { shardCache[k] = d; (shardWait[k] || []).forEach(f => f[0](d)); delete shardWait[k]; };
  function loadShard(k) {
    if (shardCache[k]) return Promise.resolve(shardCache[k]);
    return new Promise((res, rej) => {
      if (shardWait[k]) { shardWait[k].push([res, rej]); return; }
      shardWait[k] = [[res, rej]];
      const s = document.createElement('script');
      s.src = ASSET + 'data/shards/s' + String(k).padStart(3, '0') + '.js';
      s.onerror = () => { (shardWait[k] || []).forEach(f => f[1](new Error('상세 데이터 파일을 읽지 못했습니다: ' + s.src.split('/').slice(-2).join('/')))); delete shardWait[k]; };
      document.head.appendChild(s);
    });
  }
  function getPlace(id) { const r = byId[id]; if (!r) return Promise.resolve(null); return loadShard(r.shard).then(d => d[id] || null); }

  // ───────── 뼈대 ─────────
  root.innerHTML = `
  <div class="gv-top">
    <div class="gv-q"><span class="qlabel">이 화면이 답하는 질문</span><span class="qtext" id="gv-q"></span></div>
    <div class="gv-scope" id="gv-scope"></div>
    <div class="gv-controls">
      <span class="grp" role="group" aria-label="자료 범위">
        <button type="button" data-scope="full">전체 그래프</button><button type="button" data-scope="sample">표본 21곳</button>
      </span>
      <label>데이터셋 <select id="gv-ds"><option value="">전체</option></select></label>
      <label>조건 <select id="gv-flag"><option value="">전체</option><option value="cand">동일성 후보 있음</option><option value="spatial">근접 주차 후보 있음</option><option value="partial">계보 부분 검증 포함</option><option value="mismatch">계보 불일치 포함</option></select></label>
      <input type="search" id="gv-q-in" placeholder="장소명·ID 검색 (예: 갈비스토리)" aria-label="장소 검색">
      <button type="button" id="gv-clear">선택 해제</button>
      <span class="small" id="gv-asof"></span>
    </div>
    <details class="help"><summary>범례·용어 도움말</summary>
      <dl>
        <dt>확정 출처 연계</dt><dd>같은 contentid(ID 규칙)로 입증된 원천 레코드 연결 — 실선. <span class="st confirmed">ID 규칙 확정</span></dd>
        <dt>분류·행정 참조</dt><dd>skos:Concept·AdminArea 허브를 가리킴 — 가는 실선. 같은 허브를 공유해도 장소끼리 연결된 것이 아님</dd>
        <dt>동일 장소 후보</dt><dd>이름·거리 휴리스틱 MatchCandidate — 파선. <span class="st undecided">UNDECIDED</span> 미결정, 병합·owl:sameAs 없음</dd>
        <dt>공간 근접 후보</dt><dd>반경 300m 주차 SpatialRelation — 점선. 이용 가능 여부·좌표계 미검증</dd>
        <dt>rdf:type</dt><dd>클래스 지정(무엇의 한 종류인가)일 뿐, 두 장소가 같다는 진술이 아님</dd>
        <dt>계보 단계 기호</dt><dd>= 값 동일 · ⇄ 규칙 변환 재현 일치 · ? 규칙 재현 안 함/설명 안 됨 · ✗ 불일치 · – 추적 불가 · ∅ 값 없음 · · 단계 없음</dd>
        <dt>계보 판정</dt><dd>${stBadge('PASS')} 모든 단계 재현 일치 ${stBadge('PARTIAL')} 일부 단계를 이 화면이 재현하지 못함 ${stBadge('MISMATCH')} 불일치 ${stBadge('NOT_TRACEABLE')} 원천 행을 찾지 못함</dd>
        <dt>설계 vs 실측</dt><dd><span class="st design">설계</span> 매핑어휘표의 검토상황(사람이 적은 값) · 실측 = 현행 파일에서 이 화면이 센 값. 두 축은 독립</dd>
      </dl>
    </details>
  </div>
  <div class="gv-body" id="gv-body">
    <aside class="panel gv-list" id="gv-list" aria-label="목록"></aside>
    <div class="panel gv-main" id="gv-main" role="region" aria-live="polite"></div>
    <aside class="panel gv-evidence" id="gv-ev" aria-label="증거 패널"></aside>
  </div>`;
  [...new Set(ROWS.map(r => r.src))].forEach(s => { const o = document.createElement('option'); o.value = 'src:' + s; o.textContent = (SRC[s] || s) + ' 장소'; $('#gv-ds').append(o); });
  [['accessibility', 'Accessibility 연결 있음'], ['pettour', 'PetTour 연결 있음']].forEach(([k, t]) => { const o = document.createElement('option'); o.value = 'mask:' + k; o.textContent = t; $('#gv-ds').append(o); });

  $$('[data-scope]', root).forEach(b => b.onclick = () => { S.scope = b.dataset.scope; writeHash(false); renderAll(); });
  $('#gv-ds').onchange = e => { S.ds = e.target.value; renderList(); };
  $('#gv-flag').onchange = e => { S.flag = e.target.value; renderList(); };
  $('#gv-q-in').oninput = e => { S.q = e.target.value.trim(); renderList(); };
  $('#gv-clear').onclick = () => { S.sel = null; S.cand = null; S.lane = null; S.row = null; S.col = null; S.g.expanded = []; S.g.focus = null; S.g.vb = null; writeHash(true); renderAll(); };
  $$('[data-view]', nav).forEach(b => b.onclick = () => go(b.dataset.view));

  function go(view, extra = {}) {
    if (view === 'legacy') syncToLegacy();
    if (S.view === 'legacy' && view !== 'legacy') syncFromLegacy();
    Object.assign(S, extra);
    S.view = view;
    if (view === 'legacy') { history.pushState(null, '', location.pathname + location.search + '#'); }
    else writeHash(true);
    renderAll();
    window.scrollTo({ top: 0 });
  }
  // 기존 화면(전역 let selected · function render)과 선택 공유
  function syncFromLegacy() { try { if (typeof selected !== 'undefined' && selected) { const id = '/kogdt/' + selected; if (byId[id]) S.sel = id; } } catch (e) { /* 기존 화면 없음 */ } }
  function syncToLegacy() {
    try {
      if (S.sel && SAMPLE.has(S.sel) && typeof window.render === 'function') {
        // eslint-disable-next-line no-undef
        selected = S.sel.replace(/^\/kogdt\//, ''); const f = document.getElementById('filter'); if (f) f.value = ''; window.render();
      }
    } catch (e) { /* 무시 */ }
  }

  // ───────── 공통 렌더 ─────────
  function renderAll() {
    const v = S.view;
    $$('[data-view]', nav).forEach(b => b.setAttribute('aria-selected', b.dataset.view === v ? 'true' : 'false'));
    const isLegacy = v === 'legacy';
    if (legacyMain) legacyMain.hidden = !isLegacy;
    root.hidden = isLegacy;
    if (isLegacy) return;
    $('#gv-q').textContent = VIEWS[v].q;
    $$('[data-scope]', root).forEach(b => b.setAttribute('aria-pressed', b.dataset.scope === S.scope ? 'true' : 'false'));
    const f = M.scopes.full, s = M.scopes.sample;
    $('#gv-scope').innerHTML = S.scope === 'full'
      ? `자료 범위: <b>전체 그래프</b> <span class="mono">${esc(f.file)}</span> · ${esc(f.asOf)} · 트리플 ${fmt(f.triples)} · Place ${fmt(f.placesTotal)} (기본 ${fmt(Object.values(f.corePlaces).reduce((a, b) => a + b, 0))} + 보조 무장애 ${fmt(f.placesBySrc.barrierfree || 0)})`
      : `자료 범위: <b>표본 21곳</b> — 목록은 <span class="mono">${esc(s.file)}</span>(${esc(s.asOf)})의 장소 IRI로 거르고, <b>값·계보·그래프는 현행 전체 그래프(${esc(f.asOf.split(' ')[0])})</b>에서 보여 줍니다. 표본 파일 자체의 수치(트리플 ${fmt(s.triples)})는 개요의 표본 카드에만 씁니다.`;
    $('#gv-asof').textContent = '화면 데이터 생성 ' + M.generatedAt.replace('T', ' ').slice(0, 16) + ' KST';
    const body = $('#gv-body');
    body.classList.toggle('nolist', !VIEWS[v].list);
    renderList();
    const main = $('#gv-main');
    main.innerHTML = '';
    if (v === 'overview') vOverview(main);
    if (v === 'lineage') vLineage(main);
    if (v === 'graph') vGraph(main);
    if (v === 'matrix') vMatrix(main);
    if (v === 'er') vER(main);
  }

  function placeFiltered() {
    const q = S.q.toLowerCase();
    return ROWS.filter(r => {
      if (S.scope === 'sample' && !r.sample) return false;
      if (S.ds.startsWith('src:') && r.src !== S.ds.slice(4)) return false;
      if (S.ds.startsWith('mask:') && !(r.srcMask & BITS[S.ds.slice(5)])) return false;
      if (S.flag === 'cand' && !r.nCand) return false;
      if (S.flag === 'spatial' && !r.nSpatial) return false;
      if (S.flag === 'partial' && !r.linPartial) return false;
      if (S.flag === 'mismatch' && !r.linMismatch) return false;
      if (q && !(String(r.name).toLowerCase().includes(q) || r.id.toLowerCase().includes(q))) return false;
      return true;
    });
  }
  function renderList() {
    const el = $('#gv-list'), kind = VIEWS[S.view] && VIEWS[S.view].list;
    if (!kind) { el.innerHTML = ''; return; }
    if (kind === 'cand') return renderCandList(el);
    const rows = placeFiltered(), LIMIT = 300;
    const srcs = r => Object.keys(BITS).filter(k => r.srcMask & BITS[k]).map(k => SRC[k].replace('(보조)', '')).join('·');
    el.innerHTML = `<div class="lhead">장소 ${fmt(rows.length)}곳${rows.length > LIMIT ? ` 중 ${LIMIT}곳 표시 — 검색·필터로 좁히세요` : ''}</div>` +
      (rows.length ? '<ol>' + rows.slice(0, LIMIT).map(r => `<li><button type="button" data-pid="${esc(r.id)}" aria-current="${r.id === S.sel}"><span class="nm">${esc(r.name)}</span>${r.sample ? ' <span class="chip">표본</span>' : ''}<br><span class="sub">${esc(srcs(r))} · ${esc(r.catLabel)}${r.nCand ? ' · 후보 ' + r.nCand : ''}${r.nSpatial ? ' · 근접 ' + r.nSpatial : ''}</span></button></li>`).join('') + '</ol>'
        : '<div class="empty">조건에 맞는 장소가 없습니다. 검색어나 필터를 바꾸세요.</div>');
    $$('[data-pid]', el).forEach(b => b.onclick = () => selectPlace(b.dataset.pid));
  }
  function selectPlace(id, view) {
    S.sel = id; S.lane = null; S.g.expanded = []; S.g.focus = null; S.g.vb = null;
    if (view) S.view = view;
    writeHash(true); renderAll();
  }
  function setEv(html) { $('#gv-ev').innerHTML = html; bindJumps($('#gv-ev')); }
  function bindJumps(el) {
    $$('[data-goto]', el).forEach(b => b.onclick = () => { const [view, id] = b.dataset.goto.split('|'); if (view === 'er') go('er', { cand: id }); else selectPlace(id, view); });
  }
  const kv = rows => '<table class="kv">' + rows.filter(r => r).map(([k, v]) => `<tr><th>${esc(k)}</th><td>${v}</td></tr>`).join('') + '</table>';
  function hlJson(obj, key) {
    let s = esc(JSON.stringify(obj, null, 2));
    if (key) { const k = esc(JSON.stringify(key)); s = s.split('\n').map(l => l.trimStart().startsWith(k + ':') ? '<span class="hl">' + l + '</span>' : l).join('\n'); }
    return '<pre>' + s + '</pre>';
  }
  const REP = [ // 대표 사례(실제 그래프에 있는 장소)
    ['/kogdt/place/foodservice/2010001002181158', '갈비스토리 (Foodservice)'],
    ['/kogdt/place/tourapi/2568281', '갈비스토리 (TourAPI·무장애·반려)'],
    ['/kogdt/place/tourapi/2605528', '경암동 철길마을 (반려동물 안내)'],
    ['/kogdt/place/parking/PARK-0040', '주차장 PARK-0040'],
  ].filter(x => byId[x[0]]);
  function emptyPick(view, what) {
    return `<div class="empty"><b>${esc(what)}</b><br>왼쪽 목록에서 장소를 고르거나 대표 사례로 시작하세요.<div class="cases">${REP.map(([id, t]) => `<button type="button" data-goto="${view}|${esc(id)}">${esc(t)}</button>`).join('')}</div></div>`;
  }
  function loading(el, what) { el.innerHTML = '<div class="empty">' + esc(what) + ' 불러오는 중…</div>'; }
  function failed(el, err) { el.innerHTML = '<div class="empty"><b>오류</b> ' + esc(err.message || err) + '</div>'; }
  function placeHeader(r, p) {
    const n = p.nodes[r.id];
    return `<div><h3>${esc(r.name)} ${r.sample ? '<span class="chip">표본 21곳 포함</span>' : ''}</h3>
      <div class="small mono">${esc(full(r.id))}</div>
      <div class="small">@type ${asList(n['@type']).map(t => '<span class="chip">' + esc(t) + '</span>').join('')} · 원천 ${Object.keys(BITS).filter(k => r.srcMask & BITS[k]).map(k => esc(SRC[k])).join(' · ')}</div></div>`;
  }

  // ═════════ E. 개요 ═════════
  function vOverview(main) {
    const f = M.scopes.full, s = M.scopes.sample, m = M.scopes.midterm;
    const scopeCard = (key, title, rows, src, note) => `<button type="button" class="card ${S.scope === key ? 'cur' : ''}" data-ev="scope:${key}"><div class="k">${esc(title)}</div>${rows.map(([k, v]) => `<div class="v">${v} <small>${esc(k)}</small></div>`).join('')}<div class="d">${esc(src)}</div>${note ? '<div class="d">' + esc(note) + '</div>' : ''}</button>`;
    let h = `<h3>숫자 범위 안내 <span class="small">세 묶음은 서로 다른 모집단·시점입니다. 섞어 읽지 마세요.</span></h3><div class="cards">` +
      scopeCard('full', '현행 전체 그래프 · ' + f.asOf, [['트리플', fmt(f.triples)], ['Place 노드', fmt(f.placesTotal)], ['노드 간 IRI 관계(rdf:type 제외)', fmt(f.iriRelations)]], f.file + ' · rdflib 재해석', '') +
      scopeCard('sample', '표본 21곳 · ' + s.asOf, [['트리플', fmt(s.triples)], ['IRI 관계(rdf:type 제외)', fmt(s.iriRelations) + ' / 문서 내부 ' + fmt(s.iriInternal)], ['동일성 후보', fmt(s.matchCandidates) + '건']], s.file + ' · rdflib 재해석', '') +
      `<button type="button" class="card" data-ev="scope:midterm"><div class="k">${esc(m.label)} · ${esc(m.asOf)}</div><div class="v">${fmt(m.triples)} <small>트리플(당시 메모리 해석)</small></div><div class="v">${fmt(m.sharedContentIdLinks)} <small>같은 contentid 연결</small></div><div class="v">${fmt(m.matchCandidates)} <small>동일성 후보</small></div><div class="d">${esc(m.source)} — 현행 수치 아님</div></button></div>`;
    // 관계 범주
    const edgeSvg = k => { const st = { provenance: 'stroke:#173c50;stroke-width:2', semantic: 'stroke:#8fa6b3;stroke-width:1.5', identity: 'stroke:#a8461a;stroke-width:2;stroke-dasharray:7 4', spatial: 'stroke:#00701a;stroke-width:2;stroke-dasharray:2 3', condition: 'stroke:#8a8f98;stroke-width:1.5;stroke-dasharray:6 2 1 2' }[k]; return `<svg viewBox="0 0 56 10" aria-hidden="true"><line x1="0" y1="5" x2="56" y2="5" style="${st}"/></svg>`; };
    h += `<div class="sec"><h3>관계 범주별 연결 <span class="small">전체 그래프 기준 · 트리플 수가 많다고 장소 간 연결성이 좋다는 뜻이 아닙니다</span></h3><div class="cards relcards">` +
      M.relations.map(r => `<button type="button" class="card" data-ev="rel:${r.key}"><div class="k">${esc(r.label)}</div>${edgeSvg(r.key)}<div class="v">${fmt(r.triples)} <small>IRI 트리플</small></div><div class="v">${fmt(r.places)} <small>장소</small></div><div class="d">${esc(r.placesNote)}</div></button>`).join('') +
      `</div><p class="small">장소→장소를 직접 잇는 술어는 <b>${fmt(f.directPlaceToPlace)}건</b>입니다. 장소 사이 관계는 매개 노드(SpatialRelation ${fmt(f.spatialRelations)} · MatchCandidate ${fmt(f.matchCandidates)})로만 표현되며 모두 후보 상태입니다.</p></div>`;
    // 단계 흐름
    h += `<div class="sec"><h3>단계별 남은 수 <span class="small">원천 → 군산 범위 → 정제 → 계약 → JSON-LD. 막대 클릭 시 수치 출처. 단위(행·장소·레코드)가 단계마다 다릅니다</span></h3><div class="flow">` +
      M.flow.map((d, di) => {
        const nat = d.stages[0].stage.includes('전국') ? d.stages[0] : null;
        const st = nat ? d.stages.slice(1) : d.stages, mx = Math.max(...st.map(x => x.count));
        return `<div class="ds"><b>${esc(d.dataset)}</b>${nat ? `<div class="pre">${esc(nat.stage)} ${fmt(nat.count)}${esc(nat.unit)}에서 추출 (막대 척도 밖)</div>` : ''}` +
          st.map((x, i) => `<button type="button" class="bar" data-ev="flow:${di}:${d.stages.indexOf(x)}"><span>${esc(x.stage)}</span><span class="track"><span class="fill" style="width:${Math.max(1.5, 100 * x.count / mx).toFixed(1)}%"></span></span><span class="num">${fmt(x.count)} <span class="muted">${esc(x.unit.split('(')[0])}</span></span></button>`).join('') + '</div>';
      }).join('') + '</div></div>';
    // UpSet
    const U = M.upset, mxu = Math.max(...U.combos.map(c => c[1]));
    h += `<div class="sec"><h3>공유 ID로 입증된 원천 조합 <span class="small">TourAPI 장소 ${fmt(U.combos.reduce((a, c) => a + c[1], 0))}곳 · 근거: ${esc(U.basis)}</span></h3>
      <table class="upset" style="width:auto"><thead><tr>${U.sets.map(x => `<th>${esc(SRC[x])}</th>`).join('')}<th style="text-align:left">장소 수</th></tr></thead><tbody>` +
      U.combos.map(([sets, n]) => `<tr>${U.sets.map(x => `<td><span class="dot ${sets.includes(x) ? 'on' : ''}" title="${esc(SRC[x])} ${sets.includes(x) ? '포함' : '없음'}"></span></td>`).join('')}<td style="text-align:left;min-width:260px"><button type="button" class="link" data-ev="upset">${fmt(n)}곳</button><div class="ub" style="width:${(220 * n / mxu).toFixed(0)}px"></div></td></tr>`).join('') +
      `</tbody></table><p class="small"><span class="st undecided">교집합 아님</span> 이름·좌표가 비슷한 TourAPI↔Foodservice 후보 ${fmt(U.candidatesBySides.reduce((a, c) => a + c[1], 0))}쌍은 같은 개체로 입증되지 않았으므로 위 집합에 합치지 않았습니다(D 탭).</p></div>`;
    // 품질
    h += `<div class="sec"><h3>품질 요약 <span class="small">각 카드는 별개의 검사입니다</span></h3><div class="cards">` +
      M.quality.map((q, i) => `<button type="button" class="card" data-ev="q:${i}"><div class="k">${esc(q.title)} ${stBadge(q.status)}</div><div class="d" style="font-size:13px;color:var(--ink);font-weight:600">${esc(q.value)}</div><div class="d">${esc(q.detail.slice(0, 120))}${q.detail.length > 120 ? '…' : ''}</div></button>`).join('') + '</div></div>';
    main.innerHTML = h;
    $$('[data-ev]', main).forEach(b => b.onclick = () => overviewEv(b.dataset.ev));
    if (!$('#gv-ev').dataset.keep) overviewEv('scope:' + S.scope);
  }
  function overviewEv(key) {
    const [k, a, b] = key.split(':');
    if (k === 'scope') {
      const sc = M.scopes[a];
      const rows = Object.entries(sc).filter(([kk]) => !['ids', 'nodesByType', 'relByPred', 'label'].includes(kk)).map(([kk, v]) => [kk, v && typeof v === 'object' ? Object.entries(v).map(([a, b]) => esc(a) + ' ' + esc(typeof b === 'number' ? fmt(b) : b)).join('<br>') : esc(typeof v === 'number' ? fmt(v) : v)]);
      let extra = '';
      if (a === 'full') extra = '<h4>노드 종류별 수</h4>' + kv(Object.entries(sc.nodesByType).map(([t, n]) => [t, fmt(n)])) + '<h4>IRI 관계 술어별(rdf:type 제외)</h4>' + kv(Object.entries(sc.relByPred).slice(0, 30).map(([t, n]) => [t, fmt(n)]));
      if (a === 'sample') extra = '<h4>표본 장소 IRI</h4><div class="small">' + sc.ids.map(id => `<button type="button" class="link" data-goto="lineage|${esc(id)}">${esc(byId[id] ? byId[id].name : id)}</button>`).join(' · ') + '</div>';
      return setEv(`<div class="ehead">자료 범위</div><h3>${esc(sc.label)}</h3>` + kv(rows) + extra);
    }
    if (k === 'rel') { const r = M.relations.find(x => x.key === a); return setEv(`<div class="ehead">관계 범주</div><h3>${esc(r.label)}</h3><p class="small">${esc(r.meaning)}</p>` + kv([['IRI 트리플', fmt(r.triples)], ['장소', fmt(r.places) + ' — ' + esc(r.placesNote)], ...Object.entries(r.detail).map(([x, y]) => [x, fmt(y)])]) + `<p class="small">출처: ${esc(M.scopes.full.file)}를 rdflib로 해석해 술어별로 센 값</p>`); }
    if (k === 'flow') { const d = M.flow[+a], x = d.stages[+b]; return setEv(`<div class="ehead">단계별 수치 출처</div><h3>${esc(d.dataset)} · ${esc(x.stage)}</h3>` + kv([['수', fmt(x.count)], ['단위', esc(x.unit)], ['출처', '<span class="mono">' + esc(x.source) + '</span>']]) + '<h4>이 데이터셋의 전체 단계</h4>' + kv(d.stages.map(y => [y.stage, fmt(y.count) + ' ' + esc(y.unit)]))); }
    if (k === 'upset') { const U = M.upset; return setEv(`<div class="ehead">공유 ID 조합</div><h3>같은 contentid로 입증된 연결</h3>` + kv([['근거', esc(U.basis)], ...Object.entries(U.linkBasis).map(([x, y]) => ['계약 링크 ' + x, fmt(y)]), ...U.combos.map(([s_, n]) => [s_.map(x => SRC[x]).join(' + '), fmt(n) + '곳'])]) + '<p class="small">ANCHOR = 장소의 기준 원천 레코드, SHARED_CONTENT_ID = 같은 contentid를 가진 무장애·반려동물 레코드. 이름·좌표 후보는 여기에 없습니다.</p>'); }
    if (k === 'q') { const q = M.quality[+a]; return setEv(`<div class="ehead">품질 검사</div><h3>${esc(q.title)} ${stBadge(q.status)}</h3><p><b>${esc(q.value)}</b></p><p class="small">${esc(q.detail)}</p>` + kv([['입력', q.source.map(x => '<span class="mono">' + esc(x) + '</span>').join('<br>')]])); }
  }

  // ═════════ A. 데이터 계보 ═════════
  function vLineage(main) {
    if (!S.sel) { main.innerHTML = emptyPick('lineage', '계보를 볼 장소를 선택하세요.'); bindJumps(main); setEv(lineageHelp()); return; }
    const r = byId[S.sel];
    loading(main, '계보');
    getPlace(S.sel).then(p => {
      if (S.view !== 'lineage' || S.sel !== r.id) return;
      if (!p) return failed(main, new Error('이 장소의 상세 데이터가 없습니다'));
      const lanes = p.lineage.map(l => Object.fromEntries(M.lineageLaneCols.map((c, i) => [c, l[i]])));
      const shown = lanes.filter(l => S.linFilter === 'all' || (S.linFilter === 'issue' ? l.overall !== 'PASS' : ['name', 'address', 'latitude', 'longitude', 'category', 'licenseDate'].includes(SPECS[l.spec].term)));
      const counts = {}; lanes.forEach(l => counts[l.overall] = (counts[l.overall] || 0) + 1);
      let h = `<div class="lin-head">${placeHeader(r, p)}<div><label class="small">표시 <select id="lin-f"><option value="all">전체 속성 (${lanes.length})</option><option value="main">대표 속성</option><option value="issue">PASS 아닌 것</option></select></label></div></div>
        <p class="small">판정: ${Object.entries(counts).map(([k, n]) => stBadge(k) + ' ' + n).join(' ')} · 원천 값은 빌더가 <b>저장소의 원천 파일에서 직접 읽은 값</b>입니다(기존 화면 HTML에 내장된 값이 아님). 칸을 누르면 오른쪽에 파일·행·규칙·코드가 나옵니다.</p>`;
      if (!lanes.length) h += '<div class="empty">이 장소에 정의된 계보 명세가 없습니다(추적 불가).</div>';
      h += '<div class="lin-grid" role="table" aria-label="속성 계보"><div class="colh">속성 / 판정</div><div class="colh">① 원천 파일·컬럼</div><div class="colh"></div><div class="colh">② 정제 CSV</div><div class="colh"></div><div class="colh">③ 계약 표</div><div class="colh"></div><div class="colh">④ RDF 술어·값 형태</div><div class="colh"></div><div class="colh">⑤ JSON-LD 실제 값</div>';
      let lastGroup = null;
      shown.forEach(l => {
        const sp = SPECS[l.spec], i = lanes.indexOf(l);
        const grp = sp.node === 'record' || sp.node.startsWith('record:') ? '원천 레코드 노드 · ' + SRC[sp.src] + '  ' + short(l.node || '') : '장소 노드 · ' + short(r.id);
        if (grp !== lastGroup) { h += `<div class="grp">${esc(grp)}</div>`; lastGroup = grp; }
        const d = l.desc >= 0 ? M.lineageDesc[l.desc] : null;
        const cell = (stage, w, v, none) => `<div class="cellwrap"><button type="button" class="cell ${v === null || v === undefined ? 'none' : ''} ${S.lane === i && S.laneStage === stage ? 'sel' : ''}" data-lane="${i}" data-stage="${stage}"><span class="w">${esc(w)}</span><span class="v">${v === null || v === undefined ? esc(none) : (v === '' ? '<span class="muted">(빈 값)</span>' : esc(v))}</span></button></div>`;
        const arr = c => `<div class="arr" title="${esc(STEP[c])}"><span class="a-${esc(c)}" aria-label="${esc(STEP[c])}">${esc(stepSym[c])}</span></div>`;
        const rawFile = sp.raw[0] ? M.rawFiles[sp.raw[0]].split('/').pop() : '';
        h += `<div class="lab"><b>${esc(sp.label)}</b>${stBadge(l.overall)}</div>` +
          cell('raw', sp.raw[0] ? rawFile + ' · ' + sp.raw[1] : '원천 컬럼 없음', sp.raw[0] ? l.raw : null, l.s1 === 'T' ? '(원천 행 없음)' : '정제 단계 판정값') + arr(l.s1) +
          cell('clean', sp.clean ? (sp.clean.startsWith('@') ? (sp.clean === '@filtered:zipcode' ? 'tourapi_gunsan.csv · zipcode' : '정제 3개 컬럼 결합') : M.cleanFiles[sp.src] ? M.cleanFiles[sp.src].split('/').pop() + ' · ' + sp.clean : sp.clean) : '정제 단계 없음', sp.clean ? l.clean : null, '(단계 없음)') + arr(l.s2 === '-' && !sp.contract ? '-' : l.s2) +
          cell('contract', sp.contract ? sp.contract[0] + '.csv · ' + sp.contract[1] : '계약 표 거치지 않음', sp.contract ? l.contract : null, '(생성기가 정제본 직접 읽음)') + arr(l.s3) +
          cell('rdf', d ? d[0] : (SPECS[l.spec].term), d ? (d[1] === 'IRI' ? 'IRI' : 'literal' + (d[2] ? ' · ' + d[2] : '') + (d[3] ? ' · @' + d[3] : '')) : null, '(트리플 없음)') + `<div class="arr" title="같은 진술의 두 표기"><span class="a--">↔</span></div>` +
          cell('jsonld', '"' + sp.term + '"', l.jsonld, '(키 없음)');
      });
      h += '</div>';
      main.innerHTML = h;
      $('#lin-f').value = S.linFilter;
      $('#lin-f').onchange = e => { S.linFilter = e.target.value; vLineage(main); };
      $$('[data-lane]', main).forEach(b => b.onclick = () => { S.lane = +b.dataset.lane; S.laneStage = b.dataset.stage; $$('.cell.sel', main).forEach(x => x.classList.remove('sel')); b.classList.add('sel'); laneEv(r, p, lanes[S.lane], S.laneStage); });
      if (S.lane !== null && lanes[S.lane]) laneEv(r, p, lanes[S.lane], S.laneStage || 'raw'); else setEv(lineageHelp(r, lanes));
    }).catch(e => failed(main, e));
  }
  function lineageHelp(r, lanes) {
    return `<div class="ehead">증거 패널</div><h3>데이터 계보 읽는 법</h3><p class="small">각 줄은 JSON-LD 속성 하나가 원천에서 어떻게 왔는지 왼쪽→오른쪽 단계로 보여 줍니다. 단계 사이 기호는 이 화면의 빌더가 두 단계 값을 비교한 결과입니다.</p>` +
      kv(Object.entries(STEP).map(([c, t]) => [stepSym[c] + ' ' + c, esc(t)])) +
      `<p class="small">대조는 시각화용 규칙 재현이며 전수 감사가 아닙니다. 법정동 판정처럼 이 화면이 재현하지 않는 규칙은 <b>?</b>(부분 검증)로 남깁니다.</p>` +
      (r && lanes ? `<p class="small">이 장소: 계보 ${lanes.length}줄</p>` : '');
  }
  function laneEv(r, p, l, stage) {
    const sp = SPECS[l.spec], d = l.desc >= 0 ? M.lineageDesc[l.desc] : null;
    const sid = r.id.split('/').slice(4).join('/');
    const chain = kv([['① 원천', esc(l.raw ?? '—')], ['   ↓ ' + l.s1, esc(STEP[l.s1])], ['② 정제', esc(l.clean ?? '—')], ['   ↓ ' + l.s2, esc(STEP[l.s2])], ['③ 계약', esc(l.contract ?? '—')], ['   ↓ ' + l.s3, esc(STEP[l.s3])], ['⑤ JSON-LD', esc(l.jsonld ?? '—')]]);
    let h = `<div class="ehead">계보 증거 · ${esc({ raw: '① 원천', clean: '② 정제', contract: '③ 계약', rdf: '④ RDF', jsonld: '⑤ JSON-LD' }[stage])}</div><h3>${esc(sp.label)} ${stBadge(l.overall)}</h3>`;
    if (stage === 'raw') {
      h += sp.raw[0] ? kv([['파일', '<span class="mono">' + esc(M.rawFiles[sp.raw[0]]) + '</span>'], ['키', '<span class="mono">' + esc(M.rawKeyCol[sp.raw[0]]) + ' = ' + esc(sid) + '</span>'], ['위치', l.rawRef === null ? '<span class="st na">찾지 못함</span>' : esc(M.rawRefKind[sp.raw[0]] === '행' ? '데이터 ' + l.rawRef + '행(머리글 제외)' : 'items[' + l.rawRef + ']')], ['컬럼', '<span class="mono">' + esc(sp.raw[1]) + '</span>'], ['원문 값', esc(l.raw ?? '—')], ['원천 메모', esc(sp.raw_note || M.rawNotes[sp.raw[0]] || '')], ['→ 정제 규칙', esc(sp.rules[0])], ['대조', esc(STEP[l.s1])]])
        : '<p>원천에 해당 컬럼이 없습니다.</p>' + kv([['설명', esc(sp.raw_note)], ['정제 규칙', esc(sp.rules[0])]]);
    } else if (stage === 'clean') {
      const file = sp.clean === '@filtered:zipcode' ? 'data/filtered/gunsan/tourapi_gunsan.csv' : M.cleanFiles[sp.src];
      h += sp.clean ? kv([['파일', '<span class="mono">' + esc(file) + '</span>'], ['행', l.cleanRow ? '데이터 ' + l.cleanRow + '행(머리글 제외), content_id=' + esc(sid) : '찾지 못함'], ['컬럼', '<span class="mono">' + esc(sp.clean.startsWith('@pet') ? 'acmpy_psbl_cpam + acmpy_need_mtr + etc_acmpy_info' : sp.clean.replace('@filtered:', '')) + '</span>'], ['정제 값', esc(l.clean ?? '—')], ['원천→정제 규칙', esc(sp.rules[0])], ['원천→정제 대조', esc(STEP[l.s1])]]) : '<p>이 자료는 정제 단계를 거치지 않습니다.</p>' + kv([['설명', esc(sp.rules[2])]]);
    } else if (stage === 'contract') {
      h += sp.contract ? kv([['파일', '<span class="mono">data/contract/' + esc(sp.contract[0]) + '.csv</span>'], ['행', l.contractRow ? '데이터 ' + l.contractRow + '행' : '찾지 못함'], ['컬럼', '<span class="mono">' + esc(sp.contract[1]) + '</span>'], ['값', esc(l.contract ?? '—')], ['정제→계약 규칙', esc(sp.rules[1])], ['대조', esc(STEP[l.s2])]]) : '<p>계약 표를 거치지 않습니다.</p>' + kv([['설명', esc(sp.rules[1])]]);
    } else {
      const node = p.nodes[l.node] || null;
      h += kv([['노드 IRI', '<span class="mono">' + esc(full(l.node || '')) + '</span>'], ['술어', d ? '<span class="mono">' + esc(d[0]) + '</span><br><span class="small mono">' + esc(full(d[0])) + '</span>' : '(트리플 없음)'], ['값 형태', d ? esc(d[1] + (d[2] ? ' · datatype ' + d[2] : '') + (d[3] ? ' · 언어 @' + d[3] : '')) : '—'], ['JSON-LD 키', '<span class="mono">"' + esc(sp.term) + '"</span>'], ['JSON-LD 값', esc(l.jsonld ?? '(키 없음)')], ['→ RDF 규칙', esc(sp.rules[2])], ['생성 코드', '<span class="mono small">' + esc(sp.code) + '</span>'], ['직전 단계→JSON-LD 대조', esc(STEP[l.s3])]]);
      if (node) h += '<h4>JSON-LD 원문(해당 노드, 키 강조)</h4>' + hlJson(node, sp.term);
    }
    h += '<h4>전체 단계 요약</h4>' + chain;
    if (sp.wb) h += `<p class="small">매핑어휘표 행: ${esc(sp.wb[0])} · <span class="mono">${esc(sp.wb[1])}</span> <button type="button" class="link" data-mx="${esc(sp.wb[0] + '|' + sp.wb[1])}">매트릭스에서 보기</button></p>`;
    else h += '<p class="small"><span class="st out">어휘표 밖</span> 매핑어휘표에 이 데이터셋 행이 없는 구현입니다.</p>';
    setEv(h);
    $$('[data-mx]', $('#gv-ev')).forEach(b => b.onclick = () => { const [ds, raw] = b.dataset.mx.split('|'); const row = MX.rows.find(x => x.ds === ds && x.raw === raw); go('matrix', { row: row ? MX.rows.indexOf(row) : null, col: 'check' }); });
  }

  // ═════════ B. RDF 관계 그래프 ═════════
  const KIND = {
    place: { c: '#257de0', t: 'kogdt:Place (선택)' }, place2: { c: '#257de0', t: 'kogdt:Place (다른 장소)' }, record: { c: '#f47230', t: 'kogdt:SourceRecord' },
    dataset: { c: '#00b894', t: 'schema:Dataset' }, concept: { c: '#f2a600', t: 'skos:Concept' }, admin: { c: '#ee7fac', t: 'kogdt:AdminArea' },
    cand: { c: '#6a4ce2', t: 'kogdt:MatchCandidate' }, spatial: { c: '#008a17', t: 'kogdt:SpatialRelation' }, cond: { c: '#8a8f98', t: 'kogdt:ConditionAssertion' },
    attr: { c: '#9aaab4', t: '속성 노드' }, artifact: { c: '#9aaab4', t: 'prov:Entity' },
  };
  const ECAT = {
    provenance: { label: '확정 출처 연계', style: 'stroke:#173c50;stroke-width:1.8' },
    semantic: { label: '분류·행정 참조', style: 'stroke:#8fa6b3;stroke-width:1.3' },
    identity: { label: '동일 장소 후보(미결정)', style: 'stroke:#a8461a;stroke-width:2;stroke-dasharray:8 5' },
    spatial: { label: '공간 근접 후보', style: 'stroke:#00701a;stroke-width:2;stroke-dasharray:2 4' },
    condition: { label: '조건 판정', style: 'stroke:#8a8f98;stroke-width:1.3;stroke-dasharray:6 2 1 2' },
    attribute: { label: '속성 노드', style: 'stroke:#b9c6ce;stroke-width:1.2' },
  };
  const MAX_NODES = 160;
  function hubNode(id) { return M.hubs[id] ? M.hubs[id].node : null; }
  function hubLabel(id) {
    const n = hubNode(id); if (!n) return tail(id);
    return litOf(n.name || n['schema:name'] || n.prefLabel || n['skos:prefLabel']) || n.notation || n['skos:notation'] || n.identifier || tail(id);
  }
  function buildGraph(center, entries) {
    const N = new Map(), E = [];
    const add = (id, kind, label, sub, extra) => { if (!N.has(id)) N.set(id, Object.assign({ id, kind, label: String(label ?? ''), sub: String(sub ?? '') }, extra || {})); else if (kind === 'place' || (kind === 'place2' && N.get(id).kind === 'record')) N.get(id).kind = kind; return N.get(id); };
    const edge = (a, b, pred, cat, extra) => { if (!E.some(e => e.a === a && e.b === b && e.pred === pred)) E.push(Object.assign({ a, b, pred, cat }, extra || {})); };
    let truncated = 0;
    const addPlace = (pid, isCenter) => {
      const e = entries[pid]; if (!e) return;
      const n = e.nodes[pid], r = byId[pid];
      add(pid, isCenter ? 'place' : 'place2', r ? r.name : litOf(n.name), asList(n['@type']).filter(t => t !== 'Place').join(','));
      const anchor = refOf(n.anchorSourceRecord);
      asList(n.hasSourceRecord).map(refOf).forEach(rid => {
        const rn = e.nodes[rid] || {};
        add(rid, 'record', SRC[rid.split('/')[3]] || rid.split('/')[3], '원천 ID ' + (rn.sourceId || tail(rid)));
        edge(pid, rid, rid === anchor ? 'anchor+hasSourceRecord' : 'hasSourceRecord', 'provenance', { confirmed: true, basis: rid === anchor ? 'ANCHOR' : 'SHARED_CONTENT_ID' });
        const ds = refOf(rn['dcterms:isPartOf']);
        if (ds) { add(ds, 'dataset', tail(ds), hubLabel(ds), { hub: true }); edge(rid, ds, 'dcterms:isPartOf', 'provenance'); }
        const art = refOf(asList(rn.wasDerivedFrom)[0]);
        if (art) { add(art, 'artifact', tail(art), '정제 파일', { hub: true }); edge(rid, art, 'prov:wasDerivedFrom', 'attribute'); }
        const idn = refOf(rn['schema:identifier']);
        if (idn) { add(idn, 'attr', 'PropertyValue', 'LCNS_NO'); edge(rid, idn, 'schema:identifier', 'attribute'); }
      });
      const cat = refOf(n.category);
      if (cat) { add(cat, 'concept', hubLabel(cat), cat, { hub: true }); edge(pid, cat, 'kogdt:category', 'semantic'); }
      const adm = refOf(n.inAdminArea);
      if (adm) {
        add(adm, 'admin', hubLabel(adm).replace('전북특별자치도 ', ''), tail(adm), { hub: true }); edge(pid, adm, 'kogdt:inAdminArea', 'semantic');
        const parent = hubNode(adm) && refOf(hubNode(adm)['schema:containedInPlace']);
        if (parent && isCenter) { add(parent, 'admin', hubLabel(parent).replace('전북특별자치도 ', ''), tail(parent), { hub: true }); edge(adm, parent, 'schema:containedInPlace', 'semantic'); }
      }
      ['schema:additionalProperty', 'schema:amenityFeature'].forEach(k => asList(n[k]).map(refOf).forEach(x => { add(x, 'attr', k.split(':')[1], litOf((e.nodes[x] || {}).name || (e.nodes[x] || {})['schema:name']) || tail(x)); edge(pid, x, k, 'attribute'); }));
      asList(n.hasCondition).map(refOf).slice(0, isCenter ? 30 : 8).forEach(cid => { const cn = e.nodes[cid] || {}; add(cid, 'cond', tail(refOf(cn.conditionType)), tail(refOf(cn.conditionStatus))); edge(pid, cid, 'kogdt:hasCondition', 'condition'); });
      Object.values(e.cands || {}).forEach(c => {
        const row = candById[c['@id']]; const dec = tail(refOf(c.identityDecision)) || 'UNKNOWN';
        add(c['@id'], 'cand', '동일성 후보 · ' + dec, tail(refOf(c.confidenceGrade)) + ' 등급 · ' + litOf(c.distanceM) + 'm', { decision: dec });
        [['candidateLeft', 'left'], ['candidateRight', 'right']].forEach(([k, side]) => {
          const rid = refOf(c[k]); const det = row && row[side];
          add(rid, 'record', det ? det.dataset : rid.split('/')[3], '원천 ID ' + tail(rid));
          edge(c['@id'], rid, 'kogdt:' + k, 'identity', { decision: dec });
          if (det && det.place && det.place !== pid) { add(det.place, 'place2', det.placeName || tail(det.place), byId[det.place] ? SRC[byId[det.place].src] : ''); edge(det.place, rid, 'hasSourceRecord', 'provenance', { confirmed: true }); }
        });
      });
      const sp = (e.spatial || []).slice(0, isCenter ? S.g.spatialMax : 3);
      truncated += Math.max(0, (e.spatialTotal || 0) - sp.length);
      sp.forEach(([other, dir, relId, dist, rank, status, crs]) => {
        add(relId, 'spatial', '근접 후보 · ' + status, dist + 'm · ' + rank + '순위', { crs, status });
        const subj = dir === 'out' ? pid : other, obj = dir === 'out' ? other : pid;
        add(other, 'place2', byId[other] ? byId[other].name : tail(other), byId[other] ? SRC[byId[other].src] : '');
        edge(relId, subj, 'kogdt:relationSubject', 'spatial'); edge(relId, obj, 'kogdt:relationObject', 'spatial');
      });
    };
    addPlace(center, true);
    S.g.expanded.forEach(x => addPlace(x, false));
    // 범주 필터 → 중심에서 닿는 것만
    const edges = E.filter(e => S.g.cats[e.cat]);
    const adj = new Map(); edges.forEach(e => { [[e.a, e.b], [e.b, e.a]].forEach(([x, y]) => { if (!adj.has(x)) adj.set(x, []); adj.get(x).push([y, e]); }); });
    const parent = new Map([[center, null]]), depth = new Map([[center, 0]]), order = [center];
    for (let i = 0; i < order.length; i++) {
      const x = order[i];
      if (N.get(x).hub && x !== center) continue; // 허브는 지나가지 않는다(공유 허브로 인한 연결 착시 방지)
      (adj.get(x) || []).sort((p, q) => Object.keys(ECAT).indexOf(p[1].cat) - Object.keys(ECAT).indexOf(q[1].cat)).forEach(([y]) => { if (!parent.has(y) && order.length < MAX_NODES) { parent.set(y, x); depth.set(y, depth.get(x) + 1); order.push(y); } });
    }
    const nodes = order.map(id => Object.assign(N.get(id), { depth: depth.get(id), parent: parent.get(id) }));
    const keep = new Set(order);
    const vis = edges.filter(e => keep.has(e.a) && keep.has(e.b));
    return { nodes, edges: vis, truncated, capped: order.length >= MAX_NODES, all: { nodes: N.size, edges: E.length } };
  }
  function layout(G) {
    const kids = new Map(); G.nodes.forEach(n => { if (n.parent) { if (!kids.has(n.parent)) kids.set(n.parent, []); kids.get(n.parent).push(n); } });
    const leaves = n => { const k = kids.get(n.id) || []; return n._l = k.length ? k.reduce((a, c) => a + leaves(c), 0) : 1; };
    const rootN = G.nodes[0]; leaves(rootN);
    const perDepth = {}; G.nodes.forEach(n => perDepth[n.depth] = (perDepth[n.depth] || 0) + 1);
    const R = [0]; for (let d = 1; d <= Math.max(...G.nodes.map(n => n.depth)); d++) R[d] = Math.max((R[d - 1] || 0) + (d === 1 ? 175 : 150), (perDepth[d] || 1) * 160 / (2 * Math.PI));
    const place = (n, a0, a1) => {
      const a = (a0 + a1) / 2; n.x = R[n.depth] * Math.cos(a); n.y = R[n.depth] * Math.sin(a) * 0.82;
      let cur = a0; (kids.get(n.id) || []).forEach(c => { const span = (a1 - a0) * c._l / n._l; place(c, cur, cur + span); cur += span; });
    };
    place(rootN, -Math.PI, Math.PI); rootN.x = 0; rootN.y = 0;
  }
  function vGraph(main) {
    if (!S.sel) { main.innerHTML = emptyPick('graph', '관계 그래프의 중심 장소를 선택하세요.'); bindJumps(main); setEv(graphHelp()); return; }
    const r = byId[S.sel]; loading(main, '그래프');
    const ids = [S.sel, ...S.g.expanded];
    Promise.all(ids.map(getPlace)).then(list => {
      if (S.view !== 'graph' || S.sel !== r.id) return;
      const entries = {}; ids.forEach((id, i) => { if (list[i]) entries[id] = list[i]; });
      if (!entries[S.sel]) return failed(main, new Error('상세 데이터 없음'));
      const G = buildGraph(S.sel, entries); layout(G);
      const f = M.scopes.full, rc = f.relByCat;
      const byCat = {}; G.edges.forEach(e => byCat[e.cat] = (byCat[e.cat] || 0) + 1);
      let h = `<div class="lin-head">${placeHeader(r, entries[S.sel])}</div>
        <div class="g-note"><b>rdf:type</b>은 노드가 어떤 클래스인지 지정할 뿐 두 장소가 같다는 진술이 아닙니다. <span class="st undecided">UNDECIDED</span> 파선은 미결정 후보이며 장소를 합치지 않았습니다. 데이터셋·분류·행정구역은 <b>공유 허브</b>라 더 펼치지 않습니다.</div>
        <div class="g-stats">전체 그래프: 트리플 <b>${fmt(f.triples)}</b> · 그중 rdf:type ${fmt(f.typeTriples)} · 노드 간 IRI 관계 <b>${fmt(f.iriRelations)}</b>(출처 ${fmt(rc.provenance)} · 분류·행정 ${fmt(rc.semantic)} · 조건 ${fmt(rc.condition)} · 상태 개념 ${fmt(rc.enum)} · 공간 후보 ${fmt(rc.spatial)} · 동일성 후보 ${fmt(rc.identity)}) · 장소→장소 직접 술어 <b>${fmt(f.directPlaceToPlace)}</b><br>
        이 화면: 노드 ${G.nodes.length} · 엣지 ${G.edges.length} (${Object.entries(byCat).map(([k, n]) => esc(ECAT[k].label) + ' ' + n).join(' · ')})${G.truncated ? ` · 근접 후보 ${fmt(G.truncated)}건은 표시 상한으로 생략` : ''}${G.capped ? ' · <b>노드 상한 ' + MAX_NODES + ' 도달</b>' : ''}</div>
        <div class="g-tools">${Object.entries(ECAT).map(([k, v]) => `<label><input type="checkbox" data-cat="${k}" ${S.g.cats[k] ? 'checked' : ''}><span class="edge-sample" style="border-top:${v.style.includes('dasharray:8') ? '2px dashed #a8461a' : v.style.includes('dasharray:2') ? '2px dotted #00701a' : v.style.includes('dasharray:6') ? '2px dashed #8a8f98' : '2px solid ' + v.style.match(/stroke:(#[0-9a-f]+)/)[1]}"></span>${esc(v.label)}</label>`).join('')}
          <label>근접 후보 <select id="g-sp"><option>3</option><option>8</option><option>20</option><option>50</option></select>개</label>
          <label><input type="checkbox" id="g-lab" ${S.g.labels ? 'checked' : ''}>술어 라벨</label>
          <button type="button" id="g-reset">초기화</button></div>
        <div class="g-wrap"><svg class="g" id="g-svg" role="img" aria-label="선택 장소 중심 RDF 관계 그래프"></svg>
        <div class="g-zoom"><button type="button" id="g-in" aria-label="확대">＋</button><button type="button" id="g-out" aria-label="축소">－</button><button type="button" id="g-fit" aria-label="맞춤">⤢</button></div></div>
        <div class="g-legend">${Object.entries(KIND).filter(([k]) => k !== 'artifact').map(([k, v]) => `<span><span class="sw" style="background:${v.c}"></span>${esc(v.t)}</span>`).join('')}</div>`;
      main.innerHTML = h;
      $('#g-sp').value = String(S.g.spatialMax);
      $$('[data-cat]', main).forEach(cb => cb.onchange = () => { S.g.cats[cb.dataset.cat] = cb.checked; S.g.vb = null; vGraph(main); });
      $('#g-sp').onchange = e => { S.g.spatialMax = +e.target.value; S.g.vb = null; vGraph(main); };
      $('#g-lab').onchange = e => { S.g.labels = e.target.checked; vGraph(main); };
      $('#g-reset').onclick = () => { S.g.expanded = []; S.g.focus = null; S.g.vb = null; S.g.spatialMax = 8; S.g.cats = { provenance: true, semantic: true, identity: true, spatial: true, condition: false, attribute: false }; vGraph(main); };
      drawGraph($('#g-svg'), G, entries);
      const fnode = S.g.focus && G.nodes.find(n => n.id === S.g.focus);
      if (fnode) nodeEv(fnode, entries, G); else setEv(graphHelp(G));
    }).catch(e => failed(main, e));
  }
  function graphHelp(G) {
    return `<div class="ehead">증거 패널</div><h3>RDF 관계 그래프</h3><p class="small">선택 장소를 중심에 두고 1홉(+원천 레코드의 데이터셋)만 그립니다. 노드를 누르면 IRI·JSON-LD 원문이 나오고, 다른 장소 노드는 “1홉 확장”으로 이웃을 더 펼칠 수 있습니다. 휠로 확대, 끌어서 이동합니다.</p>` +
      kv(Object.entries(ECAT).map(([k, v]) => [v.label, `<svg viewBox="0 0 60 8" width="60" height="8" aria-hidden="true"><line x1="0" y1="4" x2="60" y2="4" style="${v.style}"/></svg>`])) +
      (G ? `<p class="small">전체 후보 노드 ${G.all.nodes} 중 필터·상한을 통과한 ${G.nodes.length}개 표시</p>` : '');
  }
  function drawGraph(svg, G, entries) {
    const NS = 'http://www.w3.org/2000/svg';
    const pos = new Map(G.nodes.map(n => [n.id, n]));
    const W = n => n.kind === 'place' ? 176 : 146, H = n => n.kind === 'place' ? 50 : 44;
    let s = '<defs><marker id="g-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0L10,5L0,10z" fill="#5d7684"/></marker></defs><g id="g-layer">';
    G.edges.forEach(e => {
      const a = pos.get(e.a), b = pos.get(e.b);
      // 화살표가 상자 가장자리에서 멈추도록 끝점을 당긴다
      const dx = b.x - a.x, dy = b.y - a.y, L = Math.hypot(dx, dy) || 1;
      const cut = n => Math.min(W(n) / 2 / Math.max(Math.abs(dx / L), 1e-6), H(n) / 2 / Math.max(Math.abs(dy / L), 1e-6));
      const ca = cut(a), cb = cut(b) + 3;
      const x1 = a.x + dx / L * ca, y1 = a.y + dy / L * ca, x2 = b.x - dx / L * cb, y2 = b.y - dy / L * cb;
      s += `<line x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}" style="${ECAT[e.cat].style};fill:none" marker-end="url(#g-arrow)"><title>${esc(e.pred)} (${esc(ECAT[e.cat].label)})</title></line>`;
      if (S.g.labels && G.edges.length <= 90) {
        const mx = (x1 + x2) / 2, my = (y1 + y2) / 2;
        const t = e.cat === 'identity' ? e.pred.replace('kogdt:', '') + ' · ' + (e.decision || '') : e.pred.replace(/^(kogdt|schema|dcterms|prov):/, '');
        s += `<text x="${mx.toFixed(1)}" y="${(my - 3).toFixed(1)}" font-size="11" text-anchor="middle" fill="${e.cat === 'identity' ? '#a8461a' : '#4b6878'}" stroke="#fbfdfe" stroke-width="3.5" paint-order="stroke">${esc(t.length > 34 ? t.slice(0, 33) + '…' : t)}</text>`;
      }
    });
    G.nodes.forEach(n => {
      const k = KIND[n.kind] || KIND.attr, w = W(n), h = H(n);
      const dash = n.kind === 'cand' ? ' stroke-dasharray="6 4"' : n.kind === 'spatial' ? ' stroke-dasharray="2 3"' : '';
      const fill = n.kind === 'place' ? '#e8f1fc' : '#fff';
      const lbl = n.label.length > (n.kind === 'dataset' ? 18 : 13) ? n.label.slice(0, n.kind === 'dataset' ? 17 : 12) + '…' : n.label;
      const type = (n.kind === 'record' ? 'SourceRecord' : k.t.replace(/^(kogdt|schema|skos):/, '')) + (n.hub ? ' · 허브' : '');
      s += `<g class="node ${S.g.focus === n.id ? 'sel' : ''}" data-id="${esc(n.id)}" tabindex="0" role="button" aria-label="${esc(k.t + ' ' + n.label)}" transform="translate(${(n.x - w / 2).toFixed(1)},${(n.y - h / 2).toFixed(1)})">
        <rect width="${w}" height="${h}" rx="8" fill="${fill}" stroke="${k.c}" stroke-width="${n.kind === 'place' ? 2.5 : 1.6}"${dash}/>
        <rect width="6" height="${h}" rx="3" fill="${k.c}"/>
        <text x="12" y="16" font-size="11.5" fill="#4b6878">${esc(type)}</text>
        <text x="12" y="${n.kind === 'place' ? 34 : 31}" font-size="${n.kind === 'place' ? 15 : 13.5}" font-weight="700" fill="#173c50">${esc(lbl)}</text>
        ${n.sub && n.kind !== 'place' ? '' : ''}<title>${esc(full(n.id))}\n${esc(n.sub)}</title></g>`;
    });
    s += '</g>';
    svg.innerHTML = s;
    // 확대·이동(viewBox)
    const xs = G.nodes.map(n => n.x), ys = G.nodes.map(n => n.y);
    const fit0 = { x: Math.min(...xs) - 100, y: Math.min(...ys) - 40, w: Math.max(...xs) - Math.min(...xs) + 200, h: Math.max(...ys) - Math.min(...ys) + 80 };
    // 화면 비율에 맞춰 여백을 넓혀 왜곡 없이 맞춘다
    const ar = (svg.clientWidth || 900) / (svg.clientHeight || 620);
    const fit = fit0.w / fit0.h > ar ? { x: fit0.x, w: fit0.w, h: fit0.w / ar, y: fit0.y - (fit0.w / ar - fit0.h) / 2 } : { y: fit0.y, h: fit0.h, w: fit0.h * ar, x: fit0.x - (fit0.h * ar - fit0.w) / 2 };
    let vb = S.g.vb || fit;
    const apply = () => { svg.setAttribute('viewBox', `${vb.x} ${vb.y} ${vb.w} ${vb.h}`); S.g.vb = vb; };
    apply();
    const zoom = (f, cx, cy) => { cx = cx ?? vb.x + vb.w / 2; cy = cy ?? vb.y + vb.h / 2; vb = { x: cx - (cx - vb.x) * f, y: cy - (cy - vb.y) * f, w: vb.w * f, h: vb.h * f }; apply(); };
    $('#g-in').onclick = () => zoom(0.8); $('#g-out').onclick = () => zoom(1.25); $('#g-fit').onclick = () => { vb = fit; apply(); };
    svg.addEventListener('wheel', ev => { ev.preventDefault(); const r = svg.getBoundingClientRect(); const ctm = svg.getScreenCTM(); const pt = new DOMPoint(ev.clientX, ev.clientY).matrixTransform(ctm.inverse()); zoom(ev.deltaY > 0 ? 1.12 : 0.89, pt.x, pt.y); void r; }, { passive: false });
    let drag = null;
    svg.addEventListener('pointerdown', ev => { if (ev.target.closest('.node')) return; drag = { x: ev.clientX, y: ev.clientY, vb: { ...vb } }; svg.classList.add('drag'); svg.setPointerCapture(ev.pointerId); });
    svg.addEventListener('pointermove', ev => { if (!drag) return; const sc = vb.w / svg.clientWidth; vb = { ...drag.vb, x: drag.vb.x - (ev.clientX - drag.x) * sc, y: drag.vb.y - (ev.clientY - drag.y) * sc }; apply(); });
    svg.addEventListener('pointerup', () => { drag = null; svg.classList.remove('drag'); });
    $$('.node', svg).forEach(g => {
      const act = () => { S.g.focus = g.dataset.id; $$('.node.sel', svg).forEach(x => x.classList.remove('sel')); g.classList.add('sel'); nodeEv(G.nodes.find(n => n.id === g.dataset.id), entries, G); };
      g.addEventListener('click', act); g.addEventListener('keydown', ev => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); act(); } });
    });
  }
  function findNodeJson(id, entries) {
    for (const e of Object.values(entries)) { if (e.nodes[id]) return e.nodes[id]; if (e.cands && e.cands[id]) return e.cands[id]; }
    return hubNode(id);
  }
  function nodeEv(n, entries, G) {
    const k = KIND[n.kind] || KIND.attr, js = findNodeJson(n.id, entries);
    const inE = G.edges.filter(e => e.b === n.id), outE = G.edges.filter(e => e.a === n.id);
    let h = `<div class="ehead">노드</div><h3>${esc(n.label)}</h3>` + kv([['종류', esc(k.t)], ['IRI', '<span class="mono">' + esc(full(n.id)) + '</span>'], ['설명', esc(n.sub)],
      ['나가는 관계', outE.map(e => esc(e.pred) + ' → ' + esc((G.nodes.find(x => x.id === e.b) || {}).label) + ' <span class="chip">' + esc(ECAT[e.cat].label) + '</span>').join('<br>') || '—'],
      ['들어오는 관계', inE.map(e => esc((G.nodes.find(x => x.id === e.a) || {}).label) + ' → ' + esc(e.pred) + ' <span class="chip">' + esc(ECAT[e.cat].label) + '</span>').join('<br>') || '—']]);
    if (n.hub) h += `<p class="small"><span class="st na">공유 허브</span> 이 노드를 가리키는 장소·원천 레코드 <b>${fmt((M.hubs[n.id] || {}).inDegree)}</b>개. 같은 허브를 공유하는 것은 장소 간 관계가 아니므로 펼치지 않습니다.</p>`;
    if (n.kind === 'cand') h += `<p><span class="st undecided">${esc(n.decision)}</span> 이 후보는 미결정입니다. 신뢰등급은 후보 생성 규칙의 등급이며 확정이 아닙니다. <button type="button" data-goto="er|${esc(n.id)}">D 탭에서 비교</button></p>`;
    if (n.kind === 'spatial') h += `<p class="small"><span class="st undecided">${esc(n.status)}</span> 좌표계 ${esc(n.crs)} · 반경 300m 직선거리 후보. 이용 가능·전용 여부는 확인되지 않았습니다. (SpatialRelation 노드 원문은 <span class="mono">data/entities.json</span>에 있고 이 화면은 요약 필드만 싣습니다.)</p>`;
    if (n.kind === 'place2') h += `<p><button type="button" id="g-exp">이 장소 1홉 확장</button> <button type="button" data-goto="graph|${esc(n.id)}">이 장소를 중심으로</button> <button type="button" data-goto="lineage|${esc(n.id)}">계보 보기</button></p>`;
    if (js) h += '<h4>JSON-LD 원문</h4>' + hlJson(js);
    setEv(h);
    const ex = $('#g-exp');
    if (ex) { if (!byId[n.id]) ex.disabled = true; ex.onclick = () => { if (!S.g.expanded.includes(n.id)) S.g.expanded.push(n.id); S.g.vb = null; vGraph($('#gv-main')); }; }
  }

  // ═════════ C. 매핑 매트릭스 ═════════
  const REVIEW_C = { '기반연계': '#2e7d4f', '신규정의': '#2f6db5', '값확인필요': '#c98a00', '이슈사항': '#c2452d', '제외': '#8a8f98', '(어휘표에 행 없음)': '#6a4ce2' };
  function rowCheck(r) {
    const c = r.measured.check; if (!c || !c.n) return { cls: 'na', text: '대조 없음', key: 'none' };
    const n = c.counts;
    if (n.MISMATCH) return { cls: 'mismatch', text: '✗ 불일치 ' + fmt(n.MISMATCH) + '/' + fmt(c.n), key: 'MISMATCH' };
    if (n.PARTIAL || n.NOT_TRACEABLE) return { cls: 'partial', text: '? 부분 ' + fmt((n.PARTIAL || 0) + (n.NOT_TRACEABLE || 0)) + '/' + fmt(c.n), key: 'PARTIAL' };
    if (n.PASS) return { cls: 'pass', text: '✓ PASS ' + fmt(n.PASS) + '/' + fmt(c.n) + (n.EMPTY ? ' (빈 ' + fmt(n.EMPTY) + ')' : ''), key: 'PASS' };
    return { cls: 'na', text: '∅ 값 없음 ' + fmt(c.n), key: 'EMPTY' };
  }
  function rowRdf(r) {
    const t = r.measured.rdf; if (!t.length) return { cls: 'na', text: '어휘 미지정' };
    const props = t.filter(x => x.kind === 'property'), cls = t.filter(x => x.kind === 'class');
    const nds = props.reduce((a, x) => a + (x.ds || 0), 0);
    if (props.length && nds) return { cls: 'pass', text: '✓ ' + props.filter(x => x.ds).map(x => x.term).join(', ').slice(0, 40) + ' ' + fmt(nds) };
    if (props.length && props.some(x => x.all)) return { cls: 'partial', text: '? 다른 노드에만 ' + fmt(props.reduce((a, x) => a + x.all, 0)) };
    if (cls.length && cls.some(x => x.all)) return { cls: 'pass', text: '✓ 클래스 ' + cls.map(x => x.term).join(', ').slice(0, 30) };
    return { cls: 'na', text: '– 트리플 없음' };
  }
  const exists = v => v === true ? { cls: 'pass', text: '✓ 있음' } : v === false ? { cls: 'partial', text: '? 머리글에 없음' } : { cls: 'na', text: '—' };
  function graphClaim(r) {
    const rd = rowRdf(r).cls === 'pass';
    if (r.wbGraph === '미반영' && rd) return { cls: 'warn2', text: '미반영 → 실제 있음', flag: true };
    if (r.wbGraph === '반영됨' && !rd) return { cls: 'warn2', text: '반영됨 → 실제 없음', flag: true };
    return { cls: 'design', text: r.wbGraph || '—' };
  }
  function vMatrix(main) {
    const rows = MX.rows.filter(r => !r.isTitle), wbRows = rows.filter(r => !r.outOfWorkbook);
    const rv = {}; wbRows.forEach(r => rv[r.review] = (rv[r.review] || 0) + 1);
    const chk = {}; wbRows.forEach(r => { const k = rowCheck(r).key; chk[k] = (chk[k] || 0) + 1; });
    const claimFlags = wbRows.filter(r => graphClaim(r).flag).length;
    const stack = (obj, colors, total) => '<div class="stack">' + Object.entries(obj).map(([k, n]) => `<span style="width:${(100 * n / total).toFixed(2)}%;background:${colors[k] || '#8a8f98'}" title="${esc(k)} ${n}"></span>`).join('') + '</div>';
    const CK = { PASS: '#0aac23', PARTIAL: '#fbb315', MISMATCH: '#dc3c3d', EMPTY: '#b9c6ce', none: '#d9dee2' }, CKL = { PASS: 'PASS', PARTIAL: '부분 검증', MISMATCH: '불일치', EMPTY: '값 없음', none: '대조 없음(미검증)' };
    let h = `<div class="mx-sum">
      <div class="box"><b>설계 축</b> <span class="st design">매핑어휘표 검토상황</span><div class="small">분모: 주 시트 컬럼 행 <b>${wbRows.length}</b> (데이터셋 제목 행 ${MX.rows.filter(r => r.isTitle).length}개 제외)</div>${stack(rv, REVIEW_C, wbRows.length)}<div class="small">${Object.entries(rv).map(([k, n]) => `<span class="sw" style="background:${REVIEW_C[k]}"></span>${esc(k)} ${n}`).join(' · ')}</div></div>
      <div class="box"><b>실측 축</b> 원천→JSON-LD 대조(이 화면 계보 명세)<div class="small">같은 분모 ${wbRows.length}행 중 대조가 연결된 행 <b>${wbRows.length - (chk.none || 0)}</b> · 미검증 <b>${chk.none || 0}</b></div>${stack(chk, CK, wbRows.length)}<div class="small">${Object.entries(chk).map(([k, n]) => `<span class="sw" style="background:${CK[k]}"></span>${esc(CKL[k])} ${n}`).join(' · ')}</div></div>
      <div class="box"><b>두 축의 차이</b><div class="small">어휘표 '그래프 반영' 기재가 현행 RDF와 다른 행 <b>${claimFlags}</b>행(점선 표시) · 어휘표에 행이 없는데 구현된 속성 <b>${rows.filter(r => r.outOfWorkbook).length}</b>개(<span class="st out">어휘표 밖</span>)</div><div class="small">79행이 전부 구현·검증된 것이 아닙니다. 설계 상태와 실측 상태는 별개로 읽으세요.</div></div></div>
      <div class="g-tools">
        <label>데이터셋 <select id="mx-ds"><option value="">전체</option>${[...new Set(rows.map(r => r.ds))].map(d => `<option>${esc(d)}</option>`).join('')}</select></label>
        <label>설계 검토상황 <select id="mx-rv"><option value="">전체</option>${Object.keys(REVIEW_C).map(d => `<option>${esc(d)}</option>`).join('')}</select></label>
        <label>실측 대조 <select id="mx-ck"><option value="">전체</option>${Object.entries(CKL).map(([k, t]) => `<option value="${k}">${esc(t)}</option>`).join('')}<option value="flag">기재≠실제</option></select></label>
        <input type="search" id="mx-q" placeholder="컬럼·어휘 검색" aria-label="매트릭스 검색">
        <label>정렬 <select id="mx-sort"><option value="order">어휘표 순서</option><option value="issue">불일치·미검증 먼저</option></select></label>
        <span class="small" id="mx-n"></span></div>
      <div class="mx-wrap"><table class="mx"><colgroup><col style="width:34px"><col style="width:86px"><col style="width:13%"><col style="width:13%"><col style="width:10%"><col style="width:78px"><col style="width:92px"><col style="width:74px"><col style="width:74px"><col style="width:15%"><col style="width:15%"></colgroup><thead>
        <tr class="band"><th colspan="7">매핑어휘표 (설계 · 사람이 적은 값)</th><th colspan="4" class="sep">현행 파일 실측 (이 화면이 센 값)</th></tr>
        <tr class="cols"><th>#</th><th>데이터셋</th><th>원천 컬럼</th><th>매핑 어휘</th><th>자료형·치역</th><th>검토상황</th><th>그래프 반영(기재)</th><th class="sep">원천 컬럼</th><th>정제 컬럼</th><th>RDF 사용(해당 데이터셋)</th><th>원천→JSON-LD 대조</th></tr></thead><tbody id="mx-body"></tbody></table></div>`;
    main.innerHTML = h;
    const sync = () => { $('#mx-ds').value = S.mx.ds; $('#mx-rv').value = S.mx.review; $('#mx-ck').value = S.mx.check; $('#mx-q').value = S.mx.q; $('#mx-sort').value = S.mx.sort; };
    sync();
    [['#mx-ds', 'ds'], ['#mx-rv', 'review'], ['#mx-ck', 'check'], ['#mx-sort', 'sort']].forEach(([sel, k]) => $(sel).onchange = e => { S.mx[k] = e.target.value; matrixBody(); });
    $('#mx-q').oninput = e => { S.mx.q = e.target.value.trim().toLowerCase(); matrixBody(); };
    matrixBody();
    const cur = (S.row !== null && S.row !== undefined) ? MX.rows[S.row] : null;
    if (cur) { matrixEv(cur, S.col || 'check'); const b = $(`#mx-body button[data-row="${S.row}"][data-col="${S.col || 'check'}"]`); if (b) { b.classList.add('sel'); b.scrollIntoView({ block: 'nearest' }); } }
    else setEv(`<div class="ehead">증거 패널</div><h3>매핑 매트릭스 읽는 법</h3><p class="small">왼쪽 7열은 매핑어휘표(<span class="mono">${esc(MX.workbook)}</span> '${esc(MX.sheet)}' 시트)에 사람이 적은 설계 값, 오른쪽 4열은 현행 파일에서 이 화면이 실제로 센 값입니다. 셀을 누르면 어휘표 원래 행, JSON-LD 술어, 검사 건수, 대표 증거가 나옵니다.</p>` +
      kv([['✓ 초록', '있음·PASS'], ['? 노랑', '부분 검증·머리글에 없음'], ['✗ 빨강', '불일치'], ['— 회색', '대조 없음·해당 없음(미검증)'], ['점선 칸', '어휘표 기재가 현행 RDF와 다름']]));
  }
  function matrixBody() {
    const q = S.mx.q;
    let rows = MX.rows.map((r, i) => [r, i]).filter(([r]) => {
      if (r.isTitle) return !S.mx.review && !S.mx.check && !q;
      if (S.mx.ds && r.ds !== S.mx.ds) return false;
      if (S.mx.review && r.review !== S.mx.review) return false;
      if (S.mx.check === 'flag' && !graphClaim(r).flag) return false;
      if (S.mx.check && S.mx.check !== 'flag' && rowCheck(r).key !== S.mx.check) return false;
      if (q && !(r.raw + ' ' + r.terms + ' ' + r.desc + ' ' + r.clean + ' ' + r.ds).toLowerCase().includes(q)) return false;
      return true;
    });
    if (S.mx.sort === 'issue') { const o = { MISMATCH: 0, PARTIAL: 1, none: 2, EMPTY: 3, PASS: 4 }; rows = rows.filter(([r]) => !r.isTitle).sort((a, b) => o[rowCheck(a[0]).key] - o[rowCheck(b[0]).key]); }
    if (S.mx.ds) rows = rows.filter(([r]) => !r.isTitle || r.ds === S.mx.ds);
    $('#mx-n').textContent = rows.filter(([r]) => !r.isTitle).length + '행 표시';
    const cellB = (i, col, o) => `<td class="c"><button type="button" class="h-${o.cls} ${S.row === i && S.col === col ? 'sel' : ''}" data-row="${i}" data-col="${col}">${esc(o.text)}</button></td>`;
    $('#mx-body').innerHTML = rows.map(([r, i]) => r.isTitle
      ? `<tr class="title"><td colspan="11">${esc(r.ds)} — ${esc(r.raw)} <span class="small">(${esc(r.desc)})</span></td></tr>`
      : `<tr><td>${esc(r.no)}</td><td>${esc(r.ds)}</td><td class="mono">${esc(r.raw)}${r.outOfWorkbook ? ' <span class="st out">어휘표 밖</span>' : ''}</td><td class="mono">${esc((r.terms || '').split('\n').filter(x => !x.startsWith('⊑'))[0] || '')}${(r.terms || '').split('\n').length > 1 ? ' …' : ''}</td><td class="small">${esc((r.range || '').split('\n')[0])}</td>` +
        `<td class="c"><button type="button" class="h-design" data-row="${i}" data-col="review"><span class="sw" style="background:${REVIEW_C[r.review] || '#8a8f98'}"></span>${esc(r.review)}</button></td>` +
        cellB(i, 'claim', graphClaim(r)).replace('<td class="c">', '<td class="c">') +
        cellB(i, 'raw', exists(r.measured.rawExists)).replace('<td class="c">', '<td class="c sep">') + cellB(i, 'clean', exists(r.measured.cleanExists)) + cellB(i, 'rdf', rowRdf(r)) + cellB(i, 'check', rowCheck(r)) + '</tr>').join('');
    $$('#mx-body button[data-row]').forEach(b => b.onclick = () => { const r = MX.rows[+b.dataset.row]; S.row = +b.dataset.row; S.col = b.dataset.col; $$('#mx-body button.sel').forEach(x => x.classList.remove('sel')); b.classList.add('sel'); writeHash(false); matrixEv(r, S.col); });
  }
  function matrixEv(r, col) {
    const m = r.measured, c = m.check;
    let h = `<div class="ehead">매트릭스 셀 · ${esc({ review: '설계 검토상황', claim: '그래프 반영 기재', raw: '원천 컬럼 실측', clean: '정제 컬럼 실측', rdf: 'RDF 사용 실측', check: '원천→JSON-LD 대조' }[col] || col)}</div><h3>${esc(r.ds)} · <span class="mono">${esc(r.raw)}</span></h3>`;
    h += '<h4>설계 축 — 매핑어휘표 원래 행' + (r.xlsxRow ? ' (엑셀 ' + r.xlsxRow + '행)' : ' (어휘표에 없음)') + '</h4>' + kv([['번호', esc(r.no)], ['컬럼 설명', esc(r.desc)], ['원천 형식', esc(r.fmt)], ['정제 컬럼', '<span class="mono">' + esc(r.clean) + '</span>'], ['값 있음 / 전체', esc(r.nonEmpty + ' / ' + r.total + (r.basis ? ' (' + r.basis + ')' : ''))], ['매핑 어휘', '<span class="mono">' + esc(r.terms).replace(/\n/g, '<br>') + '</span>'], ['Full URI', '<span class="mono small">' + esc(r.uri).replace(/\n/g, '<br>') + '</span>'], ['유형', esc(r.type).replace(/\n/g, '<br>')], ['자료형·치역', esc(r.range).replace(/\n/g, '<br>')], ['변환 규칙', esc(r.rule).replace(/\n/g, '<br>')], ['그래프 반영(기재)', esc(r.wbGraph)], ['감사 상태', esc(r.audit)], ['검토상황', `<span class="sw" style="background:${REVIEW_C[r.review] || '#8a8f98'}"></span>` + esc(r.review)], ['비고', esc(r.note).replace(/\n/g, '<br>')], ['근거', esc(r.evidence).replace(/\n/g, '<br>')]]);
    h += '<h4>실측 축 — 현행 파일</h4>' + kv([
      ['원천 컬럼', esc(exists(m.rawExists).text) + (m.rawCols.length ? ' <span class="small mono">확인한 이름: ' + esc(m.rawCols.map(g => g.join('+')).join(' 또는 ')) + '</span>' : ' <span class="small">(파생·판정 컬럼이거나 이 데이터셋의 원천 파일 머리글을 검사하지 않음)</span>')],
      ['정제 컬럼', esc(exists(m.cleanExists).text)],
      ['RDF 술어·클래스', m.rdf.length ? m.rdf.map(t => '<span class="mono">' + esc(t.term) + '</span> ' + (t.kind === 'class' ? '클래스 지정 ' + fmt(t.all) : '전체 ' + fmt(t.all) + ' · 이 데이터셋 노드 ' + fmt(t.ds))).join('<br>') : '어휘 미지정'],
      ['그래프 반영 기재 vs 실측', esc(graphClaim(r).text)],
    ]);
    if (c && c.n) {
      h += '<h4>원천→JSON-LD 대조 (' + fmt(c.n) + '건)</h4>' + kv(Object.entries(c.counts).map(([k, n]) => [k, stBadge(k) + ' ' + fmt(n)]));
      c.specs.forEach(sid => {
        const sp = SPECS.find(s => s.id === sid), steps = c.steps[sid];
        h += `<div class="small"><b>${esc(sp.label)}</b> <span class="mono">${esc(sid)}</span> — 단계별: ` + steps.map((st, i) => ['원천→정제', '정제→계약', '→JSON-LD'][i] + ' ' + Object.entries(st).map(([k, n]) => stepSym[k] + k + ' ' + fmt(n)).join(', ')).join(' | ') + '</div>';
        const ex = c.examples[sid] || {};
        Object.entries(ex).forEach(([status, list]) => { h += '<div class="small">' + stBadge(status) + ' 예: ' + list.map(([pid, nm, rv, cv, jv]) => `<button type="button" class="link" data-goto="lineage|${esc(pid)}">${esc(nm)}</button> <span class="mono">${esc(rv)} → ${esc(jv)}</span>`).join(' · ') + '</div>'; });
      });
      if (S.sel) {
        const pr = byId[S.sel];
        h += `<h4>선택 장소(${esc(pr.name)})의 값</h4><div id="mx-selval" class="small">불러오는 중…</div>`;
        getPlace(S.sel).then(p => {
          const el = $('#mx-selval'); if (!el || !p) return;
          const ls = p.lineage.filter(l => c.specs.includes(SPECS[l[0]].id));
          el.innerHTML = ls.length ? ls.map(l => `${stBadge(l[11])} ${esc(SPECS[l[0]].label)}: <span class="mono">${esc(l[2])} → ${esc(l[4])} → ${esc(l[7])}</span>`).join('<br>') + ` <button type="button" class="link" data-goto="lineage|${esc(S.sel)}">계보 탭</button>` : '이 장소에는 해당 컬럼의 계보가 없습니다(다른 데이터셋).';
          bindJumps(el);
        });
      }
    } else h += '<p><span class="st na">대조 없음</span> 이 행은 이 화면의 계보 명세에 연결되지 않아 원천→JSON-LD 값 대조를 하지 않았습니다. 미검증으로 읽으세요.</p>';
    setEv(h);
  }

  // ═════════ D. 동일 장소 후보 ═════════
  function candFiltered() {
    const q = S.q.toLowerCase();
    return CANDS.rows.filter(c => (S.scope !== 'sample' || c.inSample) && (!q || (c.left.cleanName + ' ' + c.right.cleanName + ' ' + c.id).toLowerCase().includes(q)) && (!S.erFilter || (S.erFilter === 'amb' ? String(c.ambiguous) === 'true' : c.grade === S.erFilter)))
      .sort((a, b) => String(a.left.cleanName).localeCompare(String(b.left.cleanName), 'ko'));
  }
  function renderCandList(el) {
    const rows = candFiltered();
    const grades = [...new Set(CANDS.rows.map(c => c.grade))];
    el.innerHTML = `<div class="lhead">동일성 후보 ${rows.length}쌍 <label>등급 <select id="er-f"><option value="">전체</option>${grades.map(g => `<option>${esc(g)}</option>`).join('')}<option value="amb">모호(ambiguous)</option></select></label></div><ol>` +
      rows.map(c => `<li><button type="button" data-cid="${esc(c.id)}" aria-current="${c.id === S.cand}"><span class="nm">${esc(c.left.cleanName)} ↔ ${esc(c.right.cleanName)}</span>${c.inSample ? ' <span class="chip">표본</span>' : ''}<br><span class="sub">${esc(c.left.dataset)}↔${esc(c.right.dataset)} · ${esc(c.distanceM)}m · ${esc(c.grade)} · ${esc(c.decision)}</span></button></li>`).join('') + '</ol>';
    $('#er-f').value = S.erFilter;
    $('#er-f').onchange = e => { S.erFilter = e.target.value; renderList(); };
    $$('[data-cid]', el).forEach(b => b.onclick = () => { S.cand = b.dataset.cid; writeHash(true); renderAll(); });
  }
  function vER(main) {
    if (!S.cand && S.sel) { const c = CANDS.rows.find(x => x.left.place === S.sel || x.right.place === S.sel); if (c) S.cand = c.id; }
    const c = S.cand && candById[S.cand];
    if (!c) {
      const ex = CANDS.rows.filter(x => x.inSample);
      main.innerHTML = `<div class="empty"><b>비교할 후보를 왼쪽에서 고르세요.</b> 후보 ${CANDS.rows.length}쌍은 모두 TourAPI↔Foodservice 이름·거리 휴리스틱 결과입니다.<div class="cases">${ex.map(x => `<button type="button" data-goto="er|${esc(x.id)}">${esc(x.left.cleanName)} ↔ ${esc(x.right.cleanName)} (표본)</button>`).join('')}</div></div>`;
      bindJumps(main);
      setEv(`<div class="ehead">증거 패널</div><h3>동일 장소 후보 비교</h3><p class="small">보기 전용입니다. 판정 저장·병합·owl:sameAs 생성 기능이 없습니다. 원천: ${CANDS.source.map(x => '<span class="mono">' + esc(x) + '</span>').join(', ')} · 사람 검토 기록 ${CANDS.reviewsRows}건</p>`);
      return;
    }
    const L = c.left, R = c.right;
    const crsBad = [L.crs, R.crs].some(x => x !== 'declared_wgs84');
    const why = [];
    why.push(`identityDecision = <b>${esc(c.decision)}</b>, decisionSource = ${esc(c.decisionSource)}, reviewState = ${esc(c.reviewState)} — 사람 검토 기록(<span class="mono">match_reviews.csv</span>) ${CANDS.reviewsRows}건`);
    if (crsBad) why.push(`좌표계: ${esc(L.dataset)} ${esc(L.crs)} / ${esc(R.dataset)} ${esc(R.crs)} — 한쪽이 미검증이라 거리 ${esc(c.distanceM)}m를 같은 위치의 증거로 확정할 수 없음`);
    [L, R].forEach(x => { if (x.areaLevel === 'sigungu' || (x.addr || '').trim() === '전북특별자치도 군산시') why.push(`${esc(x.dataset)} 주소가 시군구 수준(“${esc(x.addr)}”) — 주소로 대조 불가`); });
    if (!c.addressSimilarity) why.push('주소 유사도는 산출되지 않음(값 없음)');
    if (String(c.nameSimilarity) === '1.0') why.push('이름 완전 일치만으로는 동명 업소·체인점·이전 가능성을 배제할 수 없음');
    if (String(c.ambiguous) === 'true') why.push('모호(ambiguous): 같은 레코드에 후보가 여럿');
    const row = (k, a, b, diff) => `<div class="k">${esc(k)}</div><div class="${diff ? 'diff' : ''}">${a}</div><div class="${diff ? 'diff' : ''}">${b}</div>`;
    const val = v => v === null || v === undefined || v === '' ? '<span class="muted">(없음)</span>' : esc(v);
    const crsB = v => v === 'declared_wgs84' ? `<span class="st confirmed">${esc(v)}</span>` : `<span class="st partial">${esc(v || '없음')} · 좌표계 미검증</span>`;
    let h = `<div class="er-top"><div><h3>${esc(L.cleanName)} ↔ ${esc(R.cleanName)}</h3><div class="small mono">${esc(full(c.id))}</div></div>
        <div><button type="button" data-goto="lineage|${esc(L.place)}">왼쪽 계보</button> <button type="button" data-goto="lineage|${esc(R.place)}">오른쪽 계보</button> <button type="button" data-goto="graph|${esc(L.place)}">그래프에서 보기</button></div></div>
      <div class="er-verdict"><span class="big">◇ ${esc(c.decision)} · 미결정</span><span class="st undecided">병합 안 함 · owl:sameAs 없음</span><span class="small">신뢰등급 <b>${esc(c.grade)}</b>은 후보 생성 규칙(${esc(c.basis)})의 등급이며 <b>동일 장소 확정이 아닙니다.</b></span></div>
      <div class="er-grid"><div class="h">항목</div><div class="h">왼쪽 · ${esc(L.dataset)} (candidateLeft)</div><div class="h">오른쪽 · ${esc(R.dataset)} (candidateRight)</div>` +
      row('수집원 / 원천 레코드', esc(L.dataset) + '<br><span class="mono small">' + esc(short(L.record)) + '</span>', esc(R.dataset) + '<br><span class="mono small">' + esc(short(R.record)) + '</span>') +
      row('안정 ID(원천 PK)', '<span class="mono">' + esc(L.sourceId) + '</span>', '<span class="mono">' + esc(R.sourceId) + '</span>') +
      row('원문 상호(원천 파일)', val(L.rawName) + (L.rawFile ? '<br><span class="small mono">' + esc(L.rawFile.split('/').pop()) + (L.rawRow !== null ? ' · ' + (L.src === 'foodservice' ? L.rawRow + '행' : 'items[' + L.rawRow + ']') : '') + '</span>' : ''), val(R.rawName) + (R.rawFile ? '<br><span class="small mono">' + esc(R.rawFile.split('/').pop()) + (R.rawRow !== null ? ' · ' + (R.src === 'foodservice' ? R.rawRow + '행' : 'items[' + R.rawRow + ']') : '') + '</span>' : '')) +
      row('정제 상호', val(L.cleanName), val(R.cleanName), L.cleanName !== R.cleanName) +
      row('비교 키(name_comparison_key)', '<span class="mono">' + val(L.nameKey) + '</span>', '<span class="mono">' + val(R.nameKey) + '</span>', L.nameKey !== R.nameKey) +
      row('주소(정제)', val(L.addr), val(R.addr), L.addr !== R.addr) +
      row('주소 정밀도', val(L.addrType) + ' · 행정구역 수준 ' + val(L.areaLevel), val(R.addrType) + ' · 행정구역 수준 ' + val(R.areaLevel), L.areaLevel !== R.areaLevel) +
      row('법정동 코드', '<span class="mono">' + val(L.areaCode) + '</span>', '<span class="mono">' + val(R.areaCode) + '</span>', L.areaCode !== R.areaCode) +
      row('좌표(정제 lat, lng)', '<span class="mono">' + val(L.lat) + ', ' + val(L.lng) + '</span>', '<span class="mono">' + val(R.lat) + ', ' + val(R.lng) + '</span>') +
      row('좌표계 상태', crsB(L.crs), crsB(R.crs), L.crs !== R.crs) +
      row('분류', val(L.category) + ' <span class="small">(' + val(L.categorySource) + ')</span>', val(R.category) + ' <span class="small">(' + val(R.categorySource) + ')</span>', L.category !== R.category) +
      row('인허가일', val(L.licenseDate), val(R.licenseDate)) +
      row('장소 IRI(서로 다른 장소로 유지)', `<button type="button" class="link" data-goto="lineage|${esc(L.place)}">${esc(short(L.place))}</button>`, `<button type="button" class="link" data-goto="lineage|${esc(R.place)}">${esc(short(R.place))}</button>`) + '</div>';
    h += `<div class="er-crit">
      <div class="card"><div class="k">이름 유사도 (원천 산출값)</div><div class="v">${val(c.nameSimilarity)}</div><div class="d">kogdt:nameSimilarity</div></div>
      <div class="card"><div class="k">좌표 거리 (원천 산출값)</div><div class="v">${val(c.distanceM)} <small>m</small></div><div class="d">${crsBad ? '<span class="st partial">좌표계 미검증</span> 참고값. ' : ''}이 화면에서 다시 계산하지 않음</div></div>
      <div class="card"><div class="k">주소 유사도</div><div class="v">${c.addressSimilarity ? esc(c.addressSimilarity) : '<small>산출 안 됨</small>'}</div><div class="d">kogdt:addressSimilarity</div></div>
      <div class="card"><div class="k">근거 · 등급 · 모호성</div><div class="v" style="font-size:15px">${esc(c.basis)}</div><div class="d">신뢰등급 ${esc(c.grade)} · ambiguous ${esc(c.ambiguous)}</div></div></div>
      <h4>왜 아직 확정되지 않았나 (데이터에서 읽은 사유)</h4><ul class="why">${why.map(x => '<li>' + x + '</li>').join('')}</ul>
      <p class="small">보기 전용 화면입니다. 판정 저장·원본 병합 기능은 이번 범위에서 제외했습니다.</p>`;
    main.innerHTML = h; bindJumps(main);
    setEv(`<div class="ehead">후보 증거</div><h3>${esc(c.identifier)} <span class="st undecided">${esc(c.decision)}</span></h3>` +
      '<h4>JSON-LD 원문 (MatchCandidate 노드)</h4>' + hlJson(c.jsonld, 'identityDecision') +
      '<h4>계약 표 행 (data/contract/match_candidates.csv)</h4>' + kv(Object.entries(c.contractRow).map(([k, v]) => [k, esc(v)])) +
      '<h4>구형 평가 열 (RDF에서 제외, 감사용 참고)</h4>' + kv(Object.entries(c.legacy).map(([k, v]) => [k, esc(v)])) +
      (c.evaluation ? '<h4>평가 이력 (match_evaluations.csv)</h4>' + kv(Object.entries(c.evaluation).map(([k, v]) => [k, esc(v)])) : ''));
  }

  // ───────── 시작 ─────────
  applyHash();
  if (!location.hash.includes('v=') && S.view !== 'legacy') S.view = 'overview';
  renderAll();
  // 자동 검증용 공개 인터페이스(읽기 전용 동작만)
  window.GDTV_API = { state: S, go, selectPlace, getPlace, meta: M, index: ROWS, matrix: MX, cands: CANDS, renderAll };
})();
