import fs from 'node:fs';
import path from 'node:path';
import { describe, expect, it } from 'vitest';

function collectFiles(dir: string, acc: string[] = []): string[] {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      collectFiles(full, acc);
    } else if (/\.(ts|tsx|css|html)$/.test(entry.name)) {
      acc.push(full);
    }
  }
  return acc;
}

const EMOJI_REGEX = /[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}]/u;
const EXTERNAL_URL_REGEX = /https?:\/\/[^\s"'`<>)]+/i;

describe('Static asset and link scan', () => {
  it('contains no emoji characters or external http(s) URLs in src/ and index.html', () => {
    const srcRoot = path.resolve(process.cwd(), 'src');
    const indexHtml = path.resolve(process.cwd(), 'index.html');
    const targets = [...collectFiles(srcRoot), indexHtml];

    for (const file of targets) {
      const content = fs.readFileSync(file, 'utf8');
      expect(content, `Emoji found in ${file}`).not.toMatch(EMOJI_REGEX);
      expect(content, `External URL found in ${file}`).not.toMatch(EXTERNAL_URL_REGEX);
    }
  });
});
