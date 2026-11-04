"""
scripts/xml/transform_xml.py
-----------------------------
XML을 입력으로 CSV와 정적 HTML을 만든다(S3-A). 입력은 XML뿐이며 계약 CSV를 읽지 않는다.

출력(data/xml/export/)
  places.csv               장소 목록. 계약 places.csv와 같은 열·형식(BOM, LF)이라 왕복이 손실 없으면 바이트가 같다
  place_source_links.csv   장소–원천 연결. 계약 place_source_links.csv와 같은 열·형식
  places.html              전체 XML의 장소 검색·상세 확인 화면(수업 시연·검증용, 추천 UI 아님)
  places_sample.html       표본 XML의 같은 화면

사용: py -I -X utf8 scripts/xml/transform_xml.py
"""

import html
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.contract import materialize_contract as MZ  # noqa: E402
from scripts.xml import jdt_xml as X  # noqa: E402

TYPE_LABEL = {"tourapi": "관광지(TourAPI)", "foodservice": "음식점(Foodservice)", "parking": "주차장"}
STYLE = """
:root{--bg:#fdfdfc;--fg:#1d1d1f;--muted:#5f6368;--line:#dadce0;--accent:#1f5fbf;--chip:#eef2f8}
@media (prefers-color-scheme:dark){:root{--bg:#18191b;--fg:#e8eaed;--muted:#9aa0a6;--line:#3c4043;--accent:#8ab4f8;--chip:#26292e}}
*{box-sizing:border-box}body{margin:0;padding:16px;background:var(--bg);color:var(--fg);font:14px/1.5 system-ui,"Malgun Gothic",sans-serif}
h1{font-size:20px;margin:0 0 4px}p.note{color:var(--muted);margin:0 0 12px}
.meta{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 12px;padding:0;list-style:none}
.meta li{background:var(--chip);border-radius:6px;padding:2px 8px}
.bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:8px}
input,select{font:inherit;padding:6px 8px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--fg)}
input{min-width:240px;flex:1}
.wrap{overflow-x:auto}table{border-collapse:collapse;width:100%}
th,td{border-bottom:1px solid var(--line);padding:6px;text-align:left;vertical-align:top}
th{position:sticky;top:0;background:var(--bg)}code{font-size:12px}
details summary{cursor:pointer;color:var(--accent)}details ul{margin:4px 0 8px;padding-left:18px}
.s-MET{color:#137333}.s-NOT_MET{color:#b3261e}
"""
SCRIPT = """
const rows=[...document.querySelectorAll('tbody tr')];
rows.forEach(r=>{r.dataset.s=r.textContent.toLowerCase()});
const q=document.getElementById('q'),t=document.getElementById('t'),n=document.getElementById('n');
function f(){const v=q.value.trim().toLowerCase(),ty=t.value;let k=0;
for(const r of rows){const ok=(!v||r.dataset.s.includes(v))&&(!ty||r.dataset.type===ty);r.hidden=!ok;if(ok)k++}
n.textContent=k.toLocaleString('ko-KR')+'곳 표시'}
q.addEventListener('input',f);t.addEventListener('change',f);f();
"""


def e(value) -> str:
    return html.escape(value, quote=True)


def export_csv(x: dict) -> dict:
    """{파일 이름: CSV 문자열}. 계약 산출물과 같은 열·작성 방식."""
    return {"places.csv": MZ.csv_text(MZ.FIELDS["places.csv"], x["places"]),
            "place_source_links.csv": MZ.csv_text(MZ.FIELDS["place_source_links.csv"], x["place_source_links"])}


