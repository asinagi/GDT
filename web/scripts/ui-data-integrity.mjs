import { createHash } from 'node:crypto';
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';

const digest = (data) => createHash('sha256').update(data).digest('hex');

// build.json contains the build time; the generator excludes it and meta.json
// from output_digest. Check every other file so a missing detail cannot pass.
export function datasetIntact(directory) {
  try {
    const meta = JSON.parse(readFileSync(join(directory, 'meta.json'), 'utf8'));
    if (!existsSync(join(directory, 'build.json'))) return false;
    const files = [];
    function walk(relative = '') {
      for (const entry of readdirSync(join(directory, relative), { withFileTypes: true })) {
        const name = relative ? `${relative}/${entry.name}` : entry.name;
        if (entry.isDirectory()) walk(name);
        else if (entry.isFile() && name !== 'meta.json' && name !== 'build.json') files.push(name);
      }
    }
    walk();
    if (files.length + 1 !== meta.output_files) return false;
    const hashes = files.sort().map((name) => `${name}\t${digest(readFileSync(join(directory, name)))}`);
    return digest(hashes.join('\n')) === meta.output_digest;
  } catch {
    return false;
  }
}
