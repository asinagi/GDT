// 화면 데이터 읽기. 한 번 읽은 파일은 기억한다. meta.json의 형식·계약 버전이 화면과 다르면 읽기를 멈춘다.
import { CONFIG, type DatasetName } from '../config';
import type {
  BuildInfo, ColumnRow, Coverage, DatasetRow, FormatDoc, FormatsIndex, HomeData, Meta, PlaceDetail, PlacesIndex, Quality,
} from './types';

export class DataError extends Error {
  constructor(message: string, readonly kind: 'not-found' | 'network' | 'format' | 'version') {
    super(message);
  }
}

const STORAGE_KEY = 'jdt-dataset';

/** 표본 묶음은 ?dataset=sample로 연다. 탭을 닫기 전까지 유지되고 ?dataset=full로 되돌린다. */
export function currentDataset(): DatasetName {
  let chosen: DatasetName = 'full';
  try {
    const url = new URL(window.location.href).searchParams.get('dataset');
    if (url === 'sample' || url === 'full') {
      window.sessionStorage.setItem(STORAGE_KEY, url);
    }
    const stored = window.sessionStorage.getItem(STORAGE_KEY);
    if (stored === 'sample') chosen = 'sample';
  } catch {
    const url = new URL(window.location.href).searchParams.get('dataset');
    if (url === 'sample') chosen = 'sample';
  }
  return chosen;
}

const dataset = typeof window === 'undefined' ? 'full' : currentDataset();
const cache = new Map<string, Promise<unknown>>();

export function dataUrl(rel: string): string {
  return `${CONFIG.dataBase}/${dataset}/${rel}`;
}

async function fetchJson<T>(rel: string): Promise<T> {
  let res: Response;
  try {
    res = await fetch(dataUrl(rel), { headers: { Accept: 'application/json' } });
  } catch {
    throw new DataError('자료를 받지 못했습니다(네트워크).', 'network');
  }
  if (res.status === 404) throw new DataError('자료 파일이 없습니다.', 'not-found');
  if (!res.ok) throw new DataError(`자료를 받지 못했습니다(HTTP ${res.status}).`, 'network');
  // 정적 서버는 없는 파일에 index.html을 돌려줄 수 있다. JSON이 아니면 없는 파일로 본다.
  const type = res.headers.get('content-type') ?? '';
  if (!type.includes('json')) throw new DataError('자료 파일이 없습니다.', 'not-found');
  try {
    return (await res.json()) as T;
  } catch {
    throw new DataError('자료 파일의 형식이 맞지 않습니다.', 'format');
  }
}

function cached<T>(rel: string, check?: (v: T) => void): Promise<T> {
  let p = cache.get(rel) as Promise<T> | undefined;
  if (!p) {
    p = fetchJson<T>(rel).then((v) => {
      check?.(v);
      return v;
    });
    p.catch(() => cache.delete(rel));
    cache.set(rel, p);
  }
  return p;
}

function checkMeta(m: Meta) {
  if (m.schema !== CONFIG.schema || m.contract_version !== CONFIG.contractVersion) {
    throw new DataError(
      `데이터 버전이 맞지 않아 표시하지 않습니다(계약 v${m.contract_version ?? '?'}, 화면 v${CONFIG.contractVersion}).`,
      'version',
    );
  }
}

export const api = {
  dataset,
  meta: () => cached<Meta>('meta.json', checkMeta),
  build: () => cached<BuildInfo>('build.json'),
  index: () => api.meta().then(() => cached<PlacesIndex>('places-index.json')),
  place: (id: string) => cached<PlaceDetail>(`places/${encodeURIComponent(id)}.json`),
  datasets: () => cached<{ rows: DatasetRow[] }>('datasets.json'),
  links: <T>(name: 'source-links' | 'identity-candidates' | 'evaluations' | 'parking-nearby') =>
    cached<T>(`links/${name}.json`),
  coverage: () => cached<Coverage>('coverage.json'),
  columns: () => cached<{ source: string; rows: ColumnRow[] }>('columns.json'),
  quality: () => cached<Quality>('quality.json'),
  formatsIndex: () => cached<FormatsIndex>('formats/index.json'),
  format: (id: string) => cached<FormatDoc>(`formats/${encodeURIComponent(id)}.json`),
  home: () => cached<HomeData>('home.json'),
};
