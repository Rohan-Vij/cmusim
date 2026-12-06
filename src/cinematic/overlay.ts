import type { Shot } from './shots';

/**
 * Everything drawn over the 3D frame, on a 2D canvas, as a pure function of time: letterbox bars, fades,
 * lower-third captions and the terminal-style title card. The same code draws the transparent preview layer
 * and the composited capture frames (src/cinematic/director.ts), so the preview shows exactly what the render
 * will contain. Sizes scale with the frame's short side (1080 = 1).
 */
export interface OverlayState {
  shot: Shot;
  /** shot-local time (s) */
  local: number;
  /** time since this cut entry began (s) */
  since: number;
  /** 0 = clear … 1 = black */
  fade: number;
  letterbox: number | false;
  /** lower-third captions on (the cut's `labels`; default true) */
  labels?: boolean;
  /** preview only: thirds, title-safe and the 9:16 crop */
  guides?: boolean;
}

const PHOS = '#ff6b7e', HOT = '#ff2b47', DIM = '#a8394a';
export const FONT = '"VT323", ui-monospace, Consolas, monospace';

/** resolves once the VT323 face is usable on canvas (the loading screen's @fontsource CSS declares it) */
export async function loadFonts(): Promise<void> {
  try { await Promise.all([document.fonts.load(`64px ${FONT}`), document.fonts.load(`200px ${FONT}`)]); } catch { /* fall back to monospace */ }
}

const smooth = (a: number, b: number, x: number) => { const t = Math.min(Math.max((x - a) / (b - a), 0), 1); return t * t * (3 - 2 * t); };

/** height of one letterbox bar (px) for a frame w × h and a target aspect */
export function letterboxBar(w: number, h: number, aspect: number | false): number {
  if (!aspect || w / h >= aspect) return 0;
  return Math.round((h - w / aspect) / 2);
}

export function drawOverlay(ctx: CanvasRenderingContext2D, w: number, h: number, s: OverlayState) {
  const k = Math.min(w, h) / 1080;
  const bar = letterboxBar(w, h, s.letterbox);
  if (s.shot.card) drawCard(ctx, w, h, k, s, bar);
  else if (s.shot.caption && s.labels !== false) drawCaption(ctx, w, h, k, bar, s);
  if (bar > 0) {
    ctx.fillStyle = '#000';
    ctx.fillRect(0, 0, w, bar);
    ctx.fillRect(0, h - bar, w, bar);
  }
  if (s.fade > 0) {
    ctx.fillStyle = `rgba(0,0,0,${s.fade.toFixed(4)})`;
    ctx.fillRect(0, 0, w, h);
  }
  if (s.guides) drawGuides(ctx, w, h, bar);
}

function drawCaption(ctx: CanvasRenderingContext2D, w: number, h: number, k: number, bar: number, s: OverlayState) {
  const c = s.shot.caption!;
  const fin = (t0: number, t1: number) => (t1 > t0 ? smooth(t0, t1, s.local) : s.local >= t0 ? 1 : 0);
  const a = fin(c.at[0], c.at[0] + c.fade[0]) * (1 - fin(c.at[1] - c.fade[1], c.at[1]));
  if (a <= 0.001) return;
  const x = Math.round(w * 0.06), y = h - bar - Math.round(70 * k);
  ctx.save();
  ctx.globalAlpha = a;
  ctx.fillStyle = HOT;
  ctx.fillRect(x, y - 44 * k, 5 * k, (c.sub ? 66 : 40) * k);
  ctx.font = `${Math.round(44 * k)}px ${FONT}`;
  ctx.textBaseline = 'alphabetic';
  ctx.shadowColor = 'rgba(0,0,0,0.55)';
  ctx.shadowBlur = 10 * k;
  ctx.fillStyle = '#fff';
  // types on over c.type s (0.7 by default), like the loader's log lines
  const n = Math.ceil(c.text.length * fin(c.at[0], c.at[0] + c.type));
  ctx.fillText(c.text.slice(0, n), x + 18 * k, y - 8 * k);
  if (c.sub) {
    ctx.font = `${Math.round(26 * k)}px ${FONT}`;
    ctx.fillStyle = PHOS;
    ctx.fillText(c.sub, x + 18 * k, y + 20 * k);
  }
  ctx.restore();
}

/**
 * The title card, in the loading screen's terminal look (src/style.css #overlay): red phosphor on near-black,
 * scanlines, the skewed VT323 "CMU SIM" word with its glow and offset shadow, typed on with a block cursor.
 */
