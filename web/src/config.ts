// 화면 설정. 지도 공급자·주소 검색 앱·데이터 경로는 여기서만 바꾼다.
// 빌드 때 환경 변수로 덮어쓸 수 있다(VITE_MAP_STYLE_URL 등). 비밀 키를 넣지 않는다.

const env = import.meta.env;

export const CONFIG = {
  /** 화면이 아는 데이터 계약 버전. meta.json과 다르면 장소를 그리지 않는다(핸드오프 1.3). */
  contractVersion: '1.0.1',
  /** 화면 데이터 형식 이름(scripts/ui/build_ui_data.py SCHEMA). */
  schema: 'jdt-ui-v0',
  /** 화면 데이터 위치. full(6,481곳)과 sample(표본 16곳) 묶음이 그 아래에 있다. */
  dataBase: (env.VITE_JDT_DATA_BASE as string | undefined) ?? '/ui/v0',
  map: {
    /** MapLibre 스타일 URL. 다른 공급자로 바꾸면 attribution도 함께 바꾼다. */
    styleUrl: (env.VITE_MAP_STYLE_URL as string | undefined) ?? 'https://tiles.openfreemap.org/styles/positron',
    provider: 'OpenFreeMap',
    /** 푸터 출처 한 줄. 지도 모서리 표기는 MapLibre가 스타일의 출처로 자동으로 붙인다. */
    attribution: [
      { label: 'OpenFreeMap', href: 'https://openfreemap.org' },
      { label: '© OpenMapTiles', href: 'https://www.openmaptiles.org/' },
      { label: '© OpenStreetMap 기여자', href: 'https://www.openstreetmap.org/copyright' },
    ],
    /** 지도 레이블 언어. name:ko가 없으면 name(군산 지역은 대부분 한글). */
    labelField: ['coalesce', ['get', 'name:ko'], ['get', 'name']] as unknown[],
    center: [126.72, 35.95] as [number, number],
    zoom: 10.6,
    minZoom: 7,
    maxZoom: 19,
    /** 이 확대 수준까지 가까운 장소를 숫자 원으로 묶는다(블루프린트 7.4 [가정]을 6,481곳 밀도에 맞춰 조정). */
    clusterMaxZoom: 16,
    clusterRadius: 56,
    /** 장소를 고를 때 확대 수준이 14 미만이면 15로 맞춘다(블루프린트 7.5). */
    selectMinZoom: 14,
    selectZoom: 15,
    /** 지도 스타일을 이 시간 안에 못 받으면 실패로 본다. */
    loadTimeoutMs: 15000,
  },
  /** 지도 앱 주소 검색. 좌표·경로를 넘기지 않고 주소 문자열만 넘긴다(핸드오프 8장). */
  addressSearch: {
    label: '카카오맵',
    url: (env.VITE_ADDRESS_SEARCH_URL as string | undefined) ?? 'https://map.kakao.com/link/search/{q}',
  },
  /** 코스 추천 자동차 도로 경로. OSRM(OpenStreetMap 기반, 키 없음) 공개 데모 서버는 소량·비상업 용도다.
   * 팀 서버로 바꿀 때 VITE_OSRM_URL. 받지 못하면 경유지 사이 직선과 어림 시간으로 그린다. */
  routing: {
    osrmUrl: ((env.VITE_OSRM_URL as string | undefined) ?? 'https://router.project-osrm.org').replace(/\/+$/, ''),
    provider: 'OSRM(OpenStreetMap)',
    timeoutMs: 8000,
  },
  serviceName: 'JDT 군산',
} as const;

export type DatasetName = 'full' | 'sample';
