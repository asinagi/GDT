// 검색 문장에서 장소 이름을 찾아 "꼭 들를 곳"(anchors)으로 만든다. 말한 순서를 지킨다.
// 예: "고래설렁탕 들렀다가 메가커피 가고 불꽃축제 가고싶어"
//   → 고래설렁탕(식품접객업) → 메가커피(앞 장소에서 가장 가까운 지점) / 불꽃축제는 데이터에 없어 '찾지 못함'
// 찾는 곳: 코스 후보(관광정보·무장애 음식점) + 장소 찾기 데이터 6,481곳(식품접객업 포함) + 축제 목록.
import type { PlaceSummary } from '../data/types';
import { haversineKm, type StaticCourseData, type StaticPlace } from './engine';
import { festivalPeriod, festivalStatus, type FestivalData } from './festival';

/** 흔히 부르는 이름 → 데이터의 정식 이름(공백·기호를 뺀 소문자). 필요하면 여기에 더한다. */
export const ALIASES: Record<string, string[]> = {
  메가커피: ['메가엠지씨커피', '메가mgc커피'],
  메가: ['메가엠지씨커피', '메가mgc커피'],
  스벅: ['스타벅스'],
  투썸: ['투썸플레이스'],
  이디야: ['이디야커피'],
  짬뽕축제: ['짬뽕페스티벌'],
};

