import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdtempSync, mkdirSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { datasetIntact } from '../../scripts/ui-data-integrity.mjs';

const sha = (data) => createHash('sha256').update(data).digest('hex');

test('detect missing, damaged and extra JSON even when the top-level files remain', (t) => {
  const dir = mkdtempSync(join(tmpdir(), 'jdt-ui-integrity-'));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  mkdirSync(join(dir, 'places'));
  const files = { 'home.json': '{}', 'places/P-example.json': '{"name":"군산"}' };
  for (const [name, data] of Object.entries(files)) writeFileSync(join(dir, name), data);
  const hashes = Object.keys(files).sort().map((name) => `${name}\t${sha(files[name])}`);
  const meta = JSON.stringify({ output_files: 3, output_digest: sha(hashes.join('\n')) });
  writeFileSync(join(dir, 'meta.json'), meta);
  writeFileSync(join(dir, 'build.json'), '{}');
  assert.equal(datasetIntact(dir), true);
  rmSync(join(dir, 'places/P-example.json'));
  assert.equal(datasetIntact(dir), false);
  writeFileSync(join(dir, 'places/P-example.json'), '{"name":"changed"}');
  assert.equal(datasetIntact(dir), false);
  writeFileSync(join(dir, 'places/P-example.json'), files['places/P-example.json']);
  writeFileSync(join(dir, 'extra.json'), '{}');
  assert.equal(datasetIntact(dir), false);
  rmSync(join(dir, 'extra.json'));
  writeFileSync(join(dir, 'meta.json'), '{broken');
  assert.equal(datasetIntact(dir), false);
  writeFileSync(join(dir, 'meta.json'), meta);
  rmSync(join(dir, 'build.json'));
  assert.equal(datasetIntact(dir), false);
});
