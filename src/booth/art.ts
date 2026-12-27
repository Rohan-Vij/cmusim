import * as THREE from 'three';
import { fontCss } from '../render/groundText';
import { JOIN_LINES, JOIN_URL } from './place';
import { QR_SIZE, qrCode } from './qr';

/**
 * Everything printed at the booth, on one canvas: the canopy's valance, the table's front, the pull-up sign with the
 * address and its QR code, a flyer, a sticker and the laptop's screen. Lettering is the canvas font renderer (real glyphs, the
 * sign faces of src/render/groundText.ts). No logos: the club's name in plain type.
 */
const W = 1024, H = 2048;
export const RED = '#c41230', BLACK = '#17181b', WHITE = '#eceae4';

type Box = readonly [x: number, y: number, w: number, h: number];
/** pixels of each print (the boxes don't touch: a gutter for the mipmaps) */
export const PRINTS = {
  valance: [0, 0, 1024, 92],
  table: [0, 108, 1024, 400],
  sign: [0, 524, 600, 1412],
  flyer: [632, 524, 300, 400],
  screen: [632, 956, 384, 240],
  sticker: [632, 1228, 200, 200],
  /** plain white: what is only painted samples its middle */
  plain: [900, 1900, 124, 148],
} satisfies Record<string, Box>;
export type Print = keyof typeof PRINTS;

/** u0, v0 (bottom left), u1, v1 of a print; `plain` is a single point */
export function printUv(p: Print): [number, number, number, number] {
  const [x, y, w, h] = PRINTS[p];
  if (p === 'plain') { const u = (x + w / 2) / W, v = 1 - (y + h / 2) / H; return [u, v, u, v]; }
  return [x / W, 1 - (y + h) / H, (x + w) / W, 1 - y / H];
}

export function boothArt(): THREE.CanvasTexture {
  const c = document.createElement('canvas');
  c.width = W; c.height = H;
  const g = c.getContext('2d')!;
  const fill = (colour: string, x: number, y: number, w: number, h: number) => { g.fillStyle = colour; g.fillRect(x, y, w, h); };
  /** one line, its letters (not its em box) `size` px high at most and `w` px wide at most, centred on cx, standing on y */
  const text = (s: string, font: string, colour: string, cx: number, y: number, size: number, w: number, spacing = 0) => {
    g.textAlign = 'center'; g.textBaseline = 'alphabetic'; g.fillStyle = colour;
    const spaced = g as unknown as { letterSpacing: string };
    let px = size / 0.72;
    for (let i = 0; i < 2; i++) {
      g.font = fontCss(font, Math.floor(px));
      spaced.letterSpacing = `${spacing * px}px`;
      const m = g.measureText(s).width;
      if (m > w) px *= w / m; else break;
    }
    g.fillText(s, cx + (spacing * px) / 2, y);
    spaced.letterSpacing = '0px';
  };
  /** clip to a print and draw in its own pixels */
  const on = (p: Print, draw: (w: number, h: number) => void) => {
    const [x, y, w, h] = PRINTS[p];
    g.save();
    g.beginPath(); g.rect(x, y, w, h); g.clip();
    g.translate(x, y);
    draw(w, h);
    g.restore();
  };
  /** a band leaning like a racing stripe */
  const slash = (colour: string, x: number, w: number, h: number, lean: number) => {
    g.fillStyle = colour;
    g.beginPath(); g.moveTo(x + lean, 0); g.lineTo(x + w + lean, 0); g.lineTo(x + w, h); g.lineTo(x, h); g.fill();
  };

  fill('#808080', 0, 0, W, H);
  on('plain', (w, h) => fill('#ffffff', 0, 0, w, h));
  on('valance', (w, h) => {
    fill(RED, 0, 0, w, h);
    text('CARNEGIE MELLON RACING', 'block', WHITE, w / 2, h / 2 + 21, 42, w - 120, 0.04);
  });
  on('table', (w, h) => {
    fill(BLACK, 0, 0, w, h);
    slash(RED, 20, 60, h, 90); slash(WHITE, 96, 14, h, 90);
    slash(WHITE, w - 200, 14, h, 90); slash(RED, w - 170, 60, h, 90);
    text('CARNEGIE MELLON', 'block', WHITE, w / 2, 178, 62, w - 440);
    text('RACING', 'block', WHITE, w / 2, 288, 88, w - 440, 0.06);
  });
  on('sign', (w, h) => {
    fill(BLACK, 0, 0, w, h);
    fill(RED, 0, 0, w, 470);
    g.fillStyle = BLACK;
    g.beginPath(); g.moveTo(0, 470); g.lineTo(w, 400); g.lineTo(w, 471); g.lineTo(0, 471); g.fill();
    text('CARNEGIE MELLON RACING', 'sans-bold', WHITE, w / 2, 76, 26, w - 80, 0.04);
    text('JOIN', 'block', WHITE, w / 2, 236, 118, w - 90);
    text('THE TEAM', 'block', WHITE, w / 2, 352, 84, w - 80);
    text('All majors.', 'sans-bold', WHITE, w / 2, 556, 40, w - 80);
    text('All experience levels.', 'sans-bold', WHITE, w / 2, 624, 40, w - 80);
    // whole pixels per module, and the quiet zone of 4 around it
    const code = qrCode(JOIN_URL), px = 11, side = px * (QR_SIZE + 8), x0 = Math.round((w - side) / 2), y0 = 690;
    fill('#ffffff', x0, y0, side, side);
    g.fillStyle = '#000000';
    code.forEach((row, y) => row.forEach((d, x) => { if (d) g.fillRect(x0 + (x + 4) * px, y0 + (y + 4) * px, px, px); }));
    text(JOIN_LINES[0], 'sans-bold', WHITE, w / 2, 1222, 40, w - 50);
    text(JOIN_LINES[1], 'sans-bold', WHITE, w / 2, 1288, 44, w - 50);
    fill(RED, 0, h - 60, w, 60);
  });
  on('flyer', (w, h) => {
    fill('#f6f4ee', 0, 0, w, h);
    fill(RED, 0, 0, w, 150);
    text('JOIN THE TEAM', 'block', WHITE, w / 2, 92, 40, w - 40);
    text('CARNEGIE MELLON', 'sans-bold', BLACK, w / 2, 210, 24, w - 50);
    text('RACING', 'sans-bold', BLACK, w / 2, 250, 24, w - 50);
    text(JOIN_LINES.join(''), 'sans-bold', BLACK, w / 2, 340, 18, w - 30);
  });
  on('screen', (w, h) => {
    fill('#101216', 0, 0, w, h);
    fill(RED, 0, h - 26, w, 26);
    text('JOIN THE TEAM', 'block', WHITE, w / 2, 110, 40, w - 50);
    text(JOIN_LINES.join(''), 'sans-bold', WHITE, w / 2, 160, 20, w - 40);
  });
  on('sticker', (w, h) => {
    fill(RED, 0, 0, w, h);
    g.strokeStyle = WHITE; g.lineWidth = 8;
    g.beginPath(); g.arc(w / 2, h / 2, w / 2 - 12, 0, Math.PI * 2); g.stroke();
    text('CMR', 'block', WHITE, w / 2, h / 2 + 24, 48, w - 50);
  });

  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  t.name = 'cmr-booth';
  return t;
}
