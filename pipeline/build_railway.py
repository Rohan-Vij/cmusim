"""Railway (data/railway.json) -> public/data/railway.json: track centre lines with heights, the tunnel portal's pose,
level crossings and the structures over the line. Drawn by src/railway.ts.

Plan: each track's path (OSM nodes, see data/railway.json) is run through a centripetal Catmull-Rom spline (it passes
through every node, so the track stays on its mapped line and curves smoothly between nodes) and resampled every
STATION m, then clipped to its run on the terrain grid (a path may start off the map: the tunnel's north end).

Height: z is the top of the ties, which the bare-earth DEM is on an open bed (the lidar's ground returns there are
ties and ballast), lifted LIFT m so the ballast drawn on it clears the terrain mesh. The app's own terrain (terrain.u16d.bin, sampled like src/terrain.ts heightAt(), so the track sits
on what the player walks on) along the centre line, a running median over MEDIAN m (ballast heaps, a tie stack)
then a Gaussian of SIGMA m (rails follow a smooth grade). Stations within PORTAL_SKIP m of a tunnel face and inside
the tunnel are not measured (the terrain there is the hill over the bore): the grade of the last FIT m outside is
carried on, through the whole bore to the map edge. The bore's cover (terrain over the vault's crown, across the vault
and 0.8 m either side) is checked along the curved track and reported (its minimum and where). Through a level crossing the rails lie in the road: z = road - RAIL_H + CROSS_UP over the zone where the
centre line is within the carriageway (+ CROSS_PAD), eased in and out over CROSS_BLEND m.

Output:
  {"gauge", "railH": rail + plate height over the ties,
   "tracks": [{"id", "name", "pts": [[x, y, z], ...] every STATION m from the track's first point,
               "tunnel"?: m along the track to the portal face (stations before it are inside the bore),
               "zones": [{"kind": "crossing" | "shared", "s": [s0, s1], "id"?}]  shared = a branch's rails over the
                        other track's long ties (no ties or ballast of its own),
               "branch"?: [[s, offset], ...]  where another track's centre runs within its `shared` m of this one:
                        its lateral offset (m, + = left of the direction of travel), so the ties span both}],
   "portal": {"id", "name", "x", "y", "z" (tie top at the face), "dir": [dx, dy] into the tunnel, "width", "jamb",
              "ring", "crown" (z of the opening's crown), "top" (z of the coping), "wallHalf", "coping", "thick",
              "depth" (m from the face to the track's end at the map edge: the bore's length on the map), "material", "track",
              "s"},
   "crossings": [{"id", "name", "track", "s": [s0, s1], "surface"}],
   "over": [{"id", "name", "track", "s", "x", "y", "deck", "clearance"}]  bridge decks crossing the line (QA)}
`--check` prints the report without writing.
"""
import json
import math
import sys

import numpy as np

from build_bridges import Terrain
from config import OUT, ROOT

SPEC = ROOT / "data" / "railway.json"
STATION = 2.0          # m between output stations
DENSE = 0.5            # m between spline samples before resampling
MEDIAN, SIGMA = 15.0, 5.0
PORTAL_SKIP = 7.0      # m in front of a face not measured (the DEM smears the face)
FIT = 30.0             # m of measured grade carried into the tunnel
RAIL_H = 0.2           # tie plate + rail above the tie top
LIFT = 0.12            # tie top over the smoothed terrain: the ballast crest (0.05 under the tie top) clears the 1 m
                       # terrain's bumps (the DEM on an open bed is the ballast and tie surface)
CROSS_PAD, CROSS_BLEND = 0.6, 6.0
CROSS_UP = 0.04        # rail heads (and the panels flush with them) this far over the road surface
EDGE = 1.5             # m inside the terrain grid
DECK_T = 1.1           # deck thickness src/bridges.ts draws under a bridges.json deck top


def catmull_rom(pts, step=DENSE):
    """Centripetal Catmull-Rom through `pts` (N x 2), sampled about every `step` m."""
    P = np.asarray(pts, dtype=float)
    ext = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = [P[0]]
    for k in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[k - 1], ext[k], ext[k + 1], ext[k + 2]
        t0 = 0.0
        t1 = t0 + max(np.linalg.norm(p1 - p0), 1e-6) ** 0.5
        t2 = t1 + max(np.linalg.norm(p2 - p1), 1e-6) ** 0.5
        t3 = t2 + max(np.linalg.norm(p3 - p2), 1e-6) ** 0.5
        n = max(2, int(math.ceil(np.linalg.norm(p2 - p1) / step)))
        for t in np.linspace(t1, t2, n + 1)[1:]:
            a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
            a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
            a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
            b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
            b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
            out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    return np.array(out)


