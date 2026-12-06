// node scripts/cinematic/sidebyside.mjs <frames dir> <out dir> <street view dir>   (see docs/CINEMATIC.md, showcase30)
// Copies a captured cut's frames to <out>, replacing the sc-cmp-* entries with a side-by-side:
// left = the Street View frame, right = the sim, the same centre crop and the same slow push on both,
// letterbox bars redrawn, and Google's own "Google Maps" logo pixels from the screenshot kept on the left half.
// The Street View captures are reference imagery: they stay outside the repo and are never committed.
import fs from 'fs';
import path from 'path';
import { execFileSync } from 'child_process';
const [src, out, sv] = process.argv.slice(2);
const cap = JSON.parse(fs.readFileSync(path.join(src, 'capture.json'), 'utf8'));
const ext = cap.ext || 'jpg';
fs.mkdirSync(out, { recursive: true });
const pad = (i) => String(i).padStart(5, '0');
for (let i = 0; i < cap.frames; i++) if (fs.existsSync(path.join(src, `frame_${pad(i)}.${ext}`))) fs.copyFileSync(path.join(src, `frame_${pad(i)}.${ext}`), path.join(out, `frame_${pad(i)}.${ext}`));
const MAP = { 'sc-cmp-hamerschlag': 'hamerschlag.png', 'sc-cmp-hunt': 'hunt.png', 'sc-cmp-tepper': 'tepper.png' };
const W = cap.width, H = cap.height, k = W / 1920, half = W / 2;
const bar = Math.round((H - W / 2) / 2); // letterbox 2:1
const lw = Math.round(110 * k), lh = Math.round(24 * k);
for (const s of cap.shots) {
  const img = MAP[s.id];
  if (!img) continue;
  const f0 = Math.round(s.start * cap.fps), n = Math.round(s.dur * cap.fps);
  const z = `(1+0.04*n/${n - 1})`;
  const sc = `scale=w='trunc(${W}*${z}/2)*2':h='trunc(${H}*${z}/2)*2':eval=frame,crop=${half}:${H}:(in_w-${half})/2:(in_h-${H})/2`;
  const fc = [
    `[0]scale=${W}:${H},${sc}[L]`, `[1]${sc}[R]`,
    `[2]crop=110:24:904:1036,scale=${lw}:${lh}[logo]`,
    `[L][R]hstack,drawbox=x=${half - 2}:y=0:w=4:h=${H}:color=black:t=fill,drawbox=x=0:y=0:w=${W}:h=${bar}:color=black:t=fill,drawbox=x=0:y=${H - bar}:w=${W}:h=${bar}:color=black:t=fill[v]`,
    `[v][logo]overlay=x=${Math.round((half - lw) / 2)}:y=${H - bar - lh - Math.round(8 * k)}`,
  ].join(';');
  execFileSync(process.env.FFMPEG || 'ffmpeg', ['-loglevel', 'error', '-y',
    '-loop', '1', '-framerate', String(cap.fps), '-i', path.join(sv, img),
    '-framerate', String(cap.fps), '-start_number', String(f0), '-i', path.join(src, `frame_%05d.${ext}`),
    '-i', path.join(sv, img),
    '-filter_complex', fc, '-frames:v', String(n), '-q:v', '1', '-start_number', String(f0), path.join(out, `frame_%05d.${ext}`)], { stdio: 'inherit' });
  console.log(`${s.id}: frames ${f0}..${f0 + n - 1} composited with ${img}`);
}
fs.copyFileSync(path.join(src, 'capture.json'), path.join(out, 'capture.json'));
