// Ensure the shared workbook RDF graph before either UI or course projection.
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { readFileSync, existsSync, mkdirSync, copyFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = fileURLToPath(new URL('../../', import.meta.url));
const manifest = join(ROOT, 'data/jsonld/manifest.json');
const sha = (p) => createHash('sha256').update(readFileSync(p)).digest('hex');
// Windows에서 core.autocrlf=true로 받으면 텍스트 파일이 CRLF가 되어 지문이 달라진다.
// 기록(LF 기준)과 같은지 볼 때는 CRLF→LF로 바꾼 지문도 함께 본다(바이너리는 원래 지문으로 맞는다).
const shaLf = (p) => createHash('sha256')
  .update(Buffer.from(readFileSync(p).toString('latin1').replaceAll('\r\n', '\n'), 'latin1')).digest('hex');
const sameFile = (p, expected) => sha(p) === expected || shaLf(p) === expected;
let current = false;
try {
  const m = JSON.parse(readFileSync(manifest, 'utf8'));
  current = m.schema === 'gdt-mapping-rdf-v1' && [...m.inputs, ...m.outputs].every(
    (f) => existsSync(join(ROOT, f.path)) && sameFile(join(ROOT, f.path), f.sha256),
  );
} catch { /* Missing or stale graph is built below. */ }
if (!current) {
  const candidates = process.env.JDT_PYTHON ? [[process.env.JDT_PYTHON]] : process.platform === 'win32'
    ? [['py', '-3.12'], ['py', '-3'], ['python'], ['python3']] : [['python3'], ['python']];
  let built = false;
  for (const [cmd, ...pre] of candidates) {
    const probe = spawnSync(cmd, [...pre, '-I', '-c', 'import rdflib, openpyxl, lxml'], { windowsHide: true });
    if (probe.status !== 0) continue;
    const r = spawnSync(cmd, [...pre, '-I', '-X', 'utf8', join(ROOT, 'scripts/jsonld/build_jsonld.py')],
      { cwd: ROOT, stdio: 'inherit', windowsHide: true });
    if (r.status !== 0) process.exit(r.status || 1);
    built = true;
    break;
  }
  if (!built) throw new Error('RDF 생성용 Python 의존성이 없습니다. py -3.12 -m pip install -r requirements.txt');
}
// Static hosting uses generated copies with exactly the same bytes as the canonical file.
const out = join(ROOT, 'data/export/graph');
mkdirSync(out, { recursive: true });
for (const [src, dest] of [['data/entities.json', 'gdt.jsonld'], ['data/rdf/gdt.ttl', 'gdt.ttl'], ['data/jsonld/manifest.json', 'manifest.json']]) {
  const target = join(out, dest);
  if (!existsSync(target) || sha(join(ROOT, src)) !== sha(target)) copyFileSync(join(ROOT, src), target);
}
console.log('[rdf-data] 매핑어휘표 RDF/JSON-LD 준비 완료: data/entities.json');