def render_html(x: dict) -> str:
    places = {p["place_id"]: p for p in x["places"]}
    links = defaultdict(list)
    for l in x["place_source_links"]:
        links[l["place_id"]].append(l)
    obs = defaultdict(list)
    for o in x["condition_observations"]:
        obs[(o["place_id"], o["condition"])].append(o)
    explicit = defaultdict(list)
    for a in x["explicit_assertions"]:
        explicit[a["place_id"]].append(a)
    applicable = Counter()
    for c in x["catalog"]:
        for ptype in c["applies"]:
            applicable[ptype] += 1
    near = defaultdict(list)
    for s in x["spatial_relations"]:
        near[s["subject_place_id"]].append(s)
    record_place = {l["source_record_key"]: l["place_id"] for l in x["place_source_links"]}
    cands = defaultdict(list)
    for c in x["match_candidates"]:
        for key in (c["left_record"], c["right_record"]):
            if key in record_place:
                cands[record_place[key]].append(c)
    meta = x["meta"]
    types = Counter(p["anchor_source"] for p in x["places"])
    out = ["<!doctype html>", '<html lang="ko">', "<head>", '<meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width, initial-scale=1">',
           f"<title>JDT 장소 XML 확인</title>", f"<style>{STYLE}</style>", "</head>", "<body>",
           "<h1>JDT 군산 장소 XML 확인</h1>",
           '<p class="note">XML에서 만든 수업 시연·검증용 정적 화면이다. 여행 추천 화면이 아니다. '
           "조건은 관측이 있는 판정만 보이며, 나머지 조건은 기본 판정(NOT_COLLECTED)이다.</p>",
           '<ul class="meta">',
           f"<li>범위 {e(meta['scope'])}</li><li>계약 v{e(meta['contract_version'])}</li>",
           f"<li>장소 {len(x['places']):,}곳</li>",
           *[f"<li>{e(TYPE_LABEL[t])} {n:,}</li>" for t, n in sorted(types.items())],
           f"<li>원천 레코드 {len(x['source_records']):,}(범위 밖 {len(x['source_records_out_of_scope'])} 별도)</li>",
           f"<li>공간 관계 {len(x['spatial_relations']):,}</li>",
           f"<li>동일성 후보 {len(x['match_candidates'])}(모두 확정 아님)</li>",
           "</ul>",
           '<div class="bar"><input id="q" type="search" placeholder="이름·주소·장소 ID 검색" aria-label="검색">',
           '<select id="t" aria-label="장소 유형"><option value="">전체 유형</option>',
           *[f'<option value="{t}">{e(TYPE_LABEL[t])}</option>' for t in ("tourapi", "foodservice", "parking")],
           '</select><span id="n"></span></div>',
           '<div class="wrap"><table><thead><tr><th>장소 ID</th><th>이름</th><th>유형</th><th>분류</th>'
           "<th>주소</th><th>좌표</th><th>원천</th><th>상세</th></tr></thead><tbody>"]
    for p in x["places"]:
        pid = p["place_id"]
        coord = f"{p['lat']}, {p['lng']}" if p["lat"] else "없음"
        detail = ["<details><summary>보기</summary>", "<b>원천 연결</b><ul>"]
        detail += [f"<li><code>{e(l['source_record_key'])}</code> {e(l['link_basis'])}</li>" for l in links[pid]]
        detail.append("</ul><b>관측이 있는 조건 판정</b><ul>")
        for a in explicit[pid]:
            q = f", {e(a['qualifier'])}" if a["qualifier"] else ""
            ev = "; ".join(f"{e(o['source_field'])}={e(o['raw_value']) or '(빈 값)'}" for o in obs[(pid, a["condition"])])
            detail.append(f'<li>{e(a["condition"])}: <span class="s-{e(a["status"])}">{e(a["status"])}</span> '
                          f"({e(a['reason'])}{q}) 근거 {ev}</li>")
        rest = applicable[p["anchor_source"]] - len(explicit[pid])
        detail.append(f"<li>나머지 {rest}개 조건: 기본 판정 NOT_COLLECTED</li></ul>")
        if near[pid]:
            detail.append("<b>300m 안 공영주차장 후보(전용 주차장 아님)</b><ul>")
            detail += [f"<li>{e(s['rank'])}위 {e(places[s['object_place_id']]['name']) if s['object_place_id'] in places else ''} "
                       f"<code>{e(s['object_place_id'])}</code> {e(s['distance_m'])}m, {e(s['crs_status'])}</li>"
                       for s in near[pid]]
            detail.append("</ul>")
        if cands[pid]:
            detail.append("<b>동일성 후보(사람 승인 전, 장소를 합치지 않음)</b><ul>")
            detail += [f"<li><code>{e(c['left_record'])}</code> ↔ <code>{e(c['right_record'])}</code> "
                       f"{e(c['identity_decision'])}, {e(c['confidence_grade'])}</li>" for c in cands[pid]]
            detail.append("</ul>")
        detail.append("</details>")
        out.append(f'<tr data-id="{e(pid)}" data-type="{e(p["anchor_source"])}"><td><code>{e(pid)}</code></td>'
                   f"<td>{e(p['name'])}</td><td>{e(TYPE_LABEL[p['anchor_source']])}</td>"
                   f"<td>{e(p['k5_skos_label_ko'])}</td><td>{e(p['addr'])}</td><td>{e(coord)}</td>"
                   f"<td>{len(links[pid])}</td><td>{''.join(detail)}</td></tr>")
    out += ["</tbody></table></div>", f"<script>{SCRIPT}</script>", "</body>", "</html>", ""]
    return "\n".join(out)


def build_exports(full_tables: dict, sample_tables: dict) -> dict:
    """{경로: 바이트}."""
    out = {X.EXPORT_DIR / name: text.encode("utf-8") for name, text in export_csv(full_tables).items()}
    out[X.EXPORT_DIR / "places.html"] = render_html(full_tables).encode("utf-8")
    out[X.EXPORT_DIR / "places_sample.html"] = render_html(sample_tables).encode("utf-8")
    return out


def main():
    full = X.read_tables(X.parse(X.FULL_XML))
    sample = X.read_tables(X.parse(X.SAMPLE_XML))
    outputs = build_exports(full, sample)
    X.EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    for path, data in outputs.items():
        path.write_bytes(data)
        print(f"  {path.relative_to(ROOT).as_posix():42s} {len(data):>12,} bytes")
    print(f"XML → CSV 2개·HTML 2개 → {X.EXPORT_DIR.relative_to(ROOT).as_posix()}/")


if __name__ == "__main__":
    main()