def resample(line, step):
    seg = np.hypot(*np.diff(line, axis=0).T)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    s = np.arange(0.0, cum[-1] + 1e-9, step)
    return np.stack([np.interp(s, cum, line[:, 0]), np.interp(s, cum, line[:, 1])], 1), s


def tangents(p):
    t = np.gradient(p, axis=0)
    return t / np.maximum(np.hypot(t[:, 0], t[:, 1]), 1e-9)[:, None]


def project(p, line):
    """Distance along `line` (N x 2) of the closest point to p, and the signed lateral offset (+ = left)."""
    a, b = line[:-1], line[1:]
    ab = b - a
    L2 = np.maximum((ab ** 2).sum(1), 1e-12)
    t = np.clip(((p - a) * ab).sum(1) / L2, 0, 1)
    q = a + ab * t[:, None]
    d = np.hypot(*(p - q).T)
    k = int(np.argmin(d))
    seg = np.hypot(*ab.T)
    s = float(np.concatenate([[0.0], np.cumsum(seg)])[k] + t[k] * seg[k])
    cross = ab[k, 0] * (p[1] - a[k, 1]) - ab[k, 1] * (p[0] - a[k, 0])
    return s, float(d[k]) * (1 if cross >= 0 else -1)


def masked_smooth(z, valid, step):
    """Running median then Gaussian over the valid stations; invalid ones carry the grade of the nearest FIT m."""
    n = len(z)
    zm = z.copy()
    h = max(1, int(round(MEDIAN / step / 2)))
    for i in range(n):
        if not valid[i]:
            continue
        w = z[max(0, i - h):i + h + 1][valid[max(0, i - h):i + h + 1]]
        zm[i] = np.median(w)
    r = int(math.ceil(3 * SIGMA / step))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) * step / SIGMA) ** 2)
    v = valid.astype(float)
    num = np.convolve(np.where(valid, zm, 0.0), k, mode="same")
    den = np.convolve(v, k, mode="same")
    out = np.where(den > 1e-6, num / np.maximum(den, 1e-6), np.nan)
    out[~valid] = np.nan
    # carry the grade over runs of invalid stations (portal ends)
    idx = np.nonzero(valid)[0]
    if not len(idx):
        raise SystemExit("railway: no measurable station")
    m = max(3, int(FIT / step))
    first, last = idx[0], idx[-1]
    if first > 0:
        a = idx[:m]
        g = np.polyfit(a * step, out[a], 1)
        out[:first] = np.polyval(g, np.arange(first) * step)
    if last < n - 1:
        a = idx[-m:]
        g = np.polyfit(a * step, out[a], 1)
        out[last + 1:] = np.polyval(g, np.arange(last + 1, n) * step)
    gaps = np.isnan(out)
    if gaps.any():
        out[gaps] = np.interp(np.nonzero(gaps)[0], idx, out[idx])
    return out


def ranges(mask, s):
    out, k, n = [], 0, len(mask)
    while k < n:
        if mask[k]:
            j = k
            while j + 1 < n and mask[j + 1]:
                j += 1
            out.append([float(s[k]), float(s[j])])
            k = j + 1
        else:
            k += 1
    return out


