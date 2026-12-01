/**
 * Astronomy helpers: sun position (NOAA solar calculator), moon position + phase
 * (low-precision lunar theory, ~0.5° accurate), star-field rotation, and
 * America/New_York wall-clock <-> UTC conversion. All allocation-free on the hot path
 * (results are written into caller-owned objects).
 */
import * as THREE from 'three';

const RAD = Math.PI / 180;
const DEG = 180 / Math.PI;
const J2000 = 2451545;

export const julianDay = (ms: number) => ms / 86400000 + 2440587.5;

export interface SkyPos {
  /** degrees, from north clockwise */
  azimuth: number;
  /** degrees above the horizon (refraction-corrected for the sun) */
  elevation: number;
}

/**
 * NOAA solar position (https://gml.noaa.gov/grad/solcalc/calcdetails.html).
 * Accurate to well under 0.1° for 1900..2100.
 */
export function sunPosition(ms: number, latDeg: number, lonDeg: number, out: SkyPos): SkyPos {
  const jc = (julianDay(ms) - J2000) / 36525;
  const L0 = (((280.46646 + jc * (36000.76983 + jc * 0.0003032)) % 360) + 360) % 360;
  const M = 357.52911 + jc * (35999.05029 - 0.0001537 * jc);
  const e = 0.016708634 - jc * (0.000042037 + 0.0000001267 * jc);
  const Mr = M * RAD;
  const C = Math.sin(Mr) * (1.914602 - jc * (0.004817 + 0.000014 * jc)) +
    Math.sin(2 * Mr) * (0.019993 - 0.000101 * jc) + Math.sin(3 * Mr) * 0.000289;
  const trueLong = L0 + C;
  const omega = (125.04 - 1934.136 * jc) * RAD;
  const appLong = trueLong - 0.00569 - 0.00478 * Math.sin(omega);
  const meanObliq = 23 + (26 + (21.448 - jc * (46.815 + jc * (0.00059 - jc * 0.001813))) / 60) / 60;
  const obliq = (meanObliq + 0.00256 * Math.cos(omega)) * RAD;
  const decl = Math.asin(Math.sin(obliq) * Math.sin(appLong * RAD));
  const y = Math.tan(obliq / 2) ** 2;
  const L0r = L0 * RAD;
  const eqTime = 4 * DEG * (y * Math.sin(2 * L0r) - 2 * e * Math.sin(Mr) + 4 * e * y * Math.sin(Mr) * Math.cos(2 * L0r) -
    0.5 * y * y * Math.sin(4 * L0r) - 1.25 * e * e * Math.sin(2 * Mr));
  const utcMin = (((ms / 60000) % 1440) + 1440) % 1440;
  const tst = (((utcMin + eqTime + 4 * lonDeg) % 1440) + 1440) % 1440;
  const ha = (tst / 4 < 0 ? tst / 4 + 180 : tst / 4 - 180) * RAD;
  const lat = latDeg * RAD;
  const cosZ = Math.sin(lat) * Math.sin(decl) + Math.cos(lat) * Math.cos(decl) * Math.cos(ha);
  const zen = Math.acos(THREE.MathUtils.clamp(cosZ, -1, 1));
  const azDen = Math.cos(lat) * Math.sin(zen);
  let az: number;
  if (Math.abs(azDen) < 1e-9) az = 180;
  else {
    const a = Math.acos(THREE.MathUtils.clamp((Math.sin(lat) * Math.cos(zen) - Math.sin(decl)) / azDen, -1, 1)) * DEG;
    az = ha > 0 ? (a + 180) % 360 : (540 - a) % 360;
  }
  let elev = 90 - zen * DEG;
  // atmospheric refraction (NOAA)
  let refr = 0;
  if (elev <= 85) {
    const te = Math.tan(elev * RAD);
    if (elev > 5) refr = 58.1 / te - 0.07 / te ** 3 + 0.000086 / te ** 5;
    else if (elev > -0.575) refr = 1735 + elev * (-518.2 + elev * (103.4 + elev * (-12.79 + elev * 0.711)));
    else refr = -20.772 / te;
    refr /= 3600;
  }
  elev += refr;
  out.azimuth = az;
  out.elevation = elev;
  return out;
}

// ---- Moon (after Montenbruck/Pfleger via suncalc, public domain math) ----
const OBL = RAD * 23.4397;
const ra = (l: number, b: number) => Math.atan2(Math.sin(l) * Math.cos(OBL) - Math.tan(b) * Math.sin(OBL), Math.cos(l));
const dec = (l: number, b: number) => Math.asin(Math.sin(b) * Math.cos(OBL) + Math.cos(b) * Math.sin(OBL) * Math.sin(l));
/** local sidereal time in radians */
export const siderealTime = (ms: number, lonDeg: number) => RAD * (280.16 + 360.9856235 * (julianDay(ms) - J2000)) + lonDeg * RAD;

export interface MoonInfo extends SkyPos {
  /** illuminated fraction 0..1 */
  illumination: number;
  /** 0 = new, 0.25 first quarter, 0.5 full, 0.75 last quarter */
  phase: number;
}

