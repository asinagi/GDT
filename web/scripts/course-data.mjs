// 코스 추천 정적 데이터(data/export/course/v1/places.json)를 준비한다. predev·prebuild·pretest에서 ui-data.mjs 다음에 실행된다.
// 입력(원천 CSV·추천 스크립트)이 출력보다 새것이거나 출력이 없으면 Python으로 다시 만든다. --force는 항상 만든다.
// Python 찾는 순서는 ui-data.mjs와 같다: JDT_PYTHON → Windows: py -3, python, python3 / 그 밖: python3, python.
import { spawnSync } from 'node:child_process';
import { existsSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const OUT = join(ROOT, 'data', 'export', 'course', 'v1', 'festivals.json'); // places.json과 함께 쓰인다(마지막에 써지는 파일)
const SCRIPT = join(ROOT, 'scripts', 'course', 'recommender.py');
const INPUTS = [
  SCRIPT,
  'scripts/course/graph_places.py',
  'scripts/jsonld/graph_data.py',
  'data/entities.json',
  'data/jsonld/manifest.json',
  'data/festivals/festival_dates_tourapi.csv', // 축제 공식 기간(TourAPI detailIntro2)
  'data/export/ui/v0/full/places-index.json', // 장소 찾기 화면 id 연결(ui-data.mjs가 먼저 만든다)
].map((p) => (p.startsWith(ROOT) ? p : join(ROOT, p)));

const say = (m) => console.log(`[course-data] ${m}`);
const mtime = (p) => (existsSync(p) ? statSync(p).mtimeMs : 0);

const force = process.argv.includes('--force');
const PLACES = join(ROOT, 'data', 'export', 'course', 'v1', 'places.json');
const DATES = join(ROOT, 'data', 'festivals', 'festival_dates_tourapi.csv');

// 축제 공식 기간·장소를 festivals.json에 채운다. 원천: TourAPI KorService2 detailIntro2
// (scripts/tourapi/09_collect_festival_intro.py가 받은 data/festivals/festival_dates_tourapi.csv).
// 그래프(ISS-01: 기간 미진술)와 RDF 매니페스트 입력(Python 파일·축제 CSV)은 건드리지 않고, 코스 화면용 출력에만 넣는다.
function applyOfficialDates() {
  if (!existsSync(DATES) || !existsSync(OUT)) return;
  const [head, ...lines] = readFileSync(DATES, 'utf8').replace(/^\uFEFF/, '').trim().split(/\r?\n/);
  const cols = head.split(',');
  const rows = new Map(lines.map((l) => {
    const r = Object.fromEntries(l.split(',').map((v, i) => [cols[i], v]));
    return [r.content_id, r];
  }));
  const doc = JSON.parse(readFileSync(OUT, 'utf8'));
  let n = 0;
  for (const f of doc.festivals) {
    const o = rows.get(f.content_id);
    if (!o?.start || !o?.end) continue;
    Object.assign(f, { start: o.start, end: o.end, venue: o.eventplace || f.venue,
      schedule_status: 'TOURAPI_DETAILINTRO2', schedule_retrieved: o.retrieved || '' });
    n += 1;
  }
  writeFileSync(OUT, JSON.stringify(doc));
  say(`축제 공식 기간 ${n}/${doc.festivals.length}곳 반영(TourAPI detailIntro2)`);
}
if (!force && existsSync(OUT) && existsSync(PLACES) && INPUTS.every((p) => mtime(p) <= Math.min(mtime(OUT), mtime(PLACES)))) process.exit(0);

const candidates = process.env.JDT_PYTHON
  ? [[process.env.JDT_PYTHON]]
  : process.platform === 'win32'
    ? [['py', '-3'], ['python'], ['python3']]
    : [['python3'], ['python']];
for (const [cmd, ...pre] of candidates) {
  const r = spawnSync(cmd, [...pre, '-I', '-X', 'utf8', SCRIPT, '--export'], { cwd: ROOT, stdio: 'inherit', shell: false });
  if (r.error) continue; // 이 이름의 Python이 없다 → 다음 후보
  if (r.status !== 0) {
    say(`추천 데이터 생성 실패(종료 코드 ${r.status}).`);
    process.exit(1);
  }
  applyOfficialDates();
  process.exit(0);
}
say('Python을 찾지 못해 코스 데이터를 만들지 못했다. JDT_PYTHON에 python.exe 경로를 넣고 다시 실행한다.');
process.exit(1);