function drawCard(ctx: CanvasRenderingContext2D, w: number, h: number, k: number, s: OverlayState, bar = 0) {
  const card = s.shot.card!;
  // card.at: the scene plays clean until then (a title arriving over a running shot)
  const t = s.since - card.at;
  if (t < 0) return;
  // background: over the scene it darkens in over 1.2 s (to card.dim); "black" is opaque from the first frame
  const bgA = card.background === 'black' ? 1 : card.dim * smooth(0, 1.2, t);
  if (bgA > 0) {
    const g = ctx.createRadialGradient(w * 0.5, h * 0.4, 0, w * 0.5, h * 0.4, Math.hypot(w, h) * 0.6);
    g.addColorStop(0, `rgba(26,5,8,${bgA})`);
    g.addColorStop(0.7, `rgba(10,2,3,${Math.min(1, bgA * 1.04)})`);
    g.addColorStop(1, `rgba(6,1,2,${Math.min(1, bgA * 1.08)})`);
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, w, h);
  }
  const start = card.delay;
  const per = card.type; // seconds per character
  const typed = Math.max(0, Math.floor((t - start) / per));
  const word = card.text.slice(0, Math.min(card.text.length, typed));
  const wordDone = start + card.text.length * per;
  const subTyped = Math.max(0, Math.floor((t - wordDone - 0.35) / (per * 0.45)));
  const sub = card.sub.slice(0, Math.min(card.sub.length, subTyped));
  const portrait = h > w;
  const size = Math.round(portrait ? 0.24 * w : 0.15 * w);
  const subSize = Math.round(size * 0.17);
  const tanSkew = Math.tan((10 * Math.PI) / 180);

  ctx.save();
  ctx.font = `${size}px ${FONT}`;
  ctx.textBaseline = 'alphabetic';
  // centred in the frame: the whole word (so it doesn't shift while it types), the skew's lean at half the cap
  // height, and the sub-line (when there is one) as part of the block
  const m = ctx.measureText(card.text);
  const capH = m.actualBoundingBoxAscent > 0 ? m.actualBoundingBoxAscent : size * 0.62;
  const blockH = capH + (card.sub ? subSize * 1.9 : 0);
  const x0 = Math.round(w / 2 - m.width / 2 - (tanSkew * capH) / 2);
  const y0 = Math.round(h / 2 - blockH / 2 + capH);
  // skewX(-10deg) about the baseline's left end, like .term-word
  ctx.setTransform(1, 0, -Math.tan((10 * Math.PI) / 180), 1, 0, 0);
  const skx = (x: number, y: number) => x + Math.tan((10 * Math.PI) / 180) * y;
  ctx.fillStyle = '#4a0610';
  ctx.fillText(word, skx(x0, y0) + 5 * k * (size / 170), y0 + 5 * k * (size / 170));
  ctx.shadowColor = 'rgba(255,43,71,0.55)';
  ctx.shadowBlur = 18 * k * (size / 170);
  ctx.fillStyle = HOT;
  ctx.fillText(word, skx(x0, y0), y0);
  // block cursor: blinks at 1 Hz while idle, solid while typing
  const typing = typed > 0 && typed < card.text.length;
  const blinkOn = typing || Math.floor(t * 2) % 2 === 0;
  const cursorAfterWord = subTyped <= 0 || !card.sub;
  if (blinkOn && cursorAfterWord && t > start - Math.min(0.4, start)) {
    const cw = ctx.measureText(word).width;
    ctx.shadowBlur = 0;
    ctx.fillStyle = PHOS;
    ctx.fillRect(skx(x0, y0) + cw + size * 0.06, y0 - size * 0.62, size * 0.28, size * 0.6);
  }
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  if (sub) {
    ctx.font = `${subSize}px ${FONT}`;
    ctx.shadowColor = 'rgba(255,60,80,0.45)';
    ctx.shadowBlur = 8 * k;
    ctx.fillStyle = DIM;
    ctx.fillText(sub, x0, y0 + subSize * 1.9);
    if (blinkOn && !cursorAfterWord) {
      const cw = ctx.measureText(sub).width;
      ctx.fillStyle = PHOS;
      ctx.fillRect(x0 + cw + subSize * 0.15, y0 + subSize * 1.9 - subSize * 0.7, subSize * 0.45, subSize * 0.8);
    }
  }
  ctx.restore();
  // the credit: small, low contrast, bottom centre above the letterbox, fading in with the card
  if (card.credit) {
    const a = smooth(0, 0.5, t);
    if (a > 0.001) {
      ctx.save();
      ctx.font = `${Math.round(26 * k)}px ${FONT}`;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'alphabetic';
      ctx.shadowColor = 'rgba(0,0,0,0.6)';
      ctx.shadowBlur = 6 * k;
      ctx.fillStyle = `rgba(255,150,162,${(0.72 * a).toFixed(3)})`;
      ctx.fillText(card.credit, w / 2, h - bar - Math.round(26 * k));
      ctx.restore();
    }
  }
  // scanlines over the whole card (multiply-ish darkening every other 2 px row, scaled)
  if (bgA > 0) {
    const step = Math.max(2, Math.round(4 * k));
    ctx.fillStyle = `rgba(0,0,0,${(0.22 * Math.min(1, bgA)).toFixed(3)})`;
    for (let y = 0; y < h; y += step * 2) ctx.fillRect(0, y, w, step);
  }
}

function drawGuides(ctx: CanvasRenderingContext2D, w: number, h: number, bar: number) {
  ctx.save();
  ctx.strokeStyle = 'rgba(255,255,255,0.35)';
  ctx.lineWidth = 1;
  const ih = h - 2 * bar;
  ctx.beginPath();
  for (const f of [1 / 3, 2 / 3]) {
    ctx.moveTo(w * f, bar); ctx.lineTo(w * f, h - bar);
    ctx.moveTo(0, bar + ih * f); ctx.lineTo(w, bar + ih * f);
  }
  ctx.stroke();
  ctx.strokeStyle = 'rgba(255,200,0,0.6)';
  ctx.strokeRect(w * 0.05, bar + ih * 0.05, w * 0.9, ih * 0.9);
  if (w > h) {
    // the 9:16 crop of the vertical cut, centred
    const vw = (h * 9) / 16;
    ctx.strokeStyle = 'rgba(80,200,255,0.7)';
    ctx.setLineDash([6, 6]);
    ctx.strokeRect((w - vw) / 2, 0, vw, h);
  }
  ctx.restore();
}
