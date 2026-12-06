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

/** 메뉴 단어. "대패삼겹살이 좋을거 같아"처럼 메뉴만 말하면 그 메뉴 이름이 들어간 근처 식당을 점심으로 넣는다. */
export const MENU_WORDS = [
  '대패', '삼겹살', '오겹살', '목살', '갈비', '불고기', '고기', '짬뽕', '짜장', '탕수육', '국밥', '순대', '칼국수', '냉면', '막국수',
  '횟집', '물회', '해물', '아구', '꽃게', '게장', '백반', '한정식', '비빔밥', '돈까스', '초밥', '스시', '라멘', '우동', '치킨',
  '피자', '햄버거', '파스타', '빵', '베이커리', '떡볶이', '분식', '커피', '디저트', '설렁탕', '곰탕', '감자탕', '해장국',
  '족발', '보쌈', '닭갈비', '삼계탕', '장어', '조개', '쭈꾸미', '낙지', '갈비탕', '육개장', '김치찌개', '된장찌개',
];
/** 같은 음식의 다른 표기. 하나를 말하면 둘 다 찾는다. */
export const MENU_VARIANTS: Record<string, string[]> = {
  돈가스: ['돈까스'], 돈까스: ['돈가스'], 아귀: ['아구'], 아구: ['아귀'], 주꾸미: ['쭈꾸미'], 쭈꾸미: ['주꾸미'],
  자장: ['짜장'], 짜장: ['자장'], 순댓국: ['순대국'], 순대국: ['순댓국'], 곰장어: ['꼼장어'], 꼼장어: ['곰장어'],
};
/** 음식 이야기지만 메뉴가 아닌 말(식당을 고르는 기준이 될 수 없다) */
const GENERIC_FOOD = new Set(['맛집', '식당', '음식', '음식점', '밥', '밥집', '먹거리', '요리', '점심', '저녁', '아침', '간식', '식사']);
/** 가게 이름에 자주 들어가지만 음식이 아닌 말(엄마손식당, 할매국밥, 우리집…): 동행·몸 상태·장소를 말할 때 쓰인다 */
const NOT_MENU = new Set([
  '엄마', '아빠', '어머니', '아버지', '어머님', '아버님', '부모', '부모님', '할머니', '할아버지', '할매', '할배',
  '아이', '아기', '애기', '아들', '딸', '친구', '가족', '동생', '언니', '오빠', '누나', '형', '남편', '아내', '와이프',
  '연인', '커플', '우리', '우리집', '고향', '시골', '무릎', '다리', '허리', '장애', '휠체어', '유모차',
  '강아지', '반려견', '고양이', '바다', '호수', '공원', '산', '섬', '시내', '동네',
]);
/** 다른 표기도 함께(낱말 안에 들어 있어도: 아귀찜 → 아구찜, 돈가스정식 → 돈까스정식) */
const withVariants = (ws: string[]) =>
  [...new Set(ws.flatMap((w) => [w, ...Object.entries(MENU_VARIANTS).flatMap(([a, bs]) => (w.includes(a) ? bs.map((x) => w.replace(a, x)) : []))]))];

/** "축제"·"페스티벌"처럼 축제 이름 없이 축제에 가고 싶다는 말 */
const FESTIVAL_WORD_ONLY = /^(축제|페스티벌|야시장|행사)$/;
const STATUS_RANK = { ongoing: 0, upcoming: 1, unknown: 2, ended: 3 } as const;
const MAX_CHAIN = 40;

interface Entry {
  key: string;
  place: StaticPlace;
  rank: number; // 0 = 코스 후보(무장애·주차 점수 있음), 1 = 장소 찾기 데이터
}

/** name 안에 key와 한 글자만 다른 같은 길이 부분이 있는지(오타 한 글자) */
function oneOff(key: string, name: string): boolean {
  for (let i = 0; i + key.length <= name.length; i++) {
    let diff = 0;
    for (let j = 0; j < key.length && diff <= 1; j++) if (name[i + j] !== key[j]) diff++;
    if (diff === 1) return true;
  }
  return false;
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
  /** 메뉴만 말했을 때(예: 대패삼겹살): 그 메뉴 이름이 들어간 식당 후보. 경로마다 가장 가까운 곳을 점심으로 */
  menu: { text: string; words: string[]; pool: StaticPlace[]; pos: number | null } | null;
  /** 축제 이름 없이 "축제"만 말했을 때: 경로마다 한 곳씩 넣을 축제 후보(진행 중·예정·기간 미확인·종료 순) */
  festivals: StaticPlace[];
}