export function moonPosition(ms: number, latDeg: number, lonDeg: number, out: MoonInfo): MoonInfo {
  const d = julianDay(ms) - J2000;
  const L = RAD * (218.316 + 13.176396 * d);
  const M = RAD * (134.963 + 13.064993 * d);
  const F = RAD * (93.272 + 13.22935 * d);
  const l = L + RAD * 6.289 * Math.sin(M);
  const b = RAD * 5.128 * Math.sin(F);
  const dist = 385001 - 20905 * Math.cos(M);
  const mRa = ra(l, b), mDec = dec(l, b);
  const phi = latDeg * RAD;
  const H = siderealTime(ms, lonDeg) - mRa;
  let h = Math.asin(Math.sin(phi) * Math.sin(mDec) + Math.cos(phi) * Math.cos(mDec) * Math.cos(H));
  const azS = Math.atan2(Math.sin(H), Math.cos(H) * Math.sin(phi) - Math.tan(mDec) * Math.cos(phi));
  // parallax in altitude + refraction (small)
  h -= Math.asin(6378 / dist) * Math.cos(h);
  const hd = h * DEG;
  h += (hd > -1 ? 0.017 / Math.tan((hd + 10.26 / (hd + 5.1)) * RAD) : 0) * RAD;
  out.elevation = h * DEG;
  out.azimuth = ((azS * DEG + 180) % 360 + 360) % 360;

  // phase from sun/moon elongation
  const sM = RAD * (357.5291 + 0.98560028 * d);
  const sC = RAD * (1.9148 * Math.sin(sM) + 0.02 * Math.sin(2 * sM) + 0.0003 * Math.sin(3 * sM));
  const sL = sM + sC + RAD * 102.9372 + Math.PI;
  const sRa = ra(sL, 0), sDec = dec(sL, 0);
  const sdist = 149598000;
  const el = Math.acos(THREE.MathUtils.clamp(Math.sin(sDec) * Math.sin(mDec) + Math.cos(sDec) * Math.cos(mDec) * Math.cos(sRa - mRa), -1, 1));
  const inc = Math.atan2(sdist * Math.sin(el), dist - sdist * Math.cos(el));
  const ang = Math.atan2(Math.cos(sDec) * Math.sin(sRa - mRa),
    Math.sin(sDec) * Math.cos(mDec) - Math.cos(sDec) * Math.sin(mDec) * Math.cos(sRa - mRa));
  out.illumination = (1 + Math.cos(inc)) / 2;
  out.phase = 0.5 + (0.5 * inc * (ang < 0 ? -1 : 1)) / Math.PI;
  return out;
}

/** world-space unit vector (X east, Y up, Z south) from azimuth/elevation in degrees */
export function dirFromAzEl(azDeg: number, elDeg: number, out: THREE.Vector3): THREE.Vector3 {
  const az = azDeg * RAD, el = elDeg * RAD;
  return out.set(Math.sin(az) * Math.cos(el), Math.sin(el), -Math.cos(az) * Math.cos(el));
}

/**
 * Matrix taking a world direction to a celestial (equatorial, star-fixed) direction,
 * so the star field turns about the celestial pole with sidereal time.
 */
export function starMatrix(ms: number, latDeg: number, lonDeg: number, out: THREE.Matrix3): THREE.Matrix3 {
  const lat = latDeg * RAD;
  const lst = siderealTime(ms, lonDeg);
  // S = equator point on the meridian, W = west, P = north celestial pole (world space)
  const Sx = 0, Sy = Math.cos(lat), Sz = Math.sin(lat);
  const Wx = -1, Wy = 0, Wz = 0;
  const Px = 0, Py = Math.sin(lat), Pz = -Math.cos(lat);
  const c = Math.cos(lst), s = Math.sin(lst);
  return out.set(
    c * Sx + s * Wx, c * Sy + s * Wy, c * Sz + s * Wz,
    s * Sx - c * Wx, s * Sy - c * Wy, s * Sz - c * Wz,
    Px, Py, Pz,
  );
}

// ---- America/New_York wall clock ----
const NY = 'America/New_York';
let fmt: Intl.DateTimeFormat | null = null;
const getFmt = () => (fmt ??= new Intl.DateTimeFormat('en-US', {
  timeZone: NY, hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit',
}));

export interface WallClock { y: number; mo: number; d: number; h: number; mi: number; s: number }

/** wall-clock fields in New York for a UTC instant (not for per-frame use: Intl allocates) */
export function nyWallClock(ms: number): WallClock {
  const p: Record<string, number> = {};
  for (const part of getFmt().formatToParts(new Date(ms))) if (part.type !== 'literal') p[part.type] = Number(part.value);
  return { y: p.year, mo: p.month, d: p.day, h: p.hour % 24, mi: p.minute, s: p.second };
}

/** New York UTC offset in minutes at an instant (e.g. -300 for EST) */
export function nyOffsetMin(ms: number): number {
  const w = nyWallClock(ms);
  return Math.round((Date.UTC(w.y, w.mo - 1, w.d, w.h, w.mi, w.s) - Math.floor(ms / 1000) * 1000) / 60000);
}

/** UTC instant for a New York wall-clock time */
export function nyToUtc(y: number, mo: number, d: number, h: number, mi: number): number {
  const guess = Date.UTC(y, mo - 1, d, h, mi);
  let t = guess - nyOffsetMin(guess) * 60000;
  t = guess - nyOffsetMin(t) * 60000; // second pass settles DST edges
  return t;
}
