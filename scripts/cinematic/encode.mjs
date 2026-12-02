// Encode a captured frame folder (scripts/cinematic/capture.mjs) with ffmpeg:
//   <name>.master.mp4   H.264 High, CRF 14, preset slow, BT.709, yuv420p: the archive / upload master
//   <name>.web.mp4      H.264 High, CRF 23 capped at 6 Mbit/s, ≤ 1080 px on the short side, +faststart: for the site
//   <name>.webm         VP9 (with --webm), for browsers that prefer it
//   <name>.share.mp4    with --share <MB>: H.264 High, two passes at the bitrate that fits under <MB> megabytes,
//                       ≤ 1080 px on the short side, yuv420p, +faststart: to send by mail or chat
//
//   --audio <file>      music under every output: AAC 192 kbit/s stereo (Opus in the webm), from --audio-from <s> for
//                       exactly the video's length, with --audio-fade-in / --audio-fade-out <s> (default 0.1 / 0.8);
//                       the share copy's video bitrate leaves room for it
//
//   node scripts/cinematic/encode.mjs <frames dir> [--name cmusim-launch] [--out <dir>] [--fps 30] [--webm] [--share 25]
//        [--audio song.mp3 --audio-from 130]
//
// ffmpeg: $FFMPEG, else `ffmpeg` on PATH, else the ffmpeg-static package if it is installed. Not found →
// install it (winget install Gyan.FFmpeg, or choco install ffmpeg), or add ffmpeg-static as a devDependency.
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const args = process.argv.slice(2);
const opt = (n, d) => { const i = args.indexOf(`--${n}`); return i >= 0 && i + 1 < args.length ? args[i + 1] : d; };
const valued = new Set(['--name', '--out', '--fps', '--share', '--audio', '--audio-from', '--audio-fade-in', '--audio-fade-out']);
const dir = path.resolve(args.find((a, i) => !a.startsWith('--') && !valued.has(args[i - 1])) ?? '.');

export function findFfmpeg() {
  const tries = [process.env.FFMPEG, 'ffmpeg'];
  try { tries.push(createRequire(import.meta.url)('ffmpeg-static')); } catch { /* not installed */ }
  for (const bin of tries.filter(Boolean)) {
    const r = spawnSync(bin, ['-hide_banner', '-version'], { encoding: 'utf8' });
    if (r.status === 0) return { bin, version: r.stdout.split('\n')[0], x264: /--enable-libx264/.test(r.stdout), vp9: /--enable-libvpx/.test(r.stdout) };
  }
  return null;
}

const ff = findFfmpeg();
if (!ff) {
  console.log('ffmpeg not found. Install it with `winget install Gyan.FFmpeg` (or `choco install ffmpeg`), or set FFMPEG=<path>,\n' +
    'or (with the user\'s OK) `npm i -D ffmpeg-static` for a portable binary. The frames are in ' + dir);
  process.exit(2);
}
if (!ff.x264) { console.log(`${ff.bin} has no libx264 (${ff.version})`); process.exit(2); }

const meta = fs.existsSync(path.join(dir, 'capture.json')) ? JSON.parse(fs.readFileSync(path.join(dir, 'capture.json'), 'utf8')) : {};
const frames = fs.readdirSync(dir).filter((f) => /^frame_\d{5}\.(png|jpg)$/.test(f)).sort();
if (!frames.length) { console.log(`no frame_NNNNN.png in ${dir}`); process.exit(1); }
const ext = path.extname(frames[0]).slice(1);
const start = Number(frames[0].slice(6, 11));
const last = Number(frames[frames.length - 1].slice(6, 11));
if (last - start + 1 !== frames.length) console.log(`warning: ${last - start + 1 - frames.length} frames missing between ${start} and ${last}; ffmpeg stops at the first gap`);
const fps = Number(opt('fps', String(meta.fps ?? 30)));
const name = opt('name', `cmusim-${meta.cut ?? 'cut'}`);
const out = path.resolve(opt('out', dir));
fs.mkdirSync(out, { recursive: true });
const input = ['-y', '-hide_banner', '-loglevel', 'error', '-stats', '-framerate', String(fps), '-start_number', String(start), '-i', path.join(dir, `frame_%05d.${ext}`)];
// sRGB frames → BT.709 limited-range YUV, tagged, so players don't shift the colours
const tags = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv'];
const yuv = 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p';
const w = meta.width ?? 1920, h = meta.height ?? 1080;
const short = Math.min(w, h);
const webScale = short > 1080 ? (w < h ? 'scale=1080:-2:flags=lanczos,' : 'scale=-2:1080:flags=lanczos,') : '';
// yuv420p needs even dimensions
const even = 'pad=ceil(iw/2)*2:ceil(ih/2)*2,';

