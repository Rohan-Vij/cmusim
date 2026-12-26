// node --test src/audio/tests/pack.test.mjs     (Node >= 23)
// The committed recordings: the index fits the file, every clip is an MP3, sizes, credits, and the Internet Archive rule.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import fs from 'node:fs';
import { test } from 'node:test';
import { SOUNDS } from '../sounds.ts';

const at = (p) => new URL(`../../../${p}`, import.meta.url), json = (p) => JSON.parse(fs.readFileSync(at(p), 'utf8'));
const bin = fs.readFileSync(at('public/audio/sounds.bin')), pack = json('src/audio/pack.json'), plan = json('data/sounds.json'), credits = json('public/licenses/sounds.json');

test('the index covers the file, clip after clip', () => {
  assert.equal(pack.v, createHash('sha256').update(bin).digest('hex').slice(0, 10), 'the version stamp is the content');
  let end = 0;
  for (const [name, clips] of Object.entries(pack.sounds)) {
    assert.ok(name in SOUNDS, name);
    if (SOUNDS[name].loop) assert.equal(clips.length, 1, `${name}: a loop has one take`);
    for (const [from, len] of clips) { assert.equal(from, end, name); assert.ok(bin[from] === 0xff && (bin[from + 1] & 0xe0) === 0xe0, `${name}: starts with an MP3 frame`); end = from + len; }
  }
  assert.equal(end, bin.length);
  assert.ok(bin.length < 2.1e6, `${bin.length} bytes`);
});

test('every original has its credit, and Internet Archive files are only there when the setting says so', () => {
  assert.ok(credits.files.length >= 10);
  for (const c of credits.files) { assert.ok(c.title && c.author && c.licence, JSON.stringify(c)); assert.match(c.page, /^https:\/\//); }
  const archive = credits.files.filter((c) => /archive\.org/.test(c.page));
  if (plan.internetArchive !== true) assert.deepEqual(archive, []);
});

test('without a recording there is synthesis, or it is known to be silent', () => {
  const silent = Object.keys(SOUNDS).filter((n) => SOUNDS[n].real && !pack.sounds[n]);
  for (const n of silent) assert.ok(['dove', 'pigeon'].includes(n), `${n} would be silent`);
});