const norm = (s: string) => s.normalize('NFC').replace(/[\s()[\]·,.\-_/&'"]/g, '').toLowerCase();

/** 낱말 끝의 이동·조사 말을 뗀다(여러 번). */
const SUFFIX =
  /(들렀다가|들렸다가|들렀다|들러서|들르고|들리고|들려서|들렀고|갔다가|가서|가고|가기|가자|가는|가보고|먹고|마시고|보고|구경하고|거쳐서|거쳐|찍고|에서는|에서|으로|이랑|하고|까지|부터|후에|후|좀|랑|로|와|과|을|를|은|는|이|가|도|에)$/;
/** 장소 이름이 아닌 낱말(이런 낱말은 못 찾아도 '찾지 못함'으로 알리지 않는다) */
const NOT_PLACE =
  /(싶|주세요|해줘|추천|코스|여행|다음|그리고|먼저|마지막|들렀|들러|들리|들르|데리고|모시고|같이|함께|하루|당일|근처|주변|밥먹|먹고|마시|산책후|구경)/;
/** 장소처럼 보이는 끝말(못 찾으면 '찾지 못함'으로 알린다) */
const PLACEISH = /(축제|페스티벌|야시장|시장|공원|카페|커피|식당|해수욕장|박물관|미술관|기념관|마을|설렁탕|국밥|횟집|반점|짬뽕|빵집|제과|성당|사찰|호수|항|섬)$/;

const GUNSAN: [number, number] = [35.967, 126.737];
const MAX_CHAIN = 40;

interface Entry {
  key: string;
  place: StaticPlace;
  rank: number; // 0 = 코스 후보(무장애·주차 점수 있음), 1 = 장소 찾기 데이터
}

function stripSuffix(t: string): string {
  let s = t;
  for (let i = 0; i < 3 && s.length > 2; i++) {
    const next = s.replace(SUFFIX, '');
    if (next === s) break;
    // "밥먹고"→"밥"처럼 한 글자만 남으면 장소 이름이 아니다(빈 값으로 돌려 건너뛰게)
    if (next.length < 2) return '';
    s = next;
  }
  return s;
}

function fromSummary(p: PlaceSummary): StaticPlace | null {
  if (!p.location || p.anchor_source === 'parking') return null;
  const lat = Number(p.location.lat);
  const lng = Number(p.location.lng);
  if (!Number.isFinite(lat) || !Number.isFinite(lng)) return null;
  return {
    id: `ui:${p.place_id}`,
    name: p.name,
    kind: p.category.group === 'food' ? 'food' : 'spot',
    category: p.category.label,
    lat,
    lng,
    addr: p.address.text,
    lcls: '',
    acc: 0,
    acc_tags: [],
    acc_has_data: false,
    pet: p.cond.PET_ACCOMPANY?.status === 'MET' ? true : null,
    source: p.anchor_source,
    parking: 0,
    parking_tags: [],
    parking_info: null,
    place_id: p.place_id,
  };
}

export interface AnchorResult {
  places: StaticPlace[];
  matched: { text: string; name: string; place_id: string }[];
  unmatched: string[];
  /** 장소 이름을 누가 뽑았는지: ai = Gemini, rules = 말끝 떼기 규칙 */
  source: 'ai' | 'rules';
}

/** mentions: AI(Gemini)가 문장에서 뽑은 장소 이름(말한 순서). 있으면 문장을 직접 쪼개지 않고 이 이름들을 데이터와 맞춘다.
 * AI가 없는 이름을 말해도 데이터에 없으면 '찾지 못한 곳'으로만 알리고 코스에 넣지 않는다. */
export function resolveAnchors(
  query: string,
  data: StaticCourseData,
  uiPlaces: PlaceSummary[] | undefined,
  fest: FestivalData | null,
  mentions?: string[],
): AnchorResult {
  const triggers = new Set([...data.intents.flatMap((i) => i.triggers), ...data.stopwords]);
  // 찾을 목록: 코스 후보를 먼저(같은 장소면 점수가 있는 쪽을 쓴다)
  const pool: Entry[] = data.places.map((p) => ({ key: norm(p.name), place: p, rank: 0 }));
  const have = new Set(data.places.map((p) => p.place_id).filter(Boolean));
  for (const s of uiPlaces ?? []) {
    if (have.has(s.place_id)) continue;
    const sp = fromSummary(s);
    if (sp) pool.push({ key: norm(sp.name), place: sp, rank: 1 });
  }

  /** "역사 박물관"·"바다 공원"처럼 의도 단어로만 된 짧은 말은 가게 이름이 아니다(이름 일부 일치로 고정하지 않는다). */
  const tripWords = [...triggers].filter((t) => t.length >= 2).sort((a, b) => b.length - a.length);
  const isGeneric = (key: string) => {
    let rest = key;
    for (const t of tripWords) rest = rest.split(t).join('');
    return rest.length < 2 && key.length <= 5;
  };

  const festPlace = (key: string): StaticPlace | null => {
    if (!fest || key.length < 3) return null; // 두 글자("은파")로는 축제를 찾지 않는다(지명일 때가 많다)
    const keys = [key, ...(ALIASES[key] ?? [])];
    const core = key.replace(/(축제|페스티벌)$/, '');
    for (const f of fest.festivals) {
      const fn = norm(f.name);
      if (keys.some((k) => fn.includes(k)) || (core !== key && core.length >= 2 && fn.includes(core))) {
        const st = festivalStatus(f);
        return {
          id: f.id, name: f.name, kind: 'festival', category: '축제', lat: f.lat, lng: f.lng, addr: f.addr, lcls: '',
          acc: 0, acc_tags: [], acc_has_data: false, pet: null, source: 'TourAPI 행사·축제',
          parking: 0, parking_tags: [], parking_info: null, place_id: f.place_id,
          festival: { emoji: f.emoji, period: festivalPeriod(f), status: st, venue: f.venue },
        };
      }
    }
    return null;
  };

  const candidates = (key: string): StaticPlace[] => {
    if (key.length < 2 || triggers.has(key)) return [];
    const f = festPlace(key);
    if (f) return [f];
    const keys = [key, ...(ALIASES[key] ?? [])];
    // 두 글자 지명("은파", "월명")은 같은 이름 식당보다 그 이름으로 시작하는 관광지를 먼저(은파호수공원·은파 물빛다리)
    if (key.length === 2) {
      const area = pool.filter((e) => e.place.kind === 'spot' && e.rank === 0 && e.key.startsWith(key));
      if (area.length) return area.map((e) => e.place);
    }
    const exact = pool.filter((e) => keys.includes(e.key));
    if (exact.length) return exact.sort((a, b) => a.rank - b.rank).map((e) => e.place);
    if (key.length < 3 || isGeneric(key)) return [];
    const part = pool.filter((e) => keys.some((k) => e.key.includes(k)));
    return part.length && part.length <= MAX_CHAIN ? part.sort((a, b) => a.rank - b.rank).map((e) => e.place) : [];
  };

  const found: { text: string; cands: StaticPlace[] }[] = [];
  const unmatched: string[] = [];
  const fromAi = !!mentions?.length;
  for (const m of fromAi ? mentions! : []) {
    const text = stripSuffix(m.trim()) || m.trim();
    const c = candidates(norm(text));
    if (c.length) found.push({ text, cands: c });
    else if (!triggers.has(norm(text))) unmatched.push(text);
  }
  // AI가 없으면 규칙으로: 낱말로 나누고(두 낱말을 붙인 이름도 먼저 본다: "경암동 철길마을")
  const raw = fromAi ? [] : query.split(/[\s,·/→>]+|그리고|다음에/).map((t) => t.trim()).filter(Boolean);
  for (let i = 0; i < raw.length; i++) {
    const nextWord = i + 1 < raw.length ? stripSuffix(raw[i + 1]) : '';
    if (nextWord) {
      // 띄어 쓴 이름("메가 커피", "경암동 철길마을")은 두 낱말을 붙여서 먼저 본다. 다음 낱말이 말 끝뿐이면 붙이지 않는다.
      const joined = norm(raw[i] + nextWord);
      const c2 = joined.length >= 4 ? candidates(joined) : [];
      if (c2.length) {
        found.push({ text: `${raw[i]} ${nextWord}`, cands: c2 });
        i++;
        continue;
      }
    }
    const text = stripSuffix(raw[i]);
    const key = norm(text);
    if (NOT_PLACE.test(key) || triggers.has(key)) continue;
    const c = candidates(key);
    if (c.length) found.push({ text, cands: c });
    else if (PLACEISH.test(key) && key.length >= 3) unmatched.push(text);
  }

  // 지점이 여럿이면 앞(없으면 뒤)에 말한 장소와 가장 가까운 곳. 아무 기준도 없으면 군산 시내 기준.
  const chosen: (StaticPlace | null)[] = found.map((f) => (f.cands.length === 1 ? f.cands[0] : null));
  for (let i = 0; i < found.length; i++) {
    if (chosen[i]) continue;
    const ref = chosen.slice(0, i).reverse().find(Boolean) ?? chosen.slice(i + 1).find(Boolean);
    const at: [number, number] = ref ? [ref.lat, ref.lng] : GUNSAN;
    chosen[i] = [...found[i].cands].sort((a, b) => haversineKm(at, [a.lat, a.lng]) - haversineKm(at, [b.lat, b.lng]))[0];
  }

  const places: StaticPlace[] = [];
  const matched: AnchorResult['matched'] = [];
  chosen.forEach((p, i) => {
    if (!p || places.some((q) => q.id === p.id || (!!p.place_id && q.place_id === p.place_id))) return;
    places.push(p);
    matched.push({ text: found[i].text, name: p.name, place_id: p.place_id });
  });
  return { places, matched, unmatched, source: fromAi ? 'ai' : 'rules' };
}
