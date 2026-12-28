#!/usr/bin/env node
// Checks the blog-review-rounds skill before use: valid frontmatter, required references, and stand harness.
// Zero dependencies, adapted from aa-blinov/product-review-rounds/scripts/validate.mjs.

import fs from 'node:fs';
import path from 'node:path';

const skillRoot = path.resolve(import.meta.dirname, '..');
const repoRoot = path.resolve(skillRoot, '..', '..', '..');
const problems = [];

const read = (base, relative) => {
  const full = path.join(base, relative);
  if (!fs.existsSync(full)) {
    problems.push(`${relative} is missing`);
    return '';
  }
  return fs.readFileSync(full, 'utf8');
};

const skill = read(skillRoot, 'SKILL.md');

const match = skill.match(/^---\n([\s\S]*?)\n---\n/);
if (!match) {
  problems.push('SKILL.md has no frontmatter');
} else {
  const front = match[1];
  const name = front.match(/^name:\s*(.+)$/m)?.[1]?.trim() ?? '';
  if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(name)) {
    problems.push(`name «${name}» is not a slug`);
  }
  if (name !== path.basename(skillRoot)) {
    problems.push(`name «${name}» does not match the directory «${path.basename(skillRoot)}»`);
  }

  const description = (front.match(/^description:\s*\|?\n?([\s\S]*?)(?=^\w+:|\Z)/m)?.[1] ?? '')
    .split('\n')
    .map((line) => line.trim())
    .join(' ')
    .trim();
  if (description.length < 40) problems.push('description is too short to route on');
  if (description.length > 1024) problems.push(`description is ${description.length} characters, the limit is 1024`);
  if (!/load when|use when|use this/i.test(description)) {
    problems.push('description does not say when to load the skill');
  }
}

for (const relative of [
  'references/personas.md',
  'references/stand-spec.md',
  'references/report-template.md',
]) {
  const body = read(skillRoot, relative);
  if (body && body.trim().length < 200) {
    problems.push(`${relative} is too short to be a reference`);
  }
  if (!skill.includes(path.basename(relative))) {
    problems.push(`SKILL.md does not mention ${relative}`);
  }
}

const standPath = path.join(repoRoot, 'scripts', 'review-stand.py');
if (!fs.existsSync(standPath)) {
  problems.push('scripts/review-stand.py is missing in repo root');
}

if (problems.length) {
  console.error('blog-review-rounds check failed:\n' + problems.map((p) => `  - ${p}`).join('\n'));
  process.exit(1);
}
console.log('blog-review-rounds check passed: frontmatter, references, and scripts/review-stand.py.');