// music: the section [from, from + video length), faded in and out, as the second input
const audio = opt('audio', null);
const dur = frames.length / fps;
const AUDIO_KBPS = 192;
let ain = [], aout = [];
if (audio) {
  if (!fs.existsSync(audio)) { console.log(`no audio file ${audio}`); process.exit(1); }
  const from = Number(opt('audio-from', '0')), fi = Number(opt('audio-fade-in', '0.1')), fo = Number(opt('audio-fade-out', '0.8'));
  ain = ['-ss', String(from), '-t', dur.toFixed(4), '-i', path.resolve(audio)];
  const af = `afade=t=in:st=0:d=${fi},afade=t=out:st=${(dur - fo).toFixed(4)}:d=${fo}`;
  aout = ['-map', '0:v:0', '-map', '1:a:0', '-af', af, '-ac', '2', '-ar', '48000', '-shortest'];
}
const withAudio = (a, codec) => {
  if (!audio) return a;
  const i = a.indexOf('-an');
  return [...a.slice(0, input.length), ...ain, ...a.slice(input.length, i), ...aout, ...codec, ...a.slice(i + 1)];
};
const aac = ['-c:a', 'aac', '-b:a', `${AUDIO_KBPS}k`];

const jobs = [
  { file: `${name}.master.mp4`, args: [...input, '-vf', even + yuv, '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', '-profile:v', 'high', '-tune', 'film', ...tags, '-movflags', '+faststart', '-an'] },
  { file: `${name}.web.mp4`, args: [...input, '-vf', webScale + even + yuv, '-c:v', 'libx264', '-preset', 'slow', '-crf', '23', '-maxrate', '6M', '-bufsize', '12M', '-profile:v', 'high', '-level', '4.1', ...tags, '-movflags', '+faststart', '-an'] },
];
if (args.includes('--webm') && ff.vp9) jobs.push({ file: `${name}.webm`, args: [...input, '-vf', webScale + even + 'format=yuv420p', '-c:v', 'libvpx-vp9', '-crf', '32', '-b:v', '0', '-row-mt', '1', '-an'] });
for (const j of jobs) j.args = withAudio(j.args, j.file.endsWith('.webm') ? ['-c:a', 'libopus', '-b:a', '160k'] : aac);
const shareMb = Number(opt('share', '0'));
if (shareMb > 0) {
  // two passes at the average bitrate that lands 6 % under the limit (container overhead, rate-control slack) after the
  // audio's share, at most 12 Mbit/s
  const kbps = Math.min(12000, Math.floor((shareMb * 1e6 * 8 * 0.94) / dur / 1000) - (audio ? AUDIO_KBPS : 0));
  const log = path.join(out, `${name}.share-2pass`);
  const common = [...input, '-vf', webScale + even + yuv, '-c:v', 'libx264', '-preset', 'slow', '-b:v', `${kbps}k`, '-maxrate', `${Math.round(kbps * 1.5)}k`,
    '-bufsize', `${kbps * 2}k`, '-profile:v', 'high', '-level', '4.1', ...tags, '-passlogfile', log, '-an'];
  const nul = process.platform === 'win32' ? 'NUL' : '/dev/null';
  jobs.push({ file: `${name}.share.mp4`, pre: [...common, '-pass', '1', '-f', 'mp4', nul], args: withAudio([...common, '-pass', '2', '-movflags', '+faststart'], aac), log, limit: shareMb });
}

console.log(`${ff.version}\n${frames.length} frames (${start}..${last}) @ ${fps} fps${audio ? `, music ${path.basename(audio)} from ${opt('audio-from', '0')} s` : ''}, ${w}×${h}`);
for (const j of jobs) {
  const file = path.join(out, j.file);
  const t0 = Date.now();
  if (j.pre && spawnSync(ff.bin, j.pre, { stdio: 'inherit' }).status !== 0) { console.log(`ffmpeg failed on ${j.file} (pass 1)`); process.exit(1); }
  const r = spawnSync(ff.bin, [...j.args, file], { stdio: 'inherit' });
  if (j.log) for (const f of fs.readdirSync(out)) if (f.startsWith(path.basename(j.log))) fs.rmSync(path.join(out, f), { force: true });
  if (r.status !== 0) { console.log(`ffmpeg failed on ${j.file}`); process.exit(1); }
  if (j.limit && fs.statSync(file).size > j.limit * 1e6) { console.log(`${j.file}: ${(fs.statSync(file).size / 1e6).toFixed(2)} MB is over the ${j.limit} MB limit`); process.exit(1); }
  console.log(`  ${file}  ${(fs.statSync(file).size / 1e6).toFixed(2)} MB  (${((Date.now() - t0) / 1000).toFixed(1)} s)`);
}
