// node --test src/audio/tests/pack.test.mjs     (Node >= 23)
// The committed recordings: the index fits the file, every clip is an MP3, sizes, credits, and the Internet Archive rule.
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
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

test('no share-alike, NC or ND recordings; CC BY ones name their author and link the licence', () => {
  for (const c of credits.files) {
    assert.doesNotMatch(c.licence, /\b(SA|NC|ND)\b|share-?alike/i, c.title);
    assert.doesNotMatch(c.licenceUrl ?? '', /by-(sa|nc|nd)/i, c.title);
    if (/^CC BY/i.test(c.licence)) assert.match(c.licenceUrl, /^https:\/\/creativecommons\.org\/licenses\/by\//, c.title);
    for (const n of c.sounds) assert.ok(pack.sounds[n], n);
  }
  assert.deepEqual(credits.files.flatMap((c) => c.sounds).sort(), Object.keys(pack.sounds).sort(), 'every recorded sound has a credit');
});

test('without a recording there is synthesis, or it is known to be silent', () => {
  const silent = Object.keys(SOUNDS).filter((n) => SOUNDS[n].real && !pack.sounds[n]);
  for (const n of silent) assert.ok(['dove', 'pigeon'].includes(n), `${n} would be silent`);
});

test('the switch takes every Internet Archive recording out, without the originals', () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'sound-pack-')), root = path.join(tmp, 'repo');
  try {
    for (const f of ['scripts/sound-pack.mjs', 'src/audio/sounds.ts', 'src/audio/pack.json', 'public/audio/sounds.bin', 'public/licenses/sounds.json']) { fs.mkdirSync(path.dirname(path.join(root, f)), { recursive: true }); fs.copyFileSync(at(f), path.join(root, f)); }
    fs.mkdirSync(path.join(root, 'data')); fs.writeFileSync(path.join(root, 'data/sounds.json'), JSON.stringify({ ...plan, internetArchive: false }));
    const r = spawnSync(process.execPath, [path.join(root, 'scripts/sound-pack.mjs')], { encoding: 'utf8' });
    assert.equal(r.status, 0, r.stderr);
    const read = (p) => JSON.parse(fs.readFileSync(path.join(root, p), 'utf8')), left = read('src/audio/pack.json').sounds, b = fs.readFileSync(path.join(root, 'public/audio/sounds.bin'));
    const gone = credits.files.filter((c) => /archive\.org/.test(c.page)).flatMap((c) => c.sounds);
    assert.deepEqual(Object.keys(left).sort(), Object.keys(pack.sounds).filter((n) => !gone.includes(n)).sort());
    assert.ok(!/archive\.org/.test(fs.readFileSync(path.join(root, 'public/licenses/sounds.json'), 'utf8')));
    for (const [n, clips] of Object.entries(left)) clips.forEach(([from, len], k) => assert.ok(b.subarray(from, from + len).equals(bin.subarray(pack.sounds[n][k][0], pack.sounds[n][k][0] + len)), n));
    for (const n of gone) assert.ok(!SOUNDS[n].real || n === 'pigeon', `${n} would be silent`);
  } finally { fs.rmSync(tmp, { recursive: true, force: true }); }
});
