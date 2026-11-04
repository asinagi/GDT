# data/mapped — 구형 매핑 산출물(LEGACY)과 P4 근접 후보

이 폴더의 두 파일은 2026-10-06에 만든 구형 산출물이다. 지우거나 고치지 않고 감사·호환용으로만 보존한다(S2-B2 M9).
새 기능(XML·JSON-LD·RDF·UI·분석)은 이 파일을 읽지 않고 `data/contract/`의 공식 표를 `scripts/contract/contract_data.py`로 읽는다.

| 파일 | 상태 | 공식 경로 |
|---|---|---|
| `canonical_places.csv` | LEGACY. 음식점 51곳 중 47건을 사람 승인 없이 두 원천의 한 장소로 병합(EXACT_MATCH 38, HIGH_CONFIDENCE_MATCH 2, REVIEW 6, AMBIGUOUS 1) | 장소 `data/contract/places.csv`, 원천 연결 `data/contract/place_source_links.csv` |
| `tourapi_foodservice_mapping.csv` | LEGACY. 같은 51곳의 휴리스틱 매칭 결과 | 후보 `data/contract/match_candidates.csv`(모두 UNDECIDED), 평가 이력 `data/contract/match_evaluations.csv` |
| `parking_nearby_candidates.csv` | 사용 중. P4 `scripts/clean/07_link_candidates.py` 산출물 | 공간 관계 `data/contract/spatial_relations.csv`의 입력 |

- `PLACE_000001` 형식의 구형 ID는 공식 장소 ID가 아니다. 대응은 `data/contract/legacy/canonical_place_id_map.csv`에서 찾는다. 구형 병합 47건은 공식 마스터에서 두 장소로 남고, 같은 장소인지는 사람 검토(`data/contract/match_reviews.csv`) 전까지 정하지 않는다.
- 생성기 `scripts/mapping/01_map_tourapi_foodservice.py`·`02_build_canonical_places.py`는 `--allow-legacy-rebuild` 없이 실행하면 멈춘다.
- 구형 파일을 참조해도 되는 코드와 역할은 `scripts/contract/jdt_contract.py`의 `LEGACY_MASTER_REFERENCES`에 있고, 계약 검사 C07L이 확인한다.
- 자세한 규칙: `docs/data_design/13_data_contract_v1.md` 10장.