def build(check=False, terrain_meta=None):
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    terrain = Terrain(terrain_meta)
    streets = json.loads((OUT / "streets.json").read_text())
    roads = {r["id"]: r for r in streets["roads"]}
    bridges = json.loads((OUT / "bridges.json").read_text())["bridges"] if (OUT / "bridges.json").exists() else []
    portal = spec.get("portal")
    pf = pd = None
    if portal:
        pf = np.array(portal["face"], float)
        pd = np.array(portal["toward"], float) - pf
        pd /= np.linalg.norm(pd)

    tracks, lines, report = [], {}, []
    for tr in spec["tracks"]:
        dense = catmull_rom(tr["path"])
        p, s = resample(dense, STATION)
        inside = (p[:, 0] > terrain.x0 + EDGE) & (p[:, 0] < terrain.x1 - EDGE) & (p[:, 1] > terrain.y0 + EDGE) & (p[:, 1] < terrain.y1 - EDGE)
        if not inside.all():
            # the first run on the grid (a path may start off the map, as the tunnel does, and leave it again)
            a = int(np.argmax(inside))
            b = a + (int(np.argmin(inside[a:])) if not inside[a:].all() else len(p) - a)
            p, s = p[a:b], s[a:b] - s[a]
        zr = terrain.at(p[:, 0], p[:, 1])
        valid = np.ones(len(p), bool)
        out = {"id": tr["id"], "name": tr["name"]}
        if portal and portal["track"] == tr["id"]:
            u = (p - pf) @ pd
            valid &= u < -PORTAL_SKIP
            sf, _ = project(pf, p)
            out["tunnel"] = round(sf, 2)
        z = masked_smooth(zr, valid, STATION) + LIFT
        zones = []
        # level crossings
        for c in spec.get("crossings", []):
            road = roads.get(c["road"])
            if not road:
                print(f"railway: crossing {c['id']}: road {c['road']} not in streets.json")
                continue
            rl = np.array(road["path"], float)
            at = np.array(c["at"], float)
            near = np.hypot(*(p - at).T) < 60
            if not near.any():
                continue
            d = np.array([abs(project(q, rl)[1]) if near[i] else 1e9 for i, q in enumerate(p)])
            inz = d < road["width"] / 2 + CROSS_PAD
            if not inz.any():
                continue
            rng = ranges(inz, s)
            s0, s1 = min(r[0] for r in rng), max(r[1] for r in rng)
            zone = (s >= s0) & (s <= s1)
            zroad = terrain.at(p[:, 0], p[:, 1]) - RAIL_H + CROSS_UP
            w = np.clip(1 - np.maximum(s0 - s, s - s1) / CROSS_BLEND, 0, 1)
            w[zone] = 1
            z = z * (1 - w) + zroad * w
            zones.append({"kind": "crossing", "id": c["id"], "s": [round(s0, 2), round(s1, 2)]})
            c["_track"], c["_s"] = tr["id"], (s0, s1)
            report.append(f"crossing {c['id']}: {tr['id']} s {s0:.0f}..{s1:.0f} ({s1 - s0:.0f} m on the road, width {road['width']})")
        out["pts"] = [[round(float(a), 2), round(float(b), 2), round(float(c), 3)] for (a, b), c in zip(p, z)]
        out["zones"] = zones
        resid = (zr - z)[valid]
        report.append(f"track {tr['id']}: {s[-1]:.0f} m, {len(p)} stations, z {z.min():.2f}..{z.max():.2f}, "
                      f"terrain - tie top on the open bed: median {np.median(resid):+.3f}, p5 {np.percentile(resid, 5):+.2f}, p95 {np.percentile(resid, 95):+.2f}")
        tracks.append(out)
        lines[tr["id"]] = (p, s, tr)

    # branches: rails over the parent's long ties where the two centres are close
    for tr in spec["tracks"]:
        parent = tr.get("branch")
        if not parent or parent not in lines:
            continue
        p, s, _ = lines[tr["id"]]
        pp, ps, _ = lines[parent]
        lim = float(tr.get("shared", 3.6))
        offs = np.array([project(q, p)[1] for q in pp])          # branch centre seen from the parent (+ = left)
        mine = np.array([abs(project(q, pp)[1]) for q in p])
        share = mine < lim
        t_out = next(o for o in tracks if o["id"] == tr["id"])
        for r in ranges(share, s):
            t_out["zones"].append({"kind": "shared", "s": [round(r[0], 2), round(r[1], 2)]})
        # the branch's centre relative to the parent, where it is within `lim`
        pr = next(o for o in tracks if o["id"] == parent)
        sel = np.abs(offs) < lim
        # offs is the parent's distance to the branch line; its sign: branch left of the parent's travel?
        sign = []
        tp = tangents(pp)
        for i in np.nonzero(sel)[0]:
            sb, _ = project(pp[i], p)
            q = np.array([np.interp(sb, s, p[:, 0]), np.interp(sb, s, p[:, 1])])
            v = q - pp[i]
            sign.append((i, float(tp[i, 0] * v[1] - tp[i, 1] * v[0])))
        pr["branch"] = [[round(float(ps[i]), 2), round(float(np.copysign(abs(offs[i]), c)), 3)] for i, c in sign if abs(offs[i]) > 0.02]
        report.append(f"branch {tr['id']} off {parent}: shares ties over {sum(r[1] - r[0] for r in ranges(share, s)):.0f} m")

    out = {"gauge": spec["gauge"], "railH": RAIL_H, "tracks": tracks}

    if portal:
        p, s, _ = lines[portal["track"]]
        t = next(o for o in tracks if o["id"] == portal["track"])
        sf = t["tunnel"]
        zf = float(np.interp(sf, s, np.array([q[2] for q in t["pts"]])))
        crown = zf + portal["jamb"] + portal["width"] / 2
        top = crown + portal["ring"] + portal["aboveRing"] + portal["coping"]
        out["portal"] = {
            "id": portal["id"], "name": portal["name"], "track": portal["track"], "s": sf,
            "x": round(float(pf[0]), 2), "y": round(float(pf[1]), 2), "z": round(zf, 3),
            "dir": [round(float(pd[0]), 5), round(float(pd[1]), 5)],
            "width": portal["width"], "jamb": portal["jamb"], "ring": portal["ring"], "crown": round(crown, 3), "top": round(top, 3),
            "wallHalf": portal["wallHalf"], "coping": portal["coping"], "thick": portal["thick"], "depth": round(sf, 2),
            "material": portal.get("material", "stone"),
        }
        # the terrain must be floor in front of the face and over the crown behind the headwall (data/terrain_patches.json)
        nrm = np.array([pd[1], -pd[0]])
        bad = []
        for u in np.arange(-6, 0, 0.5):
            for v in np.arange(-portal["width"] / 2 + 0.3, portal["width"] / 2 - 0.3, 0.5):
                q = pf + u * pd + v * nrm
                g = float(terrain.at(q[0], q[1]))
                if g > zf + 0.15:
                    bad.append(f"floor ({q[0]:.1f}, {q[1]:.1f}) {g - zf:+.2f}")
        # cover: along the bore (curved: the track's stations from behind the headwall to the map edge), across the vault
        zt = np.array([q[2] for q in t["pts"]])
        tg = tangents(p)
        cover = (1e9, None)
        for i in np.nonzero(s <= sf - portal["thick"])[0]:
            cz = zt[i] + portal["jamb"] + portal["width"] / 2
            nv = np.array([-tg[i, 1], tg[i, 0]])
            for v in np.arange(-portal["width"] / 2 - 0.8, portal["width"] / 2 + 0.81, 0.4):
                q = p[i] + v * nv
                c = float(terrain.at(q[0], q[1])) - cz
                if c < cover[0]:
                    cover = (c, (float(q[0]), float(q[1]), float(sf - s[i])))
                if c < 0.8:
                    bad.append(f"cover ({q[0]:.1f}, {q[1]:.1f}) {c:+.2f} over the crown")
        if cover[1]:
            x, y, u = cover[1]
            report.append(f"bore {portal['id']}: {sf:.0f} m from the face to the map edge, grade {100 * (zt[0] - zf) / sf:+.2f} % "
                          f"(northward), cover over the crown min {cover[0]:.2f} m at ({x:.0f}, {y:.0f}), {u:.0f} m in")
        report.append(f"portal {portal['id']}: tie top {zf:.2f}, crown {crown:.2f}, coping {top:.2f}, "
                      f"terrain checks {'ok' if not bad else str(len(bad)) + ' bad: ' + '; '.join(bad[:6])}")

    crossings = []
    for c in spec.get("crossings", []):
        if "_s" not in c:
            continue
        s0, s1 = c["_s"]
        crossings.append({"id": c["id"], "name": c["name"], "track": c["_track"], "s": [round(s0, 2), round(s1, 2)],
                          "surface": c.get("surface", "timber")})
    out["crossings"] = crossings

    over = []
    for b in bridges:
        bl = np.array([q[:2] for q in b["path"]], float)
        bz = np.array([q[2] for q in b["path"]], float)
        for tid, (p, s, _) in lines.items():
            hit = seg_cross(bl, p)
            if hit is None:
                continue
            i, ta, j, tb = hit
            x, y = bl[i] + (bl[i + 1] - bl[i]) * ta
            deck = bz[i] + (bz[i + 1] - bz[i]) * ta
            zt = next(o for o in tracks if o["id"] == tid)["pts"]
            ztrack = zt[j][2] + (zt[j + 1][2] - zt[j][2]) * tb
            clear = deck - DECK_T - (ztrack + RAIL_H)
            over.append({"id": b["id"], "name": b["name"], "track": tid, "s": round(float(s[j] + (s[j + 1] - s[j]) * tb), 1),
                         "x": round(float(x), 2), "y": round(float(y), 2), "deck": round(float(deck), 2), "clearance": round(float(clear), 2)})
            report.append(f"over {tid}: {b['name'] or b['id']} at ({x:.0f}, {y:.0f}), {clear:.1f} m clear of the rails")
    out["over"] = over

    for r in report:
        print("railway:", r)
    if not check:
        (OUT / "railway.json").write_text(json.dumps(out, separators=(",", ":")) + "\n")
        print("wrote", OUT / "railway.json")
    return out


def seg_cross(a, b):
    """First crossing of polylines a and b: (i, t along a's segment i, j, t along b's segment j) or None."""
    for i in range(len(a) - 1):
        p, r = a[i], a[i + 1] - a[i]
        for j in range(len(b) - 1):
            q, s = b[j], b[j + 1] - b[j]
            den = r[0] * s[1] - r[1] * s[0]
            if abs(den) < 1e-12:
                continue
            w = q - p
            t = (w[0] * s[1] - w[1] * s[0]) / den
            u = (w[0] * r[1] - w[1] * r[0]) / den
            if 0 <= t <= 1 and 0 <= u <= 1:
                return i, t, j, u
    return None


def main(terrain_meta=None):
    """`terrain_meta`: build_terrain.main()'s terrain block (build_all writes meta.json last), else meta.json's."""
    return build(check="--check" in sys.argv, terrain_meta=terrain_meta)


if __name__ == "__main__":
    main()
