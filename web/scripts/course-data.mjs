// 코스 추천 정적 데이터(data/export/course/v1/places.json)를 준비한다. predev·prebuild·pretest에서 ui-data.mjs 다음에 실행된다.
// 입력(원천 CSV·추천 스크립트)이 출력보다 새것이거나 출력이 없으면 Python으로 다시 만든다. --force는 항상 만든다.
// Python 찾는 순서는 ui-data.mjs와 같다: JDT_PYTHON → Windows: py -3, python, python3 / 그 밖: python3, python.
import { spawnSync } from 'node:child_process';
import { existsSync, statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const OUT = join(ROOT, 'data', 'export', 'course', 'v1', 'festivals.json'); // places.json과 함께 쓰인다(마지막에 써지는 파일)
const SCRIPT = join(ROOT, 'scripts', 'course', 'recommender.py');
const INPUTS = [
  SCRIPT,
  'data/clean/tour_spots.csv',
  'data/clean/accessibility.csv',
  'data/clean/pet_tour.csv',
  'data/clean/parking.csv',
  'data/disabled_restaurant_gunsan.csv',
  'data/festivals/gunsan_festivals.csv',
  'data/export/ui/v0/full/places-index.json', // 장소 찾기 화면 id 연결(ui-data.mjs가 먼저 만든다)
].map((p) => (p.startsWith(ROOT) ? p : join(ROOT, p)));

const say = (m) => console.log(`[course-data] ${m}`);
const mtime = (p) => (existsSync(p) ? statSync(p).mtimeMs : 0);

const force = process.argv.includes('--force');
const PLACES = join(ROOT, 'data', 'export', 'course', 'v1', 'places.json');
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
  process.exit(0);
}
say('Python을 찾지 못해 코스 데이터를 만들지 못했다. JDT_PYTHON에 python.exe 경로를 넣고 다시 실행한다.');
process.exit(1);
