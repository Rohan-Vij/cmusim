// Cuts the recordings of the sound engine into one small file (docs: ARCHITECTURE.md "Sound").
//
//   node scripts/sound-pack.mjs <dir with the originals and sources.json>
//
// data/sounds.json says what is cut from where: { "<sound of src/audio/sounds.ts>": [{ "file", "at": s, "len": s, "hp"?: Hz, "lp"?: Hz,
// "kbps"?, "af"?: more ffmpeg filters }, ...one per variation] }. sources.json lists each original: { file, title, author, licence, page }.
// The originals are not in the repo. Writes, with ffmpeg on the PATH:
//   public/audio/sounds.bin       the MP3s one after the other (mono; every browser decodes them, Safari included)
//   src/audio/pack.json           a version stamp and each sound's [offset, length] pairs (bundled with the engine)
//   public/licenses/sounds.json   title, author, licence and page of every original used (the settings panel's credits list)
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { SOUNDS } from '../src/audio/sounds.ts';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), at = (p) => path.join(ROOT, p);
const dir = process.argv[2];
if (!dir) { console.error('usage: node scripts/sound-pack.mjs <dir>'); process.exit(2); }
const plan = JSON.parse(fs.readFileSync(at('data/sounds.json'), 'utf8'));
const listed = [path.join(dir, 'sources.json'), path.join(dir, '..', 'sources.json')].find((p) => fs.existsSync(p));
const raw = JSON.parse(fs.readFileSync(listed, 'utf8')), sources = Array.isArray(raw) ? raw : raw.files ?? raw.sources;
const parts = [], sounds = {}, used = new Map();
let size = 0;
for (const [name, cuts] of Object.entries(plan)) {
  if (name.startsWith('_')) continue;
  const def = SOUNDS[name];
  if (!def) throw new Error(`${name}: not in src/audio/sounds.ts`);
  sounds[name] = cuts.map((c) => {
    const src = sources.find((s) => path.basename(s.file) === c.file);
    if (!src) throw new Error(`${name}: ${c.file} is not in sources.json: no licence, no use`);
    if (/\b(nc|nd|noncommercial|noderiv)/i.test(src.licence ?? src.license ?? '')) throw new Error(`${name}: ${c.file}: ${src.licence} does not allow this`);
    used.set(c.file, src);
    // (24 kHz and down use MPEG-2 frames, which are good at low bit rates)
    const rate = [48000, 44100, 32000, 24000, 22050, 16000].find((r) => r <= def.rate) ?? 16000;
    const af = [`highpass=f=${c.hp ?? 30}`, ...(c.lp ? [`lowpass=f=${c.lp}`] : []), ...(c.af ? [c.af] : []), ...(def.loop ? [] : [`afade=t=out:st=${Math.max(0, c.len - 0.04)}:d=0.04`])].join(',');
    const run = (args, input) => {
      const r = spawnSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', ...args], { input, maxBuffer: 1 << 28 });
      if (r.status !== 0) throw new Error(`${name}: ${r.stderr}`);
      return r.stdout;
    };
    const pcm = run(['-ss', String(c.at), '-t', String(c.len), '-i', path.join(dir, c.file), '-af', af, '-ac', '1', '-ar', String(rate), '-f', 'f32le', 'pipe:1']);
    const x = new Float32Array(pcm.buffer.slice(pcm.byteOffset, pcm.byteOffset + (pcm.length & ~3)));
    let top = 0;
    for (const v of x) top = Math.max(top, Math.abs(v));
    if (!(top > 0.0005)) throw new Error(`${name}: ${c.file} at ${c.at} is silent`);
    // -3 dB peak: the encoder then spends its bits well, and nothing clips (the engine sets the level)
    for (let i = 0; i < x.length; i++) x[i] *= 0.7 / top;
    const mp3 = run(['-f', 'f32le', '-ar', String(rate), '-ac', '1', '-i', 'pipe:0', '-c:a', 'libmp3lame', '-b:a', `${c.kbps ?? (rate >= 32000 ? 56 : rate >= 24000 ? 40 : 24)}k`, '-map_metadata', '-1', '-id3v2_version', '0', '-f', 'mp3', 'pipe:1'], Buffer.from(x.buffer));
    const span = [size, mp3.length];
    parts.push(mp3); size += mp3.length;
    return span;
  });
  console.log(`${name.padEnd(14)} ${cuts.length} x ${(cuts.reduce((s, c) => s + c.len, 0) / cuts.length).toFixed(2)} s  ${(sounds[name].reduce((s, p) => s + p[1], 0) / 1024).toFixed(1)} kB`);
}
const bin = Buffer.concat(parts);
fs.mkdirSync(at('public/audio'), { recursive: true });
fs.writeFileSync(at('public/audio/sounds.bin'), bin);
fs.writeFileSync(at('src/audio/pack.json'), JSON.stringify({ v: bin.length ? createHash('sha256').update(bin).digest('hex').slice(0, 10) : '', sounds }) + '\n');
const credits = [...used.values()].map((s) => ({ title: s.title ?? s.item ?? path.basename(s.file), author: s.author, licence: s.licence ?? s.license, licenceUrl: s.licenceUrl ?? s.licence_url, page: s.page ?? s.url }));
fs.writeFileSync(at('public/licenses/sounds.json'), JSON.stringify({ note: 'Recordings used in CMU Sim. All of them were edited: cut, mixed to mono, filtered, levelled, compressed, and pitched in the game. The edited versions of CC BY-SA recordings stay under that same licence. The other sounds are made in code.', files: credits }, null, 1) + '\n');
console.log(`public/audio/sounds.bin: ${(bin.length / 1024).toFixed(0)} kB, ${credits.length} originals`);
