// 화면 데이터(data/export/ui/v0/{full,sample})를 준비한다. 화면 데이터는 Git에 넣지 않으므로 클론마다 만든다.
//
//   node scripts/ui-data.mjs           없거나 오래됐을 때만 만든다(npm run dev·build·test 앞에서 자동 실행)
//   node scripts/ui-data.mjs --force   항상 다시 만든다(npm run data)
//   node scripts/ui-data.mjs --check   확인만 한다. 없거나 오래됐으면 종료 코드 1(npm run data:check)
//
// "오래됐다"는 생성기 코드(scripts/ui, scripts/contract)나 meta.json에 적힌 입력 파일이 지난 생성 뒤에 바뀌었다는 뜻이다.
// 줄바꿈(CRLF/LF)을 맞춘 뒤 비교하므로 Git 줄바꿈 설정이 달라도 결과가 같다.
// 생성 기록은 web/node_modules/.cache/jdt-ui-data.json에 둔다(공개 폴더 밖).
// Python은 JDT_PYTHON(실행 파일 경로) → Windows: py -3, python, python3 / 그 밖: python3, python 순서로 찾는다.
// 생성기는 표준 라이브러리만 쓰므로 가상환경이나 pip 설치가 필요 없다.
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { datasetIntact } from './ui-data-integrity.mjs';

const ROOT = fileURLToPath(new URL('../../', import.meta.url));
const OUT = join(ROOT, 'data', 'export', 'ui', 'v0');
const STAMP = fileURLToPath(new URL('../node_modules/.cache/jdt-ui-data.json', import.meta.url));
const GENERATOR = 'scripts/ui/build_ui_data.py';
const GENERATOR_SOURCES = [GENERATOR, 'scripts/ui/mapped_formats.py', 'scripts/jsonld/graph_data.py', 'scripts/contract/contract_data.py', 'scripts/contract/jdt_contract.py'];
const DATASETS = ['full', 'sample'];
const REQUIRED = ['meta.json', 'places-index.json', 'home.json'];
const PY_MIN = [3, 10];

const mode = process.argv.includes('--force') ? 'force' : process.argv.includes('--check') ? 'check' : 'ensure';
const say = (msg) => console.log(`[ui-data] ${msg}`);
const fail = (msg) => {
  console.error(`[ui-data] ${msg}`);
  process.exit(1);
};

function sha256Lf(rel) {
  const p = join(ROOT, rel);
  if (!existsSync(p)) return 'MISSING';
  if (rel.endsWith('.xlsx')) return createHash('sha256').update(readFileSync(p)).digest('hex');
  const text = readFileSync(p).toString('latin1').replaceAll('\r\n', '\n');
  return createHash('sha256').update(Buffer.from(text, 'latin1')).digest('hex');
}

function present() {
  return DATASETS.every((ds) => REQUIRED.every((f) => existsSync(join(OUT, ds, f))));
}

/** 생성기 코드와 meta.json에 적힌 입력 파일 전부의 지문. */
function fingerprint() {
  const paths = new Set(GENERATOR_SOURCES);
  for (const ds of DATASETS) {
    const meta = JSON.parse(readFileSync(join(OUT, ds, 'meta.json'), 'utf-8'));
    for (const input of meta.inputs ?? []) paths.add(input.path);
  }
  const h = createHash('sha256').update('jdt-ui-data-stamp/1\n');
  for (const rel of [...paths].sort()) h.update(`${rel}\t${sha256Lf(rel)}\n`);
  return h.digest('hex');
}

function readStamp() {
  try {
    return JSON.parse(readFileSync(STAMP, 'utf-8'));
  } catch {
    return null;
  }
}

function findPython() {
  const candidates = process.env.JDT_PYTHON
    ? [[process.env.JDT_PYTHON]]
    : process.platform === 'win32'
      ? [['py', '-3'], ['python'], ['python3']]
      : [['python3'], ['python']];
  const tried = [];
  for (const [cmd, ...pre] of candidates) {
    const r = spawnSync(cmd, [...pre, '-I', '-c', 'import sys; print("%d.%d" % sys.version_info[:2])'], {
      encoding: 'utf-8',
      windowsHide: true,
    });
    const m = r.status === 0 ? /^(\d+)\.(\d+)/.exec((r.stdout ?? '').trim()) : null;
    if (!m) {
      tried.push(`${[cmd, ...pre].join(' ')}: 없음`);
      continue;
    }
    const ver = [Number(m[1]), Number(m[2])];
    if (ver[0] === PY_MIN[0] && ver[1] >= PY_MIN[1]) return { cmd, pre, version: `${ver[0]}.${ver[1]}` };
    tried.push(`${[cmd, ...pre].join(' ')}: Python ${ver.join('.')}(너무 낮음)`);
  }
  return { tried };
}

function checkNode() {
  // react-router 8은 Node 22.22 이상, vitest 5는 22.12+·24·26 이상을 요구한다(package.json engines).
  const [major, minor] = process.versions.node.split('.').map(Number);
  const ok = (major === 22 && minor >= 22) || major === 24 || major >= 26;
  if (!ok) say(`경고: Node ${process.versions.node}는 확인한 범위가 아니다. Node 24 LTS(또는 22.22 이상, 26 이상)를 쓴다.`);
}

checkNode();

let reason;
if (mode === 'force') reason = '다시 만들기(--force)';
else if (!present()) reason = '화면 데이터가 없다';
else {
  const stamp = readStamp();
  if (DATASETS.every((ds) => datasetIntact(join(OUT, ds))) && stamp?.fingerprint === fingerprint()) {
    say(`화면 데이터가 최신이다(${stamp.generated_at}에 생성).`);
    process.exit(0);
  }
  reason = stamp ? '입력·생성기가 바뀌었거나 화면 데이터가 누락·손상됐다' : '이 클론에서 이 스크립트로 만든 기록이 없다';
}

if (mode === 'check') fail(`${reason}. web 폴더에서 npm run data 를 실행한다.`);

const py = findPython();
if (!py.cmd) {
  fail(
    [
      `화면 데이터를 만들 Python 3.${PY_MIN[1]} 이상을 찾지 못했다(${reason}).`,
      ...py.tried.map((t) => `  - ${t}`),
      '  Python 3.12를 설치한다(https://www.python.org/downloads/, 설치 화면에서 "py launcher" 포함).',
      '  이미 설치했다면 JDT_PYTHON 환경 변수에 python.exe 경로를 넣고 다시 실행한다.',
    ].join('\n'),
  );
}

say(`${reason} → Python ${py.version}(${[py.cmd, ...py.pre].join(' ')})로 ${GENERATOR} 실행(약 10초)`);
const run = spawnSync(py.cmd, [...py.pre, '-I', '-X', 'utf8', join(ROOT, GENERATOR)], {
  cwd: ROOT,
  stdio: 'inherit',
  windowsHide: true,
});
if (run.status !== 0) fail(`화면 데이터 생성 실패(종료 코드 ${run.status ?? run.signal}). 위 오류를 확인한다.`);
if (!present()) fail(`생성기는 끝났지만 ${OUT}에 필요한 파일이 없다.`);
if (!DATASETS.every((ds) => datasetIntact(join(OUT, ds)))) fail('생성된 화면 데이터의 파일 수·해시가 맞지 않는다.');

mkdirSync(dirname(STAMP), { recursive: true });
writeFileSync(
  STAMP,
  `${JSON.stringify({ fingerprint: fingerprint(), generated_at: new Date().toISOString(), python: py.version }, null, 2)}\n`,
);
say('화면 데이터 준비 완료.');
