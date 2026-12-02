"""Lidar measurement + check of Walking to the Sky (plain Python, run from pipeline/):

    uv run python ../blender/reference/walking_to_the_sky/src/measure_lidar.py [site.npz]

Input: every 2024 USGS 3DEP return (all classes, all returns) within 30 m of the base, as written by
extract_lidar.py (default: blender/reference/walking_to_the_sky/lidar_site.npz; regenerate with extract_lidar.py,
it takes ~12 min because it streams the 240 MB tile). Flown on two days (GPS week seconds 398435xxx and
398613xxx, ~2 days apart), four passes over the site.

  1. Pole axis. The scanner looks down, so returns from the steel tube sit on its upper surface, at
     axis + r(s) * UP (UP = the unit normal of the axis in its vertical plane). Removing the measured radius
     profile r(s) (photos: ~0.84 m across at the lawn, ~0.52 m at the top) and fitting the axis as a straight
     line in the (s, up, right) frame of a first guess gives base, bearing and elevation; the 4 returns on the
     end cap give the top.
  2. Figures on the pole. Off-axis returns come in 7 tight bands across the tube (each band is ~0.5 m along
     the tube and up to ~2 m out from it): the figures stand perpendicular to the tube, heads out on the upper
     side. Per band: feet arc length s, how far the body reaches from the axis, lean (s vs up), lateral offset.
  3. Ground figures: returns 0.8-1.8 m above the lawn near the base.
  4. Model check: hero/figures.json (written by build.py) against all of the above -> hero/verify.json.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
NPZ = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "lidar_site.npz"
GROUND = 16.28                      # lawn around the base (class-2 median within 6 m: 16.23-16.30)
R_BASE, R_TOP = 0.32, 0.13          # tube radius at the lawn / at the top (photo ratios against the figures, NOTES.md)
GUESS_B = np.array([221.6, -95.5, GROUND])
GUESS_T = np.array([225.52, -102.33, 45.65])
BANDS = [(5.5, 6.3), (9.9, 10.4), (13.9, 14.6), (17.3, 18.1), (20.6, 21.3), (23.6, 24.4), (27.3, 27.9)]
GROUND_FIGS = {"teen_green": (219.1, -94.9), "man_yellow": (222.3, -92.0)}


def frame(b, t):
    a = (t - b) / np.linalg.norm(t - b)
    up = np.array([0, 0, 1.0]) - a * a[2]
    up /= np.linalg.norm(up)
    return a, up, np.cross(a, up)


def local(P, b, t):
    a, up, rt = frame(b, t)
    rel = P - b
    s = rel @ a
    pv = rel - np.outer(s, a)
    return s, pv @ up, pv @ rt


def fit_axis(P, cls):
    """Straight axis from the tube's upper-surface returns (outside the figure bands) and the end-cap returns."""
    s, u, r = local(P, GUESS_B, GUESS_T)
    perp = np.hypot(u, r)
    inband = np.zeros(len(s), bool)
    for a, b in BANDS:
        inband |= (s > a - 0.3) & (s < b + 0.3)
    pole = (perp < 0.6) & (s > 1) & (s < 30.2) & ~(inband & (u > 0.55)) & (cls != 2)
    L = np.linalg.norm(GUESS_T - GUESS_B)
    rad = R_BASE + (R_TOP - R_BASE) * s[pole] / L
    M = np.c_[np.ones(pole.sum()), s[pole]]
    ka = np.linalg.lstsq(M, u[pole] - rad, rcond=None)[0]
    kb = np.linalg.lstsq(M, r[pole], rcond=None)[0]
    a, upv, rtv = frame(GUESS_B, GUESS_T)

    def ax(sv):
        return GUESS_B + a * sv + upv * (ka[0] + ka[1] * sv) + rtv * (kb[0] + kb[1] * sv)

    p0, p1 = ax(0.0), ax(30.0)
    d = (p1 - p0) / np.linalg.norm(p1 - p0)
    base = p0 + d * ((GROUND - p0[2]) / d[2])
    cap = (s > 29.5) & (s < 31.5) & (perp < 0.6)
    capP = P[cap]
    top_z = float(np.mean(capP[:, 2]))           # cap centre: the returns spread over the end face
    top = base + d * ((top_z - GROUND) / d[2])
    res_u = u[pole] - rad - M @ ka
    res_r = r[pole] - M @ kb
    return {
        "base": base, "top": top, "dir": d, "points": int(pole.sum()), "capPoints": capP,
        "residualRms": float(np.sqrt(np.mean(res_u ** 2 + res_r ** 2))),
        "capOffAxis": float(np.linalg.norm((capP.mean(0) - base) - ((capP.mean(0) - base) @ d) * d)),
    }


