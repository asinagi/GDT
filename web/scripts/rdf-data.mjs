// Ensure the shared workbook RDF graph before either UI or course projection.
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { readFileSync, existsSync, mkdirSync, copyFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = fileURLToPath(new URL('../../', import.meta.url));
const manifest = join(ROOT, 'data/jsonld/manifest.json');
const sha = (p) => createHash('sha256').update(readFileSync(p)).digest('hex');
let current = false;
try {
  const m = JSON.parse(readFileSync(manifest, 'utf8'));
  current = m.schema === 'gdt-mapping-rdf-v1' && [...m.inputs, ...m.outputs].every(
    (f) => existsSync(join(ROOT, f.path)) && sha(join(ROOT, f.path)) === f.sha256,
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
