// Cuts the recordings of the sound engine into one small file (docs: ARCHITECTURE.md "Sound").
//
//   node scripts/sound-pack.mjs <dir with the originals> [--out <dir>]
//   node scripts/sound-pack.mjs [--out <dir>]      without the originals: with "internetArchive": false in data/sounds.json,
//                                                  takes the Internet Archive recordings out of the pack there is
//
// data/sounds.json says what is cut from where (its _doc explains the fields) and whether files from the Internet Archive may
// be used ("internetArchive"). sources.json, in the dir or next to it, lists each original: { file, title, author, licence,
// licence_url, page_url }: a file that is not listed is refused, as is a licence with NC or ND. The originals are not in the repo.
// Writes, with ffmpeg on the PATH (--out: into another folder instead, at the same relative paths):
//   public/audio/sounds.bin       the MP3s one after the other (mono; every browser decodes them, Safari included)
//   src/audio/pack.json           a version stamp and each sound's [offset, length] pairs (bundled with the engine)
//   public/licenses/sounds.json   title, author, licence and page of every original used (the settings panel's credits list)
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { SOUNDS } from '../src/audio/sounds.ts';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), args = process.argv.slice(2);
const o = args.indexOf('--out'), OUT = o >= 0 ? path.resolve(args.splice(o, 2)[1]) : ROOT, dir = args[0];
const { internetArchive, sounds: plan } = JSON.parse(fs.readFileSync(path.join(ROOT, 'data/sounds.json'), 'utf8'));
const write = (p, data) => { const f = path.join(OUT, p); fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, data); };
const fromArchive = (page) => /(^|\.|\/)archive\.org\b/i.test(page);
/** parts: the MP3s; sounds: name -> [offset, length] pairs; files: the credits */
function save(parts, sounds, files) {
  const bin = Buffer.concat(parts), alike = files.some((s) => /\bSA\b|share-?alike/i.test(s.licence));
  write('public/audio/sounds.bin', bin);
  write('src/audio/pack.json', JSON.stringify({ v: bin.length ? createHash('sha256').update(bin).digest('hex').slice(0, 10) : '', sounds }) + '\n');
  const note = `Recordings used in CMU Sim. All of them were edited: cut, mixed to mono, filtered, levelled, compressed, and pitched in the game. ${alike ? 'The edited versions of the share-alike recordings stay under that same licence. ' : ''}The other sounds are made in code.`;
  write('public/licenses/sounds.json', JSON.stringify({ note, files }, null, 1) + '\n');
  console.log(`${path.join(OUT, 'public/audio/sounds.bin')}: ${(bin.length / 1024).toFixed(0)} kB from ${files.length} originals`);
}

if (!dir) {
  if (internetArchive === true) { console.error('usage: node scripts/sound-pack.mjs <dir with the originals> [--out <dir>]'); process.exit(2); }
  const read = (p) => fs.readFileSync(path.join(ROOT, p)), old = JSON.parse(read('src/audio/pack.json')), bin = read('public/audio/sounds.bin');
  const files = JSON.parse(read('public/licenses/sounds.json')).files, out = files.filter((f) => fromArchive(f.page)).flatMap((f) => f.sounds);
  const parts = [], sounds = {};
  let size = 0;
  for (const [name, clips] of Object.entries(old.sounds)) if (!out.includes(name)) sounds[name] = clips.map(([from, len]) => { parts.push(bin.subarray(from, from + len)); size += len; return [size - len, len]; });
  console.log(`taken out: ${out.join(', ') || 'nothing'}`);
  save(parts, sounds, files.filter((f) => !fromArchive(f.page)));
  process.exit(0);
}
const listed = [path.join(dir, 'sources.json'), path.join(dir, '..', 'sources.json')].find((p) => fs.existsSync(p));
if (!listed) throw new Error(`no sources.json in or next to ${dir}`);
const sources = JSON.parse(fs.readFileSync(listed, 'utf8'));

