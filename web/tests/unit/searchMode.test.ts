// 장소 찾기 검색창: 장소 이름이면 기존 이름 찾기, 여행 문장이면 코스 추천.
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { beforeAll, describe, expect, it } from 'vitest';
import { searchMode, setIntentTriggers } from '../../src/course/searchMode';
import { fullIndex } from './data';

const intents = JSON.parse(
  readFileSync(fileURLToPath(new URL('../../../data/export/course/v1/intents.json', import.meta.url)), 'utf-8'),
) as { triggers: string[] };
const places = fullIndex().places;

describe('검색창 갈래', () => {
  beforeAll(() => setIntentTriggers(intents.triggers));

  it('장소 이름은 기존처럼 이름 찾기', () => {
    for (const q of ['동국사', '경암동 철길마을', '은파호수공원', '군산근대역사박물관', '이성당']) expect(searchMode(q, places), q).toBe('name');
  });

  it('여행 문장은 코스 추천(이름 일부와 겹쳐도)', () => {
    for (const q of [
      '부모님을 모시고 갈수있는 역사 박물관',
      '부모님을 모시고 갈 수 있는 역사 박물관',
      '역사 박물관',
      '아이와 반려동물을 데리고 갈 수 있는 산책',
      '휠체어 탄 할머니랑 짬뽕 먹으러',
    ]) expect(searchMode(q, places), q).toBe('course');
  });
});
