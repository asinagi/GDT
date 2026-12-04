# visualization/

| 파일 | 역할 |
|---|---|
| `index.html` | `docs/data_design/GDT_매핑_보기.html#v=overview`로 이동하는 바로가기 |
| `tools/build_viz_data.py` | 화면 데이터 생성기. 입력을 읽기만 하고 `docs/data_design/GDT_매핑_보기_assets/data/`와 `../DATA_PROVENANCE.json`만 쓴다 |

실행 코드(`gdtv.js`, `gdtv.css`)와 생성 데이터는 HTML 옆 `docs/data_design/GDT_매핑_보기_assets/`에 둔다. 상대 경로로 읽기 때문에 `file://`에서도 열린다.

```powershell
py -3.12 -I -X utf8 reports/gdt-rdf-visualization-2026-12-03/visualization/tools/build_viz_data.py
```

생성기가 `tools/`에 있는 이유: 저장소 `.gitignore`가 `build/`·`dist/`를 무시한다.

## 생성 데이터 형식(요약)

- `meta.js` → `window.GDTV_META`: 범위 3묶음 수치, 단계 흐름, UpSet, 관계 범주, 품질, 계보 명세·합계, 원천 파일 목록, 허브 노드
- `index.js` → `window.GDTV_INDEX`: 장소 6,610곳 목록(검색·필터용 열 배열)
- `matrix.js` → `window.GDTV_MATRIX`: 어휘표 79행 + 어휘표에 없는 구현 속성 행. 행마다 설계 필드와 실측(원천 머리글·정제 컬럼·RDF 사용 수·대조 결과)
- `candidates.js` → `window.GDTV_CANDS`: 동일성 후보 47건(좌우 레코드 상세, 계약 행, legacy 열, 평가)
- `shards/sNNN.js` → `GDTV_SHARD(k, data)`: 장소 노드 JSON-LD 원문, 근접 후보 요약(장소당 최대 400), 계보 줄. 장소 IRI 해시로 128개에 나눈다
