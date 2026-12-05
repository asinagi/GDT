/* GDT 지도로 보기 — 발표용 재설계 뷰어.
 * 데이터: data/gdtv-data.js(window.GDTV), data/gdtv-jsonld.js(window.GDTV_JSONLD) — scripts/build_data.py가 만든다.
 * 숫자는 모두 데이터 파일에서 읽는다. 화면 계산 값(밀도 칸, 300 m 안 식음료 수)은 그래프 관계가 아니라고 화면에 적는다.
 * 주소: #S · #A · #B/<contentid> · #C/<all|acc|pet> · #D/<candidate_id>. ?ppt=1 이면 발표 캡처용(조작 요소 숨김).
 */
'use strict';
(function () {
  const D = window.GDTV;
  const J = window.GDTV_JSONLD || {};
  const N = D.nums;
  const SC = N.screen_calc;
  const V = N.verify;
  const PPT = new URLSearchParams(location.search).get('ppt') === '1';
  if (PPT) document.body.classList.add('ppt');

  const COL = { tour: '#257de0', tourDark: '#1757ac', tourLight: '#84b9f3', food: '#f47230', foodMid: '#f7a072', foodLight: '#fbd0b4', park: '#00b894', aux: '#6a4ce2', none: '#9c9c9c', ink: '#191919', ink2: '#5f5f5f', white: '#ffffff' };
  const f = (n) => Number(n).toLocaleString('ko-KR');
  const pct = (a, b) => Math.round((a * 100) / b);
  const $ = (s, r) => (r || document).querySelector(s);
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  function h(tag, attrs) {
    const e = document.createElement(tag);
    if (attrs) {
      for (const k of Object.keys(attrs)) {
        const v = attrs[k];
        if (v == null || v === false) continue;
        if (k === 'class') e.className = v;
        else if (k === 'style') e.setAttribute('style', v);
        else if (k.slice(0, 2) === 'on') e.addEventListener(k.slice(2), v);
        else e.setAttribute(k, v === true ? '' : v);
      }
    }
    for (let i = 2; i < arguments.length; i++) add(e, arguments[i]);
    return e;
  }
  function add(e, k) {
    if (k == null || k === false) return;
    if (Array.isArray(k)) { k.forEach((x) => add(e, x)); return; }
    e.append(k.nodeType ? k : document.createTextNode(String(k)));
  }
  function fill(el, ...kids) { el.replaceChildren(); kids.forEach((k) => add(el, k)); return el; }

  /* ---------- 지도 공통 ---------- */
  maplibregl.setWorkerUrl(URL.createObjectURL(new Blob([window.__MAPLIBRE_WORKER_SRC], { type: 'text/javascript' })) + '#maplibre-worker.cjs');
  const STYLE_URL = 'https://tiles.openfreemap.org/styles/positron';
  const FALLBACK_STYLE = { version: 8, sources: {}, layers: [{ id: 'bg', type: 'background', paint: { 'background-color': '#eceae6' } }] };
  const KO = ['coalesce', ['get', 'name:ko'], ['get', 'name:nonlatin'], ['get', 'name']];

  function tuneBasemap(map) {
    const st = map.getStyle();
    if (!st || !st.layers) return;
    for (const l of st.layers) {
      if (l.type !== 'symbol') continue;
      if (/shield|highway-name|label_country|label_state/.test(l.id)) map.setLayoutProperty(l.id, 'visibility', 'none');
      else if (/^label_|water_name|waterway_line_label|airport/.test(l.id)) map.setLayoutProperty(l.id, 'text-field', KO);
    }
  }

  const MAPS = {}; // 검사 스크립트가 그려진 점 수를 세는 데 쓴다(check_viewer.py)
  window.__gdtvMaps = MAPS;
  function makeMap(id, opts, onReady) {
    const key = id.replace(/^map/, '');
    const wrap = document.getElementById(id).parentElement;
    const map = new maplibregl.Map(Object.assign({
      container: id, style: STYLE_URL, attributionControl: { compact: false },
      localIdeographFontFamily: "'Malgun Gothic', 'Apple SD Gothic Neo', 'Noto Sans KR', sans-serif",
      fadeDuration: 0, dragRotate: false, pitchWithRotate: false, touchPitch: false,
    }, opts));
    map.touchZoomRotate.disableRotation();
    MAPS[key] = map;
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right');
    let started = false;
    const start = () => {
      if (started) return;
      started = true;
      try { tuneBasemap(map); } catch (e) { /* 배경 지도 조정 실패는 데이터 표시와 무관 */ }
      onReady(map);
    };
    map.on('style.load', start);
    map.on('error', (ev) => {
      if (started) { console.error('map error', id, ev && ev.error ? ev.error.message : ev); return; }
      wrap.querySelector('.basemap-off').classList.add('show');
      map.setStyle(FALLBACK_STYLE);
    });
    return map;
  }

  const ready = {};
  function markReady(view, map) {
    const maps = (Array.isArray(map) ? map : [map]).filter(Boolean);
    const done = () => { ready[view] = true; window.__ready = Object.assign({}, ready); };
    if (!maps.length) { done(); return; }
    ready[view] = false;
    window.__ready = Object.assign({}, ready);
    Promise.all(maps.map((m) => new Promise((res) => m.once('idle', res)))).then(done);
  }

  const pt = (lng, lat, props) => ({ type: 'Feature', geometry: { type: 'Point', coordinates: [lng, lat] }, properties: props });
  const FC = (feats) => ({ type: 'FeatureCollection', features: feats });
  const line = (a, b, props) => ({ type: 'Feature', geometry: { type: 'LineString', coordinates: [a, b] }, properties: props || {} });

  function hav(a, b, c, d) {
    const R = 6371008.8, rad = Math.PI / 180;
    const p1 = a * rad, p2 = c * rad;
    const x = Math.sin((p2 - p1) / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(((d - b) * rad) / 2) ** 2;
    return 2 * R * Math.asin(Math.sqrt(x));
  }
  function ring(lng, lat, r) {
    const pts = [];
    for (let k = 0; k <= 120; k++) {
      const a = (2 * Math.PI * k) / 120;
      pts.push([lng + (r * Math.cos(a)) / (111320 * Math.cos((lat * Math.PI) / 180)), lat + (r * Math.sin(a)) / 110574]);
    }
    return { type: 'Feature', geometry: { type: 'Polygon', coordinates: [pts] }, properties: {} };
  }
  function addParkIcon(map) {
    if (map.hasImage('gdtv-park')) return;
    const s = 48, c = document.createElement('canvas');
    c.width = c.height = s;
    const g = c.getContext('2d');
    const rr = (x, y, w, hh, r) => { g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + hh, r); g.arcTo(x + w, y + hh, x, y + hh, r); g.arcTo(x, y + hh, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); };
    g.fillStyle = '#fff'; rr(0, 0, s, s, 12); g.fill();
    g.fillStyle = COL.park; rr(4, 4, s - 8, s - 8, 9); g.fill();
    g.fillStyle = '#fff'; g.font = 'bold 30px Arial'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('P', s / 2, s / 2 + 2);
    map.addImage('gdtv-park', g.getImageData(0, 0, s, s), { pixelRatio: 2 });
  }
  function hover(map, layer, html) {
    const pop = new maplibregl.Popup({ closeButton: false, closeOnClick: false, offset: 10, maxWidth: '320px' });
    map.on('mousemove', layer, (e) => {
      map.getCanvas().style.cursor = 'pointer';
      const ft = e.features[0];
      pop.setLngLat(ft.geometry.coordinates).setHTML(html(ft.properties)).addTo(map);
    });
    map.on('mouseleave', layer, () => { map.getCanvas().style.cursor = ''; pop.remove(); });
  }
  const TEXT_HALO = { 'text-color': COL.ink, 'text-halo-color': 'rgba(255,255,255,0.95)', 'text-halo-width': 2 };
  const FONT = ['Noto Sans Bold'];

  const tourFC = FC(D.tour.map((t, i) => pt(t.lng, t.lat, { i, name: t.name, type: t.type })));
  const foodFC = FC(D.food.map((x, i) => pt(x[1], x[0], { i, k: x[2], name: x[3] })));
  const parkFC = FC(D.parking.map((p, i) => pt(p.lng, p.lat, { i, name: p.name, cap: p.cap || 1, ptype: p.type, dis: p.dis })));
  const auxFC = FC(D.aux.map((a, i) => pt(a[1], a[0], { i, name: a[2] })));
  const tourById = new Map(D.tour.map((t, i) => [t.id, i]));

  /* ---------- 공통 머리·바닥 ---------- */
  const scopeText = `${D.asOf} 그래프 · 트리플 ${f(N.triples)}`;
  $('#scope').textContent = scopeText;
  $('#foot-scope').textContent = `${D.graphLabel} · 트리플 ${f(N.triples)} · 배경 지도 OpenFreeMap © OpenMapTiles © OpenStreetMap 기여자`;

  /* ---------- 한눈에 ---------- */
  function initS() {
    fill($('#S-h1'), '흩어진 원천을 장소 ', h('em', null, f(N.places_graph) + '곳'), '의 그래프 하나로 잇고, 확실한 연결과 후보를 나눠 담았다');
    const srcRows = [
      [COL.tour, 'TourAPI 관광정보', N.tourapi, '장소의 축(이름·유형·좌표)'],
      [COL.tourDark, '무장애 여행 정보', N.acc_linked, '속성 보강(같은 contentid)'],
      [COL.tourLight, '반려동물 동반 정보', N.pet_linked, '속성 보강(같은 contentid)'],
      [COL.food, '식품접객업', N.food, '주변 식음료 맥락'],
      [COL.park, '군산시 공영주차장', N.parking, '접근 편의(근접 후보)'],
      [COL.aux, '무장애 음식점(보조)', N.aux_barrierfree, '보조 · 제공 기관 미확인'],
      ['#c2c2c2', '법정동 코드', null, '행정구역 연결'],
    ];
    const srcCard = h('div', { class: 'card' }, h('div', { class: 'sectlabel' }, '원천 — 무엇을 맡나'),
      h('div', { class: 'srcs' }, srcRows.map((r) => h('div', { class: 'srcrow' },
        h('span', { class: 'k', style: `background:${r[0]}` }), h('span', null, r[1], h('span', { class: 'note', style: 'margin-left:8px' }, r[3])), h('b', { class: 'num' }, r[2] == null ? '코드표' : f(r[2]))))));
    const arrow = () => h('div', { class: 'arrow', 'aria-hidden': 'true' }, '→');
    const stat = (v, l, cls) => h('div', { class: 'card stat ' + (cls || '') }, h('div', { class: 'v' }, v), h('div', { class: 'l' }, l));
    const parts = [[N.food, COL.food, '식음료'], [N.tourapi, COL.tour, '관광'], [N.parking, COL.park, '주차장'], [N.aux_barrierfree, COL.aux, '무장애 음식점']];
    const flow = h('div', { class: 'flow' }, srcCard, arrow(),
      stat(f(N.source_records), '원천 레코드'), arrow(),
      h('div', { class: 'card stat' }, h('div', { class: 'v' }, f(N.places_graph)), h('div', { class: 'l' }, '장소'),
        h('div', { class: 'seg-bar', style: 'height:14px;margin-top:12px', role: 'img', 'aria-label': parts.map((p) => `${p[2]} ${p[0]}`).join(', ') },
          parts.map((p) => h('i', { style: `width:${(p[0] * 100) / N.places_graph}%;background:${p[1]}` }))),
        h('div', { class: 'note' }, parts.map((p) => `${p[2]} ${f(p[0])}`).join(' · '))), arrow(),
      h('div', { class: 'card stat hero' }, h('div', { class: 'v' }, f(N.triples)), h('div', { class: 'l' }, '트리플 (Turtle = JSON-LD)'),
        h('div', { class: 'note', style: 'margin-top:6px' }, `입력 파일로 다시 만든 기대 트리플과 전부 같음(차이 ${V.full_population.unexpected + V.full_population.missing})`)));

    const tile = (key, v, unit, l, d) => h('div', { class: 'card tile' }, h('div', { class: 'v' }, v, unit ? h('small', null, unit) : null),
      h('div', { class: 'l' }, key, l), h('div', { class: 'd' }, d));
    const tiles = h('div', null, h('div', { class: 'sectlabel' }, '어떻게 이었나 — 연결의 확실성을 나눠 담았다'),
      h('div', { class: 'tiles' },
        tile(h('span', { class: 'key line' }), f(N.confirmed_links), `건 → ${f(N.confirmed_link_places)}곳`, '확정 연결', '같은 contentid로 무장애·반려동물 원천을 관광 장소에'),
        tile(h('span', { class: 'key line dot' }), f(N.nearby_parking), '건', '근접 주차 후보', '300 m 안 공영주차장 1~3위 · 직선거리 · 좌표계 미검증'),
        tile(h('span', { class: 'key line dash' }), f(N.identity_candidates), '쌍', '동일 장소 후보', `TourAPI ↔ 식품접객업 · 모두 미결정 · owl:sameAs 0`),
        tile(h('span', { class: 'key adm' }), f(N.admin_linked), `/ ${f(N.places_contract)}`, '행정구역 연결', '계약 핵심 장소 전부 · 법정동 코드')));

    const ins = (tag, v, d, view) => h('button', { class: 'card ins', style: 'text-align:left;border:1px solid #e7e7e7', onclick: () => { location.hash = view; } },
      h('div', { class: 't' }, tag), h('div', { class: 'v' }, v), h('div', { class: 'd' }, d));
    const insights = h('div', null, h('div', { class: 'sectlabel' }, '그래서 보이는 것'),
      h('div', { class: 'insights' },
        ins('어디에 있나 (화면 계산)', `식음료 절반(${f(SC.dense_food)}곳)이 도심 ${SC.dense_area_km2} km²에 몰려 있다`,
          `그 안 관광 장소는 ${pct(SC.dense_tour_parkcand, SC.dense_tour)}%가 300 m 안에 공영주차장 후보가 있고, 밖은 ${pct(SC.out_tour_parkcand, SC.out_tour)}%`, 'A'),
        ins('정보가 빈 곳', `무장애·반려동물 내용이 있는 관광 장소는 ${f(N.tourapi)}곳 중 ${N.tour_content}곳`,
          `원천과 연결된 ${N.confirmed_link_places}곳 중 ${N.tour_linked_no_content}곳은 상세 미수집이거나 조회 결과가 비어 있다`, 'C'),
        ins('같은 장소일까', `같은 가게로 보이는 ${N.identity_candidates}쌍은 모두 보류`,
          '주소가 시군구까지만 · 좌표계 미검증 · 법정동 시군구까지만 같음 — 근거가 생기면 사람이 정한다', 'D')));

    const rb = V.remaining_by_class;
    const vstrip = h('div', { class: 'verify-strip' },
      h('span', null, '검증 '), h('span', null, '실제 오류 ', h('b', null, String(V.real_errors))),
      h('span', null, `남은 ${V.remaining}건은 오류가 아님(원천 한계 ${rb.C || 0} · 사람 판단 ${rb.D || 0} · 재현 안 됨 ${rb.E || 0})`),
      h('span', null, `전체 검증 ${V.steps}단계 모두 PASS`));
    const body = $('#S-body');
    body.style.gridTemplateRows = 'auto auto auto auto';
    fill(body, flow, tiles, insights, vstrip);
    markReady('S');
  }

  /* ---------- A 공간 개요 ---------- */
  function initA() {
    fill($('#A-h1'), '식음료 절반은 도심 ', h('em', null, `${SC.dense_area_km2} km²`), `에 몰려 있고, 관광 장소 ${f(N.tourapi)}곳 중 `, h('em', null, `${f(SC.out_tour)}곳`), '은 그 밖에 있다');
    const mainPts = D.tour.filter((t) => t.lng >= 126.3);
    const far = { tour: D.tour.length - mainPts.length, food: D.food.filter((x) => x[1] < 126.3).length, park: D.parking.filter((p) => p.lng < 126.3).length };
    let w = 180, e = -180, s = 90, n = -90;
    for (const t of mainPts) { w = Math.min(w, t.lng); e = Math.max(e, t.lng); s = Math.min(s, t.lat); n = Math.max(n, t.lat); }
    $('#A-tag').textContent = `지도 밖(먼 섬): 관광 장소 ${far.tour}곳 · 식음료 ${far.food}곳 · 주차장 ${far.park}곳 — 지도를 옮기면 보입니다`;

    const layers = { 'a-tour': true, 'a-food': true, 'a-park': true, 'a-aux': false };
    const types = new Set();
    const rail = $('#A-rail');
    const toggle = (key, keyEl, label, src, cnt) => h('button', { class: 'lg', 'aria-pressed': String(layers[key]), onclick: (ev) => {
      layers[key] = !layers[key];
      ev.currentTarget.setAttribute('aria-pressed', String(layers[key]));
      applyLayers();
    } }, keyEl, h('span', null, label, ' ', h('span', { class: 'src' }, src)), h('span', { class: 'cnt num' }, f(cnt)));

    const typeCounts = {};
    for (const t of D.tour) typeCounts[t.type] = (typeCounts[t.type] || 0) + 1;
    const chipAll = h('button', { class: 'chip', 'aria-pressed': 'true', onclick: () => { types.clear(); syncChips(); applyLayers(); } }, '전체', h('b', null, f(N.tourapi)));
    const chips = D.tourTypes.filter((t) => typeCounts[t]).map((t) => h('button', { class: 'chip', 'aria-pressed': 'false', 'data-t': t, onclick: () => {
      if (types.has(t)) types.delete(t); else types.add(t);
      syncChips(); applyLayers();
    } }, t, h('b', null, f(typeCounts[t]))));
    function syncChips() {
      chipAll.setAttribute('aria-pressed', String(types.size === 0));
      chips.forEach((c) => c.setAttribute('aria-pressed', String(types.has(c.dataset.t))));
    }
    const meter = (lbl, a, b) => h('div', { class: 'meter' }, h('span', { class: 'lbl' }, lbl), h('span', { class: 'val num' }, `${f(a)} / ${f(b)}곳 · ${pct(a, b)}%`),
      h('span', { class: 'bar' }, h('i', { style: `width:${pct(a, b)}%` })));

    fill(rail,
      h('div', { class: 'card' }, h('h3', null, '지도에 올린 데이터'), h('div', { class: 'legend' },
        toggle('a-tour', h('span', { class: 'key dot' }), '관광 장소', 'TourAPI', D.tour.length),
        toggle('a-food', h('span', { class: 'key hex' }), '식음료 밀도', '식품접객업 · 300 m 칸', D.food.length),
        toggle('a-park', h('span', { class: 'key sq' }), '공영주차장', '크기 = 주차면 수', D.parking.length),
        toggle('a-aux', h('span', { class: 'key ring' }), '무장애 음식점', '보조 · 제공 기관 미확인', D.aux.length)),
        h('div', { class: 'ramp', title: '300 m 칸 하나에 든 식품접객업 수' }, h('span', null, '칸당'), h('i', { style: 'opacity:.14' }), h('i', { style: 'opacity:.28' }), h('i', { style: 'opacity:.44' }), h('i', { style: 'opacity:.6' }), h('i', { style: 'opacity:.78' }), h('span', null, '1 · 5 · 20 · 50 · 100곳+')),
        h('div', { class: 'note', style: 'margin-top:6px' }, `굵은 테두리 칸 = 식음료 절반(${f(SC.dense_food)}곳)이 모인 ${SC.dense_cells}칸 · 좌표 없는 식음료 ${N.food_missing_coords}곳·주차장 ${N.parking_missing_coords}곳은 지도에서 뺌`)),
      h('div', { class: 'card' }, h('h3', null, '관광 장소 유형'), h('div', { class: 'chips' }, chipAll, chips)),
      h('div', { class: 'card' }, h('h3', null, '도심 안과 밖 — 300 m 안에 공영주차장 후보가 있는 관광 장소'),
        meter('식음료 밀집 구역 안', SC.dense_tour_parkcand, SC.dense_tour),
        meter('밀집 구역 밖', SC.out_tour_parkcand, SC.out_tour),
        h('div', { class: 'note', style: 'margin-top:8px' }, `밀집 구역: 식음료가 많은 300 m 칸부터 더해 절반이 될 때까지(${SC.dense_cells}칸 ≈ ${SC.dense_area_km2} km²). 화면 계산 · 식품접객업·주차장 좌표계 미검증 · 직선거리.`)),
      h('div', { class: 'card', style: 'flex:1;min-height:250px;display:flex;flex-direction:column' }, h('h3', null, '도심 확대 — 왼쪽 지도의 네모 범위'),
        h('div', { class: 'inset', style: 'flex:1;height:auto' }, h('div', { class: 'map', id: 'mapA2' }), h('div', { class: 'basemap-off' }, '배경 지도 없음'))));

    // 도심 확대 중심: 밀집 칸 중심을 식음료 수로 가중 평균
    let cx = 0, cy = 0, cw = 0;
    D.hex.features.forEach((ft) => {
      if (!ft.properties.dense) return;
      const ring6 = ft.geometry.coordinates[0].slice(0, 6);
      const x = ring6.reduce((a, p) => a + p[0], 0) / 6, y = ring6.reduce((a, p) => a + p[1], 0) / 6;
      cx += x * ft.properties.n; cy += y * ft.properties.n; cw += ft.properties.n;
    });
    const insetCenter = [cx / cw, cy / cw];

    function addALayers(m, opts) {
      addParkIcon(m);
      m.addSource('a-hex', { type: 'geojson', data: D.hex });
      m.addLayer({ id: 'a-hex', type: 'fill', source: 'a-hex', maxzoom: 15, paint: {
        'fill-color': COL.food, 'fill-outline-color': 'rgba(255,255,255,0.9)',
        'fill-opacity': ['step', ['get', 'n'], 0.14, 5, 0.28, 20, 0.44, 50, 0.6, 100, 0.78] } });
      m.addLayer({ id: 'a-hex-dense', type: 'line', source: 'a-hex', maxzoom: 15, filter: ['==', ['get', 'dense'], true],
        paint: { 'line-color': '#9a3d0f', 'line-width': ['interpolate', ['linear'], ['zoom'], 10, 0.8, 13, 1.6], 'line-opacity': 0.7 } });
      m.addSource('a-food', { type: 'geojson', data: foodFC });
      m.addLayer({ id: 'a-food', type: 'circle', source: 'a-food', minzoom: 15, paint: { 'circle-radius': 3.5, 'circle-color': COL.food, 'circle-stroke-color': '#fff', 'circle-stroke-width': 1 } });
      m.addSource('a-park', { type: 'geojson', data: parkFC });
      m.addLayer({ id: 'a-park', type: 'symbol', source: 'a-park', layout: {
        'icon-image': 'gdtv-park', 'icon-allow-overlap': true,
        'icon-size': ['interpolate', ['linear'], ['zoom'], 10, ['interpolate', ['linear'], ['sqrt', ['get', 'cap']], 1, 0.3, 22, 0.58], 13, ['interpolate', ['linear'], ['sqrt', ['get', 'cap']], 1, 0.42, 22, 0.8], 15, ['interpolate', ['linear'], ['sqrt', ['get', 'cap']], 1, 0.7, 22, 1.3]] } });
      m.addSource('a-aux', { type: 'geojson', data: auxFC });
      m.addLayer({ id: 'a-aux', type: 'circle', source: 'a-aux', layout: { visibility: 'none' }, paint: { 'circle-radius': ['interpolate', ['linear'], ['zoom'], 10, 3, 15, 6], 'circle-color': 'rgba(255,255,255,0.6)', 'circle-stroke-color': COL.aux, 'circle-stroke-width': 2 } });
      m.addSource('a-tour', { type: 'geojson', data: tourFC });
      m.addLayer({ id: 'a-tour', type: 'circle', source: 'a-tour', paint: {
        'circle-radius': ['interpolate', ['linear'], ['zoom'], 10, 4.2, 14, 7.5], 'circle-color': COL.tour,
        'circle-stroke-color': '#fff', 'circle-stroke-width': ['interpolate', ['linear'], ['zoom'], 10, 1.4, 14, 2] } });
      if (opts && opts.box) {
        m.addSource('a-inset-box', { type: 'geojson', data: FC([]) });
        m.addLayer({ id: 'a-inset-box', type: 'line', source: 'a-inset-box', paint: { 'line-color': COL.ink, 'line-width': 2 } });
      }
      hover(m, 'a-tour', (p) => `<b>${esc(p.name)}</b><br>${esc(p.type)} · TourAPI<br><span style="color:#5f5f5f">누르면 주변 연결을 봅니다</span>`);
      hover(m, 'a-park', (p) => `<b>공영주차장 ${esc(p.name)}</b><br>${esc(p.ptype)} · ${f(p.cap)}면${p.dis === 'Y' ? ' · 장애인 주차 있음' : ''}`);
      hover(m, 'a-aux', (p) => `<b>${esc(p.name)}</b><br>무장애 음식점(보조) · 제공 기관 미확인`);
      hover(m, 'a-food', (p) => `<b>${esc(p.name)}</b><br>${esc(D.foodKinds[p.k])} · 식품접객업`);
      m.on('click', 'a-tour', (ev) => { location.hash = 'B/' + D.tour[ev.features[0].properties.i].id; });
    }

    let map, inset;
    const loaded = [];
    function bothLoaded() {
      if (loaded.length < 2) return;
      const b = inset.getBounds();
      map.getSource('a-inset-box').setData(FC([{ type: 'Feature', properties: {}, geometry: { type: 'Polygon', coordinates: [[
        [b.getWest(), b.getSouth()], [b.getEast(), b.getSouth()], [b.getEast(), b.getNorth()], [b.getWest(), b.getNorth()], [b.getWest(), b.getSouth()]]] } }]));
      applyLayers();
      markReady('A', [map, inset]);
    }
    function applyLayers() {
      const vis = (k) => (layers[k] ? 'visible' : 'none');
      [map, inset].forEach((m) => {
        if (!m || !m.getLayer('a-tour')) return;
        m.setLayoutProperty('a-tour', 'visibility', vis('a-tour'));
        ['a-hex', 'a-hex-dense', 'a-food'].forEach((id) => m.setLayoutProperty(id, 'visibility', vis('a-food')));
        m.setLayoutProperty('a-park', 'visibility', vis('a-park'));
        m.setLayoutProperty('a-aux', 'visibility', vis('a-aux'));
        m.setFilter('a-tour', types.size ? ['in', ['get', 'type'], ['literal', Array.from(types)]] : null);
      });
    }
    map = makeMap('mapA', { bounds: [[w, s], [e, n]], fitBoundsOptions: { padding: { top: 40, bottom: 50, left: 30, right: 30 } } }, (m) => {
      addALayers(m, { box: true });
      loaded.push('main');
      bothLoaded();
    });
    inset = makeMap('mapA2', { center: insetCenter, zoom: 12.4 }, (m) => {
      addALayers(m, {});
      loaded.push('inset');
      bothLoaded();
    });
  }

  /* ---------- B 주변 연결 ---------- */
  const B_EXAMPLES = ['2605927', '1827859', '2605528'];
  let mapB = null;
  let bCurrent = null;
  function initB(arg) {
    const ex = $('#B-ex');
    fill(ex, B_EXAMPLES.filter((id) => tourById.has(id)).map((id) => h('button', { class: 'chip', 'data-id': id, onclick: () => { location.hash = 'B/' + id; } }, D.tour[tourById.get(id)].name)));
    const dl = $('#B-names');
    fill(dl, D.tour.map((t) => h('option', { value: t.name })));
    $('#B-q').addEventListener('change', (ev) => {
      const t = D.tour.find((x) => x.name === ev.target.value.trim());
      if (t) location.hash = 'B/' + t.id;
    });
    mapB = makeMap('mapB', { center: [126.71, 35.98], zoom: 15 }, (m) => {
      addParkIcon(m);
      m.addSource('b-ring', { type: 'geojson', data: FC([]) });
      m.addLayer({ id: 'b-ring-fill', type: 'fill', source: 'b-ring', paint: { 'fill-color': COL.tour, 'fill-opacity': 0.05 } });
      m.addLayer({ id: 'b-ring', type: 'line', source: 'b-ring', paint: { 'line-color': '#5f5f5f', 'line-width': 1.5, 'line-dasharray': [3, 2] } });
      m.addSource('b-food', { type: 'geojson', data: FC([]) });
      m.addLayer({ id: 'b-food', type: 'circle', source: 'b-food', paint: {
        'circle-radius': ['case', ['get', 'in'], 4.2, 3], 'circle-color': COL.food,
        'circle-opacity': ['case', ['get', 'in'], 0.9, 0.22], 'circle-stroke-color': '#fff', 'circle-stroke-width': ['case', ['get', 'in'], 1, 0] } });
      m.addSource('b-tour', { type: 'geojson', data: tourFC });
      m.addLayer({ id: 'b-tour', type: 'circle', source: 'b-tour', paint: { 'circle-radius': 5, 'circle-color': COL.tour, 'circle-opacity': 0.45, 'circle-stroke-color': '#fff', 'circle-stroke-width': 1 } });
      m.addSource('b-park-other', { type: 'geojson', data: parkFC });
      m.addLayer({ id: 'b-park-other', type: 'symbol', source: 'b-park-other', layout: { 'icon-image': 'gdtv-park', 'icon-size': 0.75, 'icon-allow-overlap': true }, paint: { 'icon-opacity': 0.35 } });
      m.addSource('b-lines', { type: 'geojson', data: FC([]) });
      m.addLayer({ id: 'b-line-park', type: 'line', source: 'b-lines', filter: ['==', ['get', 'kind'], 'park'], layout: { 'line-cap': 'round' }, paint: { 'line-color': COL.park, 'line-width': 3, 'line-dasharray': [0.6, 1.8] } });
      m.addLayer({ id: 'b-line-cand', type: 'line', source: 'b-lines', filter: ['==', ['get', 'kind'], 'cand'], paint: { 'line-color': COL.food, 'line-width': 3, 'line-dasharray': [3, 2] } });
      m.addSource('b-park', { type: 'geojson', data: FC([]) });
      m.addLayer({ id: 'b-park', type: 'symbol', source: 'b-park', layout: { 'icon-image': 'gdtv-park', 'icon-size': 1.25, 'icon-allow-overlap': true } });
      m.addSource('b-cand', { type: 'geojson', data: FC([]) });
      m.addLayer({ id: 'b-cand', type: 'circle', source: 'b-cand', paint: { 'circle-radius': 8, 'circle-color': '#fff', 'circle-stroke-color': COL.food, 'circle-stroke-width': 4 } });
      m.addSource('b-sel', { type: 'geojson', data: FC([]) });
      m.addLayer({ id: 'b-sel', type: 'circle', source: 'b-sel', paint: { 'circle-radius': 11, 'circle-color': COL.tour, 'circle-stroke-color': '#fff', 'circle-stroke-width': 3 } });
      m.addSource('b-labels', { type: 'geojson', data: FC([]) });
      const lab = (kind, size, anchor, offset) => m.addLayer({ id: 'b-lab-' + kind, type: 'symbol', source: 'b-labels', filter: ['==', ['get', 'kind'], kind], layout: {
        'text-field': ['get', 'label'], 'text-font': FONT, 'text-size': size, 'text-anchor': anchor, 'text-offset': offset,
        'text-allow-overlap': true, 'text-ignore-placement': true, 'text-line-height': 1.25 }, paint: TEXT_HALO });
      lab('sel', 24, 'bottom', [0, -1.0]);
      lab('park', 15, 'top', [0, 1.1]);
      lab('cand', 15, 'left', [1.3, 0.6]);
      lab('ring', 14, 'bottom-left', [0.2, 0]);
      hover(m, 'b-food', (p) => `<b>${esc(p.name)}</b><br>${esc(D.foodKinds[p.k])} · 식품접객업${p.in ? ' · 300 m 안' : ''}<br><span style="color:#5f5f5f">그래프 관계 아님(지도 계산)</span>`);
      hover(m, 'b-park-other', (p) => `<b>공영주차장 ${esc(p.name)}</b><br>${esc(p.ptype)} · ${f(p.cap)}면`);
      hover(m, 'b-tour', (p) => `<b>${esc(p.name)}</b><br>${esc(p.type)} · 누르면 이 장소로`);
      m.on('click', 'b-tour', (ev) => { location.hash = 'B/' + D.tour[ev.features[0].properties.i].id; });
      renderB(bCurrent);
    });
    bCurrent = arg && tourById.has(arg) ? arg : B_EXAMPLES[0];
    renderBRail(bCurrent);
  }

  function nearFood(t) {
    const out = [];
    for (let i = 0; i < D.food.length; i++) {
      const x = D.food[i];
      if (Math.abs(x[0] - t.lat) > 0.006 || Math.abs(x[1] - t.lng) > 0.008) continue;
      const d = hav(t.lat, t.lng, x[0], x[1]);
      out.push({ x, d, in: d <= SC.near_radius_m });
    }
    return out;
  }

  function petText(t) {
    return { met_all: ['전구역 동반 가능(원천 명시)', 'ok'], met_part: ['일부구역 동반 가능(원천 명시)', 'ok'], empty: ['조회했으나 정보 없음', 'no'], notqueried: ['조회하지 않음', 'no'] }[t.pet];
  }
  function accText(t) {
    return { text: [`서술 ${t.accItems.length}항목 · 가능/불가 자동 판정 안 함`, 'hold'], nodetail: ['목록에 있으나 상세 미수집', 'no'], empty: ['조회했으나 비어 있음', 'no'], notlisted: ['무장애 원천 목록에 없음', 'no'] }[t.acc];
  }
  const petPill = (t) => ({ met_all: '원천 명시', met_part: '원천 명시', empty: '비어 있음', notqueried: '미수집' }[t.pet]);
  const accPill = (t) => ({ text: '판정 보류', nodetail: '미수집', empty: '비어 있음', notlisted: '미수집' }[t.acc]);

  function renderBRail(id) {
    const t = D.tour[tourById.get(id)];
    if (!t) return;
    document.querySelectorAll('#B-ex .chip').forEach((c) => c.setAttribute('aria-pressed', String(c.dataset.id === id)));
    const nf = nearFood(t).filter((o) => o.in);
    const kinds = [0, 0, 0];
    nf.forEach((o) => { kinds[o.x[2]] += 1; });
    const links = (t.linkedAcc ? 1 : 0) + (t.linkedPet ? 1 : 0);
    const k = t.park.length;
    fill($('#B-h1'), t.name, ' — 300 m 안에 ', h('em', null, k ? `공영주차장 후보 ${k}곳` : '공영주차장 후보 없음'), ' · ', h('em', null, `식음료 ${f(nf.length)}곳`), `, 원천으로 확정된 연결은 ${links}건`);
    const parkRows = t.park.map(([pi, dist]) => {
      const p = D.parking[pi];
      return h('div', null, `${p.name} · ${Math.round(dist)} m · ${f(p.cap)}면${p.dis === 'Y' ? ' · 장애인 주차 있음' : ''}`);
    });
    const cands = t.cand.map((ci) => D.cands[ci]);
    const candRows = cands.map((c) => h('div', null, `식품접객업 '${c.food.name}' · ${c.dist} m · 미결정 `, h('a', { href: '#D/' + c.id, class: 'noppt' }, '비교 보기')));
    const pet = petText(t), acc = accText(t);
    const condRow = (label, text, pill, cls) => h('div', null, h('b', null, label), ' ', text, h('span', { class: 'pill ' + cls }, pill));
    const adminText = t.area ? `${t.area}(${{ dong: '동', eupmyeon: '읍·면', ri: '리' }[t.adminLevel] || ''} 수준)` : '군산시(시군구까지만)';
    const jl = J['tour:' + t.id];
    fill($('#B-rail'),
      h('div', { class: 'card' }, h('div', { class: 'place-title' }, t.name),
        h('div', { class: 'place-meta' }, `${t.type} · TourAPI contentid ${t.id}`),
        h('div', { class: 'place-meta' }, t.addr), h('div', { class: 'place-meta' }, '행정구역 ' + adminText)),
      h('div', { class: 'card' }, h('div', { class: 'blocks' },
        h('div', { class: 'blk' }, h('span', { class: 'key line' }), h('span', { class: 't' }, '확정 연결'), h('span', { class: 'c num' }, String(links)),
          h('span', { class: 'd' }, `같은 contentid · 무장애 원천 ${t.linkedAcc ? '있음' : '없음'} · 반려동물 원천 ${t.linkedPet ? '있음' : '없음'}`)),
        h('div', { class: 'blk' }, h('span', { class: 'key line dot' }), h('span', { class: 't' }, '근접 후보 · 공영주차장'), h('span', { class: 'c num' }, String(k)),
          h('span', { class: 'd' }, k ? parkRows : '300 m 안에 후보 없음', h('div', { class: 'note' }, '반경 300 m 직선거리 1~3위 · 이용 가능 여부 미확인 · 좌표계 미검증'))),
        h('div', { class: 'blk' }, h('span', { class: 'key line dash' }), h('span', { class: 't' }, '동일 장소 후보'), h('span', { class: 'c num' }, String(cands.length)),
          h('span', { class: 'd' }, cands.length ? candRows : '없음')),
        h('div', { class: 'blk' }, h('span', { class: 'key cond' }), h('span', { class: 't' }, '조건 정보(원천 판정)'), h('span', { class: 'c' }, ''),
          h('span', { class: 'd' },
            condRow('무장애', acc[0], accPill(t), acc[1]),
            condRow('반려동물', pet[0], petPill(t), pet[1]),
            condRow('운영시간', '원천에 항목 없음', '미수집', 'no'),
            condRow('300 m 주차', t.parkCond === 'INDETERMINATE' ? '후보 있음 · 좌표계 미검증' : '후보 없음', t.parkCond === 'INDETERMINATE' ? '미검증' : '비어 있음', t.parkCond === 'INDETERMINATE' ? 'hold' : 'no'))))),
      h('div', { class: 'card' }, h('h3', null, '공간 맥락 — 300 m 안 식음료(지도 계산, 그래프 관계 아님)'),
        h('div', { class: 'big num' }, f(nf.length), h('small', null, '곳')),
        h('div', { class: 'seg-bar' }, kinds.map((n, i) => (n ? h('i', { style: `width:${(n * 100) / Math.max(1, nf.length)}%;background:${[COL.food, COL.foodMid, COL.foodLight][i]}` }) : null))),
        h('div', { class: 'note' }, D.foodKinds.map((kname, i) => `${kname} ${f(kinds[i])}`).join(' · ') + ' · 식품접객업 좌표는 좌표계 미검증')),
      jl ? h('details', { class: 'card raw noppt' }, h('summary', null, '근거: JSON-LD 원문(장소·주소·원천 레코드)'), h('pre', null, JSON.stringify(jl, null, 1))) : null);
    return { t, nf };
  }

  function renderB(id) {
    bCurrent = id;
    const r = renderBRail(id);
    if (!r || !mapB || !mapB.getSource('b-sel')) return;
    const { t } = r;
    const m = mapB;
    const all = nearFood(t);
    m.getSource('b-ring').setData(FC([ring(t.lng, t.lat, SC.near_radius_m)]));
    m.getSource('b-food').setData(FC(all.map((o) => pt(o.x[1], o.x[0], { name: o.x[3], k: o.x[2], in: o.in }))));
    const parks = t.park.map(([pi, dist, rank]) => ({ p: D.parking[pi], dist, rank }));
    const cands = t.cand.map((ci) => D.cands[ci]);
    m.getSource('b-lines').setData(FC([
      ...parks.map((o) => line([t.lng, t.lat], [o.p.lng, o.p.lat], { kind: 'park' })),
      ...cands.map((c) => line([t.lng, t.lat], [c.food.lng, c.food.lat], { kind: 'cand' })),
    ]));
    m.getSource('b-park').setData(FC(parks.map((o) => pt(o.p.lng, o.p.lat, { name: o.p.name }))));
    m.getSource('b-cand').setData(FC(cands.map((c) => pt(c.food.lng, c.food.lat, { name: c.food.name }))));
    m.getSource('b-sel').setData(FC([pt(t.lng, t.lat, { name: t.name })]));
    m.setFilter('b-tour', ['!=', ['get', 'i'], tourById.get(id)]);
    const labels = [pt(t.lng, t.lat, { kind: 'sel', label: t.name })];
    parks.forEach((o) => labels.push(pt(o.p.lng, o.p.lat, { kind: 'park', label: `주차 후보 ${o.rank}위 · ${Math.round(o.dist)} m\n${o.p.name} · ${o.p.cap}면` })));
    cands.forEach((c) => labels.push(pt(c.food.lng, c.food.lat, { kind: 'cand', label: `동일 장소 후보 · ${c.dist} m\n식품접객업 '${c.food.name}'` })));
    const edge = [t.lng + (SC.near_radius_m * 0.72) / (111320 * Math.cos((t.lat * Math.PI) / 180)), t.lat + (SC.near_radius_m * 0.72) / 110574];
    labels.push(pt(edge[0], edge[1], { kind: 'ring', label: '300 m' }));
    m.getSource('b-labels').setData(FC(labels));
    const rr = SC.near_radius_m * 1.08;
    const dLng = rr / (111320 * Math.cos((t.lat * Math.PI) / 180)), dLat = rr / 110574;
    let w = t.lng - dLng, e = t.lng + dLng, s = t.lat - dLat, n = t.lat + dLat;
    parks.forEach((o) => { w = Math.min(w, o.p.lng); e = Math.max(e, o.p.lng); s = Math.min(s, o.p.lat); n = Math.max(n, o.p.lat); });
    m.fitBounds([[w, s], [e, n]], { padding: { top: 70, bottom: 80, left: 60, right: 60 }, duration: 0 });
    $('#B-tag').textContent = '주황 점 = 식음료(300 m 안 진하게) · P = 공영주차장 · 원천 좌표 기준, 식품접객업·주차장 좌표계 미검증';
    markReady('B', m);
  }

  /* ---------- C 정보 공백 ---------- */
  let mapC = null;
  let cMode = 'all';
  const C_LEVELS = {
    all: { lv: (t) => (t.acc === 'text' || t.pet.indexOf('met') === 0 ? 2 : t.linkedAcc || t.linkedPet ? 1 : 0), names: ['연결 없음', '연결됐지만 내용 없음·상세 미수집', '원천이 내용을 준 곳'] },
    acc: { lv: (t) => ({ text: 2, nodetail: 1, empty: 1, notlisted: 0 }[t.acc]), names: ['무장애 원천 목록에 없음', '목록에 있으나 상세 미수집', '서술 있음(판정 보류)'] },
    pet: { lv: (t) => ({ met_all: 2, met_part: 2, empty: 1, notqueried: 0 }[t.pet]), names: ['조회하지 않음', '조회했으나 정보 없음', '동반 가능을 원천이 명시'] },
  };
  function cCounts(mode) {
    const c = [0, 0, 0];
    D.tour.forEach((t) => { c[C_LEVELS[mode].lv(t)] += 1; });
    return c;
  }
  function initC(arg) {
    if (arg && C_LEVELS[arg]) cMode = arg;
    fill($('#C-h1'), `관광 장소 ${f(N.tourapi)}곳 중 무장애·반려동물 내용을 원천이 실제로 준 곳은 `, h('em', null, `${N.tour_content}곳`));
    $('#C-sub').textContent = `원천과 연결된 곳은 ${N.confirmed_link_places}곳이지만, ${N.tour_linked_no_content}곳은 상세를 아직 받지 않았거나 조회 결과가 비어 있다`;
    const farN = D.tour.filter((t) => t.lng < 126.3).length;
    $('#C-tag').textContent = `점 하나 = 관광 장소 1곳 · 진할수록 원천이 준 정보가 깊다 · 먼 섬 ${farN}곳은 지도 밖`;
    renderCRail();
    mapC = makeMap('mapC', { bounds: tourBounds(126.3), fitBoundsOptions: { padding: { top: 70, bottom: 30, left: 30, right: 30 } } }, (m) => {
      m.addSource('c', { type: 'geojson', data: cData() });
      m.addLayer({ id: 'c0', type: 'circle', source: 'c', filter: ['==', ['get', 'lv'], 0], paint: { 'circle-radius': ['interpolate', ['linear'], ['zoom'], 9, 3, 14, 6], 'circle-color': '#fff', 'circle-stroke-color': COL.none, 'circle-stroke-width': 1.6 } });
      m.addLayer({ id: 'c1', type: 'circle', source: 'c', filter: ['==', ['get', 'lv'], 1], paint: { 'circle-radius': ['interpolate', ['linear'], ['zoom'], 9, 4.2, 14, 7.5], 'circle-color': COL.tourLight, 'circle-stroke-color': '#fff', 'circle-stroke-width': 1.5 } });
      m.addLayer({ id: 'c2', type: 'circle', source: 'c', filter: ['==', ['get', 'lv'], 2], paint: { 'circle-radius': ['interpolate', ['linear'], ['zoom'], 9, 6, 14, 10], 'circle-color': COL.tourDark, 'circle-stroke-color': '#fff', 'circle-stroke-width': 2 } });
      m.addLayer({ id: 'c-label', type: 'symbol', source: 'c', filter: ['==', ['get', 'lab'], true], layout: {
        'text-field': ['get', 'name'], 'text-font': FONT, 'text-size': 14, 'text-anchor': 'left', 'text-offset': [0.9, 0], 'text-optional': true }, paint: TEXT_HALO });
      ['c0', 'c1', 'c2'].forEach((l) => {
        hover(m, l, (p) => `<b>${esc(p.name)}</b><br>${esc(p.state)}<br><span style="color:#5f5f5f">누르면 상세</span>`);
        m.on('click', l, (ev) => showCDetail(ev.features[0].properties.i));
      });
      markReady('C', m);
    });
  }
  function tourBounds(minLng) {
    let w = 180, e = -180, s = 90, n = -90;
    D.tour.filter((t) => t.lng >= (minLng || -180)).forEach((t) => { w = Math.min(w, t.lng); e = Math.max(e, t.lng); s = Math.min(s, t.lat); n = Math.max(n, t.lat); });
    return [[w, s], [e, n]];
  }
  function cData() {
    const L = C_LEVELS[cMode];
    return FC(D.tour.map((t, i) => {
      const lv = L.lv(t);
      return pt(t.lng, t.lat, { i, name: t.name, lv, state: L.names[lv], lab: lv === 2 && (cMode === 'pet' || cMode === 'all') });
    }));
  }
  function setCMode(mode) {
    cMode = mode;
    renderCRail();
    if (mapC && mapC.getSource('c')) { mapC.getSource('c').setData(cData()); markReady('C', mapC); }
  }
  function funnel(title, rows) {
    const max = N.tourapi;
    return h('div', { class: 'funnel' }, h('h4', null, title), rows.map(([label, n, cls]) =>
      h('div', { class: 'row' }, h('span', { class: 'lbl' }, label), h('span', { class: 'n num' }, f(n), h('span', { class: 'note', style: 'font-weight:400' }, ` / ${f(max)}`)),
        h('span', { class: 'track' }, h('i', { class: cls, style: `width:${(n * 100) / max}%` })))));
  }
  function renderCRail() {
    const L = C_LEVELS[cMode], cnt = cCounts(cMode);
    const seg = h('div', { class: 'seg', role: 'group', 'aria-label': '보기' }, [['all', '종합'], ['acc', '무장애'], ['pet', '반려동물']].map(([k, lbl]) =>
      h('button', { 'aria-pressed': String(cMode === k), onclick: () => setCMode(k) }, lbl)));
    const lvRow = (lv) => h('div', { class: 'st' }, h('span', { class: 'ic s' + lv }), h('span', null, h('b', null, L.names[lv]), ' ', h('span', { class: 'num' }, f(cnt[lv]) + '곳')));
    const contentList = D.tour.map((t, i) => ({ t, i })).filter((o) => C_LEVELS.all.lv(o.t) === 2);
    fill($('#C-rail'),
      h('div', { class: 'card' }, h('div', { style: 'display:flex;align-items:center;gap:10px;margin-bottom:10px' }, h('h3', { style: 'margin:0' }, '지도 색'), seg),
        h('div', { class: 'states' }, lvRow(2), lvRow(1), lvRow(0))),
      h('div', { class: 'card' }, h('h3', null, '연결됐다고 내용이 있는 것은 아니다'),
        funnel('무장애', [['무장애 원천 목록에 있음', N.acc_linked, 'f1'], ['상세 서술이 있음', N.acc_text, 'f2']]),
        funnel('반려동물', [['반려동물 정보 조회함', N.pet_linked, 'f1'], [`동반 가능 명시(전구역 ${N.pet_met_all} · 일부구역 ${N.pet_met_partial})`, N.pet_met, 'f2']])),
      h('div', { class: 'card', id: 'C-detail' }, h('h3', null, '상태 이름 — 없음·미수집·보류·미검증을 나눈다'),
        h('div', { class: 'states' },
          h('div', { class: 'st' }, h('span', { class: 'ic s2' }, '✓'), h('span', null, h('b', null, '원천 명시'), h('div', { class: 'd' }, `원천이 '동반 가능'이라고 적음 · 반려동물 ${N.pet_met}곳`))),
          h('div', { class: 'st' }, h('span', { class: 'ic sv' }, '◐'), h('span', null, h('b', null, '판정 보류'), h('div', { class: 'd' }, `무장애 설명 글은 있으나 가능/불가로 자동 판정하지 않음 · ${N.acc_text}곳 ${N.acc_text_items}항목`))),
          h('div', { class: 'st' }, h('span', { class: 'ic s1' }), h('span', null, h('b', null, '비어 있음'), h('div', { class: 'd' }, `조회했으나 정보 없음 — '불가'라는 뜻이 아님 · 반려동물 ${N.pet_empty}곳`))),
          h('div', { class: 'st' }, h('span', { class: 'ic sq' }), h('span', null, h('b', null, '미수집'), h('div', { class: 'd' }, `반려동물 미조회 ${N.pet_not_queried} · 무장애 상세 미수집 ${N.acc_nodetail} · 무장애 목록에 없음 ${N.acc_notlisted} · 운영시간 ${N.hours_not_collected}(원천에 항목 없음)`))),
          h('div', { class: 'st' }, h('span', { class: 'ic s0' }, '?'), h('span', null, h('b', null, '미검증'), h('div', { class: 'd' }, `300 m 안 공영주차장 후보 ${N.tour_parkcond_indeterminate}곳 — 주차장 좌표계를 원천이 밝히지 않음`))))),
      h('div', { class: 'card noppt' }, h('h3', null, `내용이 있는 ${contentList.length}곳 (누르면 상세)`),
        h('div', { class: 'list' }, contentList.map((o) => h('button', { onclick: () => showCDetail(o.i) },
          h('span', { class: 'key dot', style: 'background:' + COL.tourDark }), o.t.name, h('span', { class: 'm' }, o.t.type))))));
  }
  function showCDetail(i) {
    const t = D.tour[i];
    const pet = petText(t), acc = accText(t);
    const box = $('#C-detail');
    fill(box, h('h3', null, '선택한 장소 ', h('button', { class: 'chip noppt', style: 'margin-left:8px', onclick: renderCRail }, '상태 이름으로 돌아가기')),
      h('div', { class: 'place-title' }, t.name), h('div', { class: 'place-meta' }, `${t.type} · ${t.addr}`),
      h('dl', { class: 'kv', style: 'margin-top:8px' },
        h('dt', null, '무장애'), h('dd', null, acc[0], h('span', { class: 'pill ' + acc[1] }, accPill(t))),
        h('dt', null, '반려동물'), h('dd', null, pet[0], h('span', { class: 'pill ' + pet[1] }, petPill(t))),
        h('dt', null, '운영시간'), h('dd', null, '원천에 항목 없음', h('span', { class: 'pill no' }, '미수집')),
        h('dt', null, '300 m 주차'), h('dd', null, t.parkCond === 'INDETERMINATE' ? `후보 ${t.park.length}곳 · 좌표계 미검증` : '후보 없음')),
      t.accItems.length ? h('div', { style: 'margin-top:8px' }, h('div', { class: 'note' }, '무장애 원천 서술(원문 그대로)'),
        h('dl', { class: 'kv' }, t.accItems.map(([k, v]) => [h('dt', null, k), h('dd', null, v)]))) : null,
      t.petInfo ? h('div', { style: 'margin-top:8px' }, h('div', { class: 'note' }, '반려동물 원천(원문 그대로)'),
        h('dl', { class: 'kv' }, Object.keys(t.petInfo).map((k) => [h('dt', null, k), h('dd', null, t.petInfo[k])]))) : null,
      h('a', { class: 'noppt', href: '#B/' + t.id, style: 'display:inline-block;margin-top:8px' }, '이 장소 주변 연결 보기'));
    if (mapC) mapC.easeTo({ center: [t.lng, t.lat], zoom: Math.max(mapC.getZoom(), 13), duration: PPT ? 0 : 600 });
  }

  /* ---------- D 동일 장소 후보 ---------- */
  let mapD = null;
  let dCurrent = null;
  const CRS_KO = { declared_wgs84: 'WGS84 선언', assumed_wgs84_unverified: '원천 선언 없음(미검증)' };
  const LEVEL_KO = { dong: '동', eupmyeon: '읍·면', ri: '리', sigungu: '시군구' };
  function initD(arg) {
    const def = D.cands.find((c) => D.tour[c.tour].name === '복성루') || D.cands[0];
    dCurrent = (arg && D.cands.find((c) => c.id === arg)) || def;
    fill($('#D-h1'), `${N.identity_candidates}쌍 모두 이름·위치는 가깝지만, `, h('em', null, '같은 가게라는 근거가 없어'), ' 보류했다');
    $('#D-sub').textContent = `거리 중앙값 ${N.identity_dist_median} m · 이름 같음 ${N.identity_name_exact}쌍 · 사람 결정 0 · owl:sameAs 0 — 미결정은 실패가 아니라 근거가 생길 때까지 멈춘 상태다`;
    const left = $('#D-left');
    fill(left,
      h('div', { class: 'card strip' }, h('h3', null, `${N.identity_candidates}쌍의 거리 (원천 좌표 직선거리, 로그 축)`), h('div', { class: 'note', id: 'D-sel' }), h('div', { id: 'D-strip' }),
        h('div', { class: 'note' }, `● 높음(HIGH) ${N.identity_high}쌍 · ○ 중간(MEDIUM) ${N.identity_medium}쌍 — 후보 규칙의 강도일 뿐 같은 장소라는 뜻이 아님`)),
      h('div', { class: 'card' }, h('h3', null, '후보 쌍 (TourAPI ↔ 식품접객업)'),
        h('div', { class: 'list', id: 'D-list' }, D.cands.map((c) => h('button', { 'data-id': c.id, onclick: () => { location.hash = 'D/' + c.id; } },
          h('span', null, D.tour[c.tour].name, ' ↔ ', c.food.name), h('span', { class: 'm' }, `${c.dist} m · ${c.grade === 'HIGH' ? '높음' : '중간'}`))))));
    renderD();
  }
  function stripSvg(sel) {
    const W = 380, H = 150, AX = 122, x0 = 18, x1 = W - 14, lo = Math.log10(1), hi = Math.log10(300);
    const X = (d) => x0 + ((Math.log10(Math.max(1, d)) - lo) / (hi - lo)) * (x1 - x0);
    const ns = 'http://www.w3.org/2000/svg';
    const el = (tag, at) => { const e = document.createElementNS(ns, tag); Object.keys(at).forEach((k) => e.setAttribute(k, at[k])); return e; };
    const svg = el('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': `${D.cands.length}쌍의 거리 분포` });
    svg.append(el('line', { x1: x0, x2: x1, y1: AX, y2: AX, class: 'ax' }));
    [1, 3, 10, 30, 100, 300].forEach((v) => {
      svg.append(el('line', { x1: X(v), x2: X(v), y1: AX, y2: AX + 5, class: 'ax' }));
      const t = el('text', { x: X(v), y: AX + 21, 'text-anchor': 'middle' }); t.textContent = v + ' m'; svg.append(t);
    });
    const placed = [];
    let selDot = null;
    D.cands.forEach((c) => {
      const x = X(c.dist);
      let lvl = 0;
      while (placed.some((p) => p.l === lvl && Math.abs(p.x - x) < 9)) lvl++;
      placed.push({ x, l: lvl });
      const isSel = c.id === sel.id;
      let fillC = '#fff';
      if (c.grade === 'HIGH') fillC = isSel ? COL.tour : '#5f5f5f';
      const dot = el('circle', { cx: x, cy: AX - 8 - lvl * 9, r: isSel ? 6 : 4, fill: fillC, stroke: isSel ? COL.tour : '#5f5f5f', 'stroke-width': isSel ? 2.5 : 1.5, style: 'cursor:pointer' });
      const tt = el('title', {}); tt.textContent = `${D.tour[c.tour].name} ↔ ${c.food.name} · ${c.dist} m`; dot.append(tt);
      dot.addEventListener('click', () => { location.hash = 'D/' + c.id; });
      if (isSel) selDot = dot; else svg.append(dot);
    });
    if (selDot) svg.append(selDot);
    return svg;
  }
  function renderD() {
    const c = dCurrent, t = D.tour[c.tour], fo = c.food, ts = c.tourSide;
    fill($('#D-strip'), stripSvg(c));
    fill($('#D-sel'), h('span', { class: 'key dot', style: 'width:10px;height:10px;vertical-align:-1px;margin-right:6px' }), `선택한 쌍: ${t.name} ↔ ${fo.name} · ${c.dist} m`);
    document.querySelectorAll('#D-list button').forEach((b) => b.setAttribute('aria-current', String(b.dataset.id === c.id)));
    const mk = (cls, sym) => h('span', { class: 'mark ' + cls }, sym);
    const nameV = c.nameSim >= 0.999 ? [mk('ok', '✓'), `같음 (유사도 ${c.nameSim.toFixed(2)})`] : c.nameSim >= 0.6 ? [mk('part', '≈'), `비슷 (유사도 ${c.nameSim.toFixed(2)})`] : [mk('no', '✕'), `다름 (유사도 ${c.nameSim.toFixed(2)})`];
    const tAdmin = t.area ? `${t.area} (${LEVEL_KO[ts.adminLevel]})` : '군산시 (시군구)';
    const fAdmin = fo.adminLevel === 'sigungu' ? '군산시 (시군구)' : fo.adminLevel;
    const row = (k, a, b, v) => h('tr', null, h('th', null, k), h('td', null, a), h('td', null, b), h('td', { class: 'v' }, v));
    const table = h('table', { class: 'cmp' },
      h('thead', null, h('tr', null, h('th', null, ''), h('th', null, 'TourAPI'), h('th', null, '식품접객업'), h('th', null, '판단'))),
      h('tbody', null,
        row('이름', t.name, fo.name, nameV),
        row('위치', '원천 좌표', '원천 좌표', [mk('ok', '✓'), `${c.dist} m 떨어짐`]),
        row('주소', t.addr, fo.addr, c.reasons.foodAddrSigunguOnly ? [mk('no', '✕'), '비교 불가'] : [mk('part', '?'), '확인 필요']),
        row('법정동', tAdmin, fAdmin, c.reasons.adminSameOnlySigungu ? [mk('part', '△'), '시군구까지만 같음'] : [mk('part', '?'), '확인 필요']),
        row('좌표계', CRS_KO[ts.crs] || ts.crs, CRS_KO[fo.crs] || fo.crs, c.reasons.foodCrsUnverified ? [mk('part', '△'), '거리 신뢰 제한'] : [mk('ok', '✓'), '둘 다 선언']),
        row('후보 근거', '—', '—', [mk('part', '△'), c.basis === 'NAME_DISTANCE_HEURISTIC' ? '이름·거리 규칙' : '이름·근접 규칙']),
        row('결정', '—', '—', [mk('no', '–'), '미결정 · 사람 검토 전'])));
    const rec = (cls, src, name, meta) => h('div', { class: 'card rec ' + cls }, h('div', { class: 'src' }, src), h('div', { class: 'nm' }, name), meta.map((m) => h('div', { class: 'place-meta' }, m)));
    const reasons = h('div', { class: 'reasons' },
      h('div', { class: 'reason' }, h('div', { class: 'n' }, '보류 이유 1'), h('div', { class: 't' }, '식품접객업 주소가 시군구까지만 있다'), h('div', { class: 'd' }, '도로명·번지가 없어 주소로 같은 곳인지 확인할 수 없다')),
      h('div', { class: 'reason' }, h('div', { class: 'n' }, '보류 이유 2'), h('div', { class: 't' }, '식품접객업 좌표의 좌표계를 원천이 밝히지 않았다'), h('div', { class: 'd' }, `${c.dist} m라는 거리를 그대로 믿을 근거가 없다(미검증)`)),
      h('div', { class: 'reason' }, h('div', { class: 'n' }, '보류 이유 3'), h('div', { class: 't' }, '법정동이 시군구(군산시)까지만 같다'), h('div', { class: 'd' }, `식품접객업에 동 정보가 없어 더 좁힐 수 없다 · ${N.identity_reasons_all3}쌍 모두 세 이유가 같다`)));
    const jl = J['cand:' + c.id];
    fill($('#D-main'),
      h('div', { class: 'pair' },
        rec('', 'TourAPI 관광정보', t.name, [`${ts.type} · contentid ${t.id}`, t.addr]),
        rec('food', '식품접객업', fo.name, [`${fo.kind}${fo.licenseDate ? ' · 인허가 ' + fo.licenseDate : ''}`, fo.addr])),
      h('div', { class: 'cmpwrap' }, h('div', { class: 'card', style: 'overflow:auto' }, table,
        jl ? h('details', { class: 'raw noppt', style: 'margin-top:8px' }, h('summary', null, '근거: JSON-LD 원문(후보 노드)'), h('pre', null, JSON.stringify(jl, null, 1))) : null),
        h('div', { class: 'minimap' }, h('div', { class: 'map', id: 'mapD' }), h('div', { class: 'basemap-off' }, '배경 지도 없음(인터넷 필요)'))),
      reasons);
    drawDMap(c, t);
  }
  function drawDMap(c, t) {
    const fo = c.food;
    const mid = [(t.lng + fo.lng) / 2, (t.lat + fo.lat) / 2];
    // 두 점이 지도에서 약 150 px 떨어지도록 확대(최대 22). 2.4 m 같은 짧은 거리도 두 점이 겹치지 않게 한다.
    const mpp0 = 78271.517 * Math.cos((mid[1] * Math.PI) / 180); // MapLibre: 줌 0에서 지구 둘레 = 512 px
    const zoom = Math.min(22, Math.max(14, Math.log2((mpp0 * 150) / Math.max(c.dist, 0.5))));
    const dm = makeMap('mapD', { center: mid, zoom, interactive: true, maxZoom: 22 }, (m) => {
      m.addControl(new maplibregl.ScaleControl({ maxWidth: 120, unit: 'metric' }), 'bottom-left');
      m.addSource('d', { type: 'geojson', data: FC([
        line([t.lng, t.lat], [fo.lng, fo.lat], { kind: 'l' }),
        pt(t.lng, t.lat, { kind: 't', label: 'TourAPI' }), pt(fo.lng, fo.lat, { kind: 'f', label: '식품접객업' }),
        pt(mid[0], mid[1], { kind: 'm', label: `${c.dist} m` })]) });
      m.addLayer({ id: 'd-line', type: 'line', source: 'd', filter: ['==', ['get', 'kind'], 'l'], paint: { 'line-color': COL.food, 'line-width': 3, 'line-dasharray': [3, 2] } });
      m.addLayer({ id: 'd-t', type: 'circle', source: 'd', filter: ['==', ['get', 'kind'], 't'], paint: { 'circle-radius': 10, 'circle-color': COL.tour, 'circle-stroke-color': '#fff', 'circle-stroke-width': 3 } });
      m.addLayer({ id: 'd-f', type: 'circle', source: 'd', filter: ['==', ['get', 'kind'], 'f'], paint: { 'circle-radius': 10, 'circle-color': COL.food, 'circle-stroke-color': '#fff', 'circle-stroke-width': 3 } });
      m.addLayer({ id: 'd-lab', type: 'symbol', source: 'd', filter: ['in', ['get', 'kind'], ['literal', ['t', 'f']]], layout: { 'text-field': ['get', 'label'], 'text-font': FONT, 'text-size': 15, 'text-variable-anchor': ['top', 'bottom', 'left', 'right'], 'text-radial-offset': 1.3, 'text-allow-overlap': true }, paint: TEXT_HALO });
      m.addLayer({ id: 'd-mid', type: 'symbol', source: 'd', filter: ['==', ['get', 'kind'], 'm'], layout: { 'text-field': ['get', 'label'], 'text-font': FONT, 'text-size': 20, 'text-allow-overlap': true, 'text-anchor': 'bottom', 'text-offset': [0, -0.6] }, paint: TEXT_HALO });
      markReady('D', m);
    });
    if (mapD) mapD.remove();
    mapD = dm;
  }

  /* ---------- 라우팅 ---------- */
  const VIEWS = ['S', 'A', 'B', 'C', 'D'];
  const INIT = { S: initS, A: initA, B: initB, C: initC, D: initD };
  const UPDATE = {
    B: (arg) => { if (arg && tourById.has(arg)) renderB(arg); },
    C: (arg) => { if (arg && C_LEVELS[arg]) setCMode(arg); },
    D: (arg) => { const c = D.cands.find((x) => x.id === arg); if (c) { dCurrent = c; renderD(); } },
  };
  const inited = {};
  function show(v, arg) {
    VIEWS.forEach((x) => {
      $('#view-' + x).classList.toggle('on', x === v);
      document.querySelector(`.tabs [data-view="${x}"]`).setAttribute('aria-selected', String(x === v));
    });
    if (!inited[v]) { inited[v] = true; INIT[v](arg); } else if (UPDATE[v] && arg) UPDATE[v](arg);
    [mapB, mapC, mapD].forEach((m) => { if (m) m.resize(); });
  }
  function route() {
    const parts = location.hash.replace(/^#/, '').split('/');
    const v = VIEWS.indexOf(parts[0]) >= 0 ? parts[0] : 'S';
    show(v, parts[1] ? decodeURIComponent(parts[1]) : null);
  }
  document.querySelectorAll('.tabs button').forEach((b) => b.addEventListener('click', () => { location.hash = b.dataset.view; }));
  window.addEventListener('hashchange', route);
  route();
})();