/** 메뉴 단어로만 된 말인지("대패삼겹살" = 대패 + 삼겹살). 가게 이름("메가커피", "고래설렁탕")은 아니다. */
function menuWordsIn(key: string): string[] {
  const hits = MENU_WORDS.filter((w) => key.includes(w)).sort((a, b) => key.indexOf(a) - key.indexOf(b));
  if (!hits.length) return [];
  let rest = key;
  for (const w of [...hits].sort((a, b) => b.length - a.length)) rest = rest.split(w).join('');
  return rest.length < 2 ? hits : [];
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

  const asPlace = (f: FestivalData['festivals'][number]): StaticPlace => {
    const st = festivalStatus(f);
    return {
      id: f.id, name: f.name, kind: 'festival', category: '축제', lat: f.lat, lng: f.lng, addr: f.addr, lcls: '',
      acc: 0, acc_tags: [], acc_has_data: false, pet: null, source: 'TourAPI 행사·축제',
      parking: 0, parking_tags: [], parking_info: null, place_id: f.place_id,
      festival: { emoji: f.emoji, period: festivalPeriod(f), status: st, venue: f.venue },
    };
  };
  const festPlace = (key: string): StaticPlace | null => {
    if (!fest || key.length < 3) return null; // 두 글자("은파")로는 축제를 찾지 않는다(지명일 때가 많다)
    const keys = [key, ...(ALIASES[key] ?? [])];
    const core = key.replace(/(축제|페스티벌)$/, '');
    for (const f of fest.festivals) {
      const fn = norm(f.name);
      if (keys.some((k) => fn.includes(k)) || (core !== key && core.length >= 2 && fn.includes(core))) return asPlace(f);
    }
    return null;
  };
  // 메뉴: 정확한 가게 이름이 아니고 메뉴 단어로만 된 말
  let menuText = '';
  let menuWords: string[] = [];
  let menuPos: number | null = null; // 메뉴를 말한 자리: 그 앞에 말한 장소 수(갈비탕 먹고 → 박물관이면 0)
  // 동네 이름("수송", "나운동")은 지점명("○○ 수송점") 때문에 식당 이름에 많이 나와도 메뉴가 아니다
  const areaWords = new Set<string>();
  for (const s of uiPlaces ?? []) {
    for (const a of [s.area?.label, s.area?.group_label]) {
      if (!a) continue;
      const k = norm(a);
      areaWords.add(k);
      if (k.length >= 3) areaWords.add(k.replace(/(동|읍|면|리)$/, ''));
    }
  }
  const foodEntries = pool.filter((e) => e.place.kind === 'food');
  /** 메뉴 자동 인식: 목록에 없어도 군산 식당 이름에 들어 있는 음식이면 메뉴로 본다(예: 마라탕, 쌀국수, 곱창).
   * 동네 이름·가게 이름·일반적인 말은 빼고, 그 말이 들어간 이름의 대부분(80% 이상)이 식당일 때만. */
  const dataMenu = (key: string): string[] => {
    if (key.length < 2 || key.length > 8 || GENERIC_FOOD.has(key) || NOT_MENU.has(key) || NOT_PLACE.test(key)) return [];
    if (triggers.has(key) && !MENU_WORDS.includes(key)) return [];
    if (/(동|읍|면|리|점|시|구|군)$/.test(key) || [...areaWords].some((a) => a === key || a.startsWith(key))) return [];
    if (pool.some((e) => e.key === key)) return []; // 정확한 가게 이름
    if (key.length === 2 && pool.some((e) => e.rank === 0 && e.place.kind === 'spot' && e.key.startsWith(key))) return []; // 지명(은파)
    const ws = withVariants([key]);
    const food = foodEntries.filter((e) => ws.some((w) => e.key.includes(w))).length;
    const all = pool.filter((e) => ws.some((w) => e.key.includes(w))).length;
    return food >= (key.length >= 3 ? 1 : 2) && food >= all * 0.8 ? ws : [];
  };
  const takeMenu = (text: string, key: string, pos: number | null): boolean => {
    if (menuWords.length) return false; // 메뉴는 하나만(두 번째 음식 이름은 가게 이름으로 찾는다)
    if (pool.some((e) => e.key === key) || ALIASES[key]) return false;
    const listed = menuWordsIn(key);
    const ws = listed.length ? withVariants(key.length > listed[0].length ? [key, ...listed] : listed) : dataMenu(key);
    if (!ws.length) return false;
    menuText = text;
    menuWords = ws;
    menuPos = pos;
    return true;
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
    if (part.length && part.length <= MAX_CHAIN) return part.sort((a, b) => a.rank - b.rank).map((e) => e.place);
    // 다섯 글자 이상이면 한 글자 틀린 것까지(예: "근대역사말물관" → 군산근대역사박물관)
    if (key.length >= 5) {
      const typo = pool.filter((e) => oneOff(key, e.key));
      if (typo.length && typo.length <= MAX_CHAIN) return typo.sort((a, b) => a.rank - b.rank).map((e) => e.place);
    }
    return [];
  };

  const found: { text: string; cands: StaticPlace[] }[] = [];
  const unmatched: string[] = [];
  const fromAi = !!mentions?.length;
  for (const m of fromAi ? mentions! : []) {
    const text = stripSuffix(m.trim()) || m.trim();
    if (takeMenu(text, norm(text), found.length)) continue;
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
    if (takeMenu(text, key, found.length)) continue;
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
  // AI가 메뉴를 장소로 안 뽑았어도 문장에서 메뉴를 찾는다
  if (!menuWords.length) {
    for (const t of query.split(/[\s,·/→>]+/)) {
      const text = stripSuffix(t.trim());
      if (text && takeMenu(text, norm(text), null)) break;
    }
  }
  const menu = menuWords.length
    ? {
        text: menuText,
        words: menuWords,
        pool: pool.filter((e) => e.place.kind === 'food' && menuWords.some((w) => e.key.includes(w))).map((e) => e.place),
        pos: menuPos,
      }
    : null;
  // "축제"만 말하고 어떤 축제인지 안 말했으면 경로마다 한 곳씩
  const festivals =
    fest &&
    // '축제'·'페스티벌'을 따로 말했을 때만("불꽃축제"처럼 없는 축제 이름은 '찾지 못한 곳'으로만 알린다)
    query.split(/[\s,·/→>]+/).some((t) => FESTIVAL_WORD_ONLY.test(norm(stripSuffix(t)))) &&
    !places.some((p) => p.kind === 'festival')
      ? [...fest.festivals]
          .sort((a, b) => STATUS_RANK[festivalStatus(a)] - STATUS_RANK[festivalStatus(b)])
          .map(asPlace)
      : [];
  return { places, matched, unmatched, source: fromAi ? 'ai' : 'rules', menu: menu && menu.pool.length ? menu : null, festivals };
}