def bands(P, cls, base, top):
    s, u, r = local(P, base, top)
    L = np.linalg.norm(top - base)
    out = []
    for a, b in BANDS:
        m = (s > a - 0.4) & (s < b + 0.4) & (np.hypot(u, r) < 2.4) & (cls != 2) & (u > 0.0)
        S, U, R = s[m], u[m], r[m]
        k = np.polyfit(U, S, 1)[0] if m.sum() > 3 else 0.0
        hi = U > 0.9
        rad = R_BASE + (R_TOP - R_BASE) * float(np.median(S)) / L
        out.append({
            "n": int(m.sum()),
            "s": round(float(np.mean(S[hi])) if hi.any() else float(np.mean(S)), 2),
            "reachFromAxis": round(float(U.max()), 2),
            "reachFromSurface": round(float(U.max()) - rad, 2),
            "leanDeg": round(math.degrees(math.atan(k)), 1),
            "lateral": round(float(R.mean()), 2),
        })
    return out


def ground_figures(x, y, z, cls, gps):
    out = {}
    for name, (cx, cy) in GROUND_FIGS.items():
        m = np.hypot(x - cx, y - cy) < 0.8
        g = np.median(z[m & (cls == 2)])
        above = m & (z > g + 0.6)
        days = sorted({int(t // 100000) for t in gps[above]})
        top = int(np.argmax(np.where(above, z, -1e9)))
        out[name] = {"points": int(above.sum()), "topAboveLawn": round(float(z[top] - g), 2),
                     "topXY": [round(float(x[top]), 2), round(float(y[top]), 2)],
                     "flightDays": ["day1" if d < 3985 else "day3" for d in days]}
    return out


def main():
    d = np.load(NPZ)
    x, y, z, cls, gps = d["x"], d["y"], d["z"], d["cls"], d["gps"]
    P = np.c_[x, y, z]
    fit = fit_axis(P, cls)
    base, top, dvec = fit["base"], fit["top"], fit["dir"]
    elev = math.degrees(math.asin(dvec[2]))
    bearing = math.degrees(math.atan2(dvec[0], dvec[1])) % 360
    bl = bands(P, cls, base, top)
    gf = ground_figures(x, y, z, cls, gps)

    figs = json.loads((HERE / "hero" / "figures.json").read_text())
    mb = np.array(figs["base"])
    mt = np.array(figs["top"])
    md = (mt - mb) / np.linalg.norm(mt - mb)
    walkers = [f for f in figs["figures"] if f.get("kind") == "walker"]
    # model vs lidar
    tip_dist = float(np.linalg.norm(mt - top))
    base_off = float(np.linalg.norm(mb[:2] - base[:2]))
    ang = math.degrees(math.acos(max(-1.0, min(1.0, float(md @ dvec)))))
    feet_res = [round(abs(w["s"] - b["s"]), 2) for w, b in zip(walkers, bl)]
    reach_res = [round(w["reachFromAxis"] - b["reachFromAxis"], 2) for w, b in zip(walkers, bl)]
    # every cap return should lie within the modelled end radius of the modelled axis
    capP = fit["capPoints"]
    cap_off = [float(np.linalg.norm((p - mb) - ((p - mb) @ md) * md)) for p in capP]
    out = {
        "source": "USGS 3DEP PA_17County_D24 (2024), all returns within 30 m of the base (src/extract_lidar.py)",
        "groundZ": GROUND,
        "lidarAxis": {
            "base": [round(float(v), 2) for v in base], "top": [round(float(v), 2) for v in top],
            "length": round(float(np.linalg.norm(top - base)), 2), "elevationDeg": round(elev, 2),
            "bearingDeg": round(bearing, 2), "surfacePoints": fit["points"], "capPoints": int(len(capP)),
            "surfaceResidualRms": round(fit["residualRms"], 3), "capCentreOffAxis": round(fit["capOffAxis"], 2),
            "topAboveLawn": round(float(top[2] - GROUND), 2),
        },
        "figureBands": bl,
        "groundFigures": gf,
        "model": {"base": figs["base"], "top": figs["top"], "length": figs["length"],
                  "elevationDeg": figs["elevationDeg"], "bearingDeg": figs["bearingDeg"],
                  "walkers": [{"s": w["s"], "reachFromAxis": w["reachFromAxis"]} for w in walkers]},
        "residual": {
            "baseOffsetM": round(base_off, 2), "tipDistM": round(tip_dist, 2), "axisAngleDeg": round(ang, 2),
            "capReturnsOffModelAxisMax": round(max(cap_off), 2),
            "capReturnsTolerance": round(figs["radiusTop"] + 2 * fit["residualRms"], 2),
            "walkerFeetSResidualM": feet_res, "walkerReachResidualM": reach_res,
        },
        "published": {"length": "100 ft (30.5 m)", "angle": "75 deg", "figures": "10: 7 on the pole, 3 on the ground"},
    }
    out["ok"] = bool(ang < 1.0 and tip_dist < 0.3 and base_off < 0.3 and len(walkers) == len(bl)
                     and max(feet_res) < 0.35 and max(abs(v) for v in reach_res) < 0.35
                     and max(cap_off) < figs["radiusTop"] + 2 * fit["residualRms"])   # cap returns: lidar noise ~0.18 m rms
    (HERE / "hero" / "verify.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