const ffmpeg = (name, a, input) => {
  const r = spawnSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', ...a], { input, maxBuffer: 1 << 28 });
  if (r.error || r.status !== 0) throw new Error(`${name}: ${r.error ?? r.stderr}`);
  return r.stdout;
};
/** one stretch of an original, mono, filtered; speed also moves the pitch */
function decode(name, opt, at, len, rate, speed = 1) {
  const af = ['aformat=channel_layouts=mono', 'aresample=48000', ...(speed !== 1 ? [`asetrate=${Math.round(48000 * speed)}`, 'aresample=48000'] : []), `highpass=f=${opt.hp ?? 30}`, ...(opt.lp ? [`lowpass=f=${opt.lp}`, `lowpass=f=${opt.lp}`] : []), `atrim=duration=${len}`];
  const pcm = ffmpeg(name, ['-ss', String(at), '-t', String(len * speed), '-i', path.join(dir, opt.file), '-af', af.join(','), '-ar', String(rate), '-f', 'f32le', 'pipe:1']);
  const x = new Float32Array(pcm.buffer.slice(pcm.byteOffset, pcm.byteOffset + (pcm.length & ~3)));
  if (x.length < 0.97 * len * rate) throw new Error(`${name}: ${opt.file} ends before ${at} + ${len} s`);
  return x;
}
/** bring the level over every `s` seconds to the mean one, at most 4 times up or down */
function level(x, rate, s) {
  const w = Math.max(1, Math.floor(s * rate)), n = x.length, sum = new Float64Array(n + 1);
  for (let i = 0; i < n; i++) sum[i + 1] = sum[i] + x[i] * x[i];
  const all = Math.sqrt(sum[n] / n);
  return x.map((v, i) => { const a = Math.max(0, i - w), b = Math.min(n, i + w); return v * Math.min(4, Math.max(0.25, all / Math.sqrt((sum[b] - sum[a]) / (b - a) + 1e-12))); });
}

const parts = [], sounds = {}, used = new Map(), made = [];
let size = 0;
for (const [name, options] of Object.entries(plan)) {
  const def = SOUNDS[name];
  if (!def) throw new Error(`${name}: not in src/audio/sounds.ts`);
  const usable = options.map((opt) => {
    const src = sources.find((s) => path.basename(s.file) === opt.file);
    if (!src) throw new Error(`${name}: ${opt.file} is not in sources.json: no licence, no use`);
    if (!src.licence || /\b(nc|nd)\b|non-?commercial|no-?deriv/i.test(src.licence)) throw new Error(`${name}: ${opt.file}: "${src.licence}" does not allow this`);
    return { opt, src };
  }).find(({ src }) => internetArchive === true || !fromArchive(src.page_url));
  if (!usable) { made.push(name); continue; }
  const { opt, src } = usable;
  used.set(opt.file, { src, sounds: [...(used.get(opt.file)?.sounds ?? []), name] });
  // (24 kHz and down use MPEG-2 frames, which are good at low bit rates)
  const rate = [48000, 44100, 32000, 24000, 22050, 16000].find((r) => r <= def.rate) ?? 16000, kbps = opt.kbps ?? (rate >= 32000 ? 56 : rate >= 24000 ? 40 : 24);
  sounds[name] = opt.cuts.map(([at, len]) => {
    let x = decode(name, opt, at, len, rate);
    for (const [from, speed] of opt.layers ?? []) { const y = decode(name, opt, from, len, rate, speed); for (let i = 0; i < x.length; i++) x[i] += y[i] ?? 0; }
    if (opt.flat) x = level(x, rate, opt.flat / 2);
    const [fi, fo] = def.loop ? [0, 0] : (opt.fade ?? [0.002, 0.04]);
    let top = 0;
    for (let i = 0; i < x.length; i++) { x[i] *= Math.min(1, fi ? i / (fi * rate) : 1, fo ? (x.length - 1 - i) / (fo * rate) : 1); top = Math.max(top, Math.abs(x[i])); }
    if (!(top > 0.0005)) throw new Error(`${name}: ${opt.file} at ${at} is silent`);
    // -3 dB peak: the encoder then spends its bits well, and nothing clips (the engine sets the level)
    for (let i = 0; i < x.length; i++) x[i] *= 0.7 / top;
    const mp3 = ffmpeg(name, ['-f', 'f32le', '-ar', String(rate), '-ac', '1', '-i', 'pipe:0', '-c:a', 'libmp3lame', '-b:a', `${kbps}k`, '-map_metadata', '-1', '-id3v2_version', '0', '-f', 'mp3', 'pipe:1'], Buffer.from(x.buffer));
    const span = [size, mp3.length];
    parts.push(mp3); size += mp3.length;
    return span;
  });
  console.log(`${name.padEnd(14)} ${opt.file.padEnd(30)} ${String(opt.cuts.length).padStart(2)} x ${(opt.cuts.reduce((s, c) => s + c[1], 0) / opt.cuts.length).toFixed(2)} s  ${(sounds[name].reduce((s, p) => s + p[1], 0) / 1024).toFixed(1)} kB  ${src.licence}${fromArchive(src.page_url) ? '  [Internet Archive]' : ''}`);
}
console.log(`\nInternet Archive files: ${internetArchive === true ? 'used' : 'dropped'}; without a recording: ${made.join(', ') || 'none'}`);
save(parts, sounds, [...used.values()].map(({ src: s, sounds: n }) => ({ title: s.title, author: s.author.replace(/^NPS\b/, 'National Park Service'), licence: s.licence, licenceUrl: s.licence_url, page: s.page_url, sounds: n })));
