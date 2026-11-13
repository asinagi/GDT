// 단위 시험이 읽는 화면 데이터(scripts/ui/build_ui_data.py 산출물). npm test 앞의 pretest가 없으면 만든다.
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import type { Meta, PlaceDetail, PlacesIndex } from '../../src/data/types';

const base = (ds: string) => fileURLToPath(new URL(`../../../data/export/ui/v0/${ds}/`, import.meta.url));

export function readJson<T>(ds: 'full' | 'sample', rel: string): T {
  return JSON.parse(readFileSync(base(ds) + rel, 'utf-8')) as T;
}

export const sampleIndex = () => readJson<PlacesIndex>('sample', 'places-index.json');
export const fullIndex = () => readJson<PlacesIndex>('full', 'places-index.json');
export const sampleMeta = () => readJson<Meta>('sample', 'meta.json');
export const sampleDetail = (id: string) => readJson<PlaceDetail>('sample', `places/${id}.json`);
