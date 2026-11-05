// 브라우저 시험 결과(test-results/e2e.json)를 logs/ui_v0/e2e_results.csv로 요약한다. 사용: npm run e2e:summary
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const src = fileURLToPath(new URL('../../test-results/e2e.json', import.meta.url));
const outDir = fileURLToPath(new URL('../../../logs/ui_v0/', import.meta.url));
const report = JSON.parse(readFileSync(src, 'utf-8'));
const rows = [];
const walk = (suite, path) => {
  for (const spec of suite.specs ?? []) {
    for (const t of spec.tests ?? []) {
      const last = t.results?.[t.results.length - 1] ?? {};
      const notes = (t.annotations ?? []).map((a) => `${a.type}: ${a.description}`).join(' | ');
      rows.push([spec.file, [...path, spec.title].join(' › '), t.status, last.status ?? '', notes]);
    }
  }
  for (const s of suite.suites ?? []) walk(s, s.title && !s.title.endsWith('.ts') ? [...path, s.title] : path);
};
for (const s of report.suites) walk(s, []);
const esc = (v) => (/[",\n]/.test(String(v)) ? `"${String(v).replace(/"/g, '""')}"` : String(v));
const st = report.stats ?? {};
const channel = process.env.JDT_E2E_CHANNEL ?? 'msedge'; // playwright.config.ts와 같은 규칙
const when = (report.stats?.startTime ?? '').slice(0, 10);
const head = `# ${when} · 브라우저 channel ${channel} · 통과 ${st.expected ?? 0} · 실패 ${st.unexpected ?? 0} · 불안정 ${st.flaky ?? 0} · 건너뜀 ${st.skipped ?? 0}`;
mkdirSync(outDir, { recursive: true });
writeFileSync(
  `${outDir}e2e_results.csv`,
  '﻿' + [head, 'file,test,outcome,status,notes', ...rows.map((r) => r.map(esc).join(','))].join('\n') + '\n',
  'utf-8',
);
console.log(`${rows.length}건 → logs/ui_v0/e2e_results.csv (${head})`);
