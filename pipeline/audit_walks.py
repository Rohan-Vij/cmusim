"""Audit how even the walked and driven ground is: sidewalks, campus walks, crosswalks, squares, roads and kerbs.

Every strip of walkable paving in the final ground (ground_model.py: OSM cover with the landscape surfaces on top) gets
its centre line from the paving's own shape, whatever authored it; roads use the streets.json centre lines. Each line is
cut into pieces of up to PIECE m and the terrain under it is measured on the triangles the app draws:

  bump      height along the line minus a smooth profile (bends longer than about SMOOTH m pass): rms and 95th percentile
  kink      largest change of grade between one metre and the next (0.10 = 10 cm per m)
  cross     cross slope between the edges (95th percentile and median, absolute)
  crown     95th percentile of what is left across the walk after the cross slope (it is not flat from edge to edge)
  twist     how fast the cross slope changes along the way (95th percentile, per m)
  grade     mean longitudinal grade (what is a hill stays a hill: listed, never a fault)
  noticed   pieces with something a walker would notice: a step (more than 3 cm off the smooth line within a metre) or a
            visible tilt (cross slope over 5 %); the other limits (LIMIT) are stricter
  kerb      sidewalk height KERB_WALK m behind the kerb minus the road KERB_ROAD m in front of it, away from the drops
  square    squares (paving wider than 9 m): rms and 95th percentile against a gentle surface, slope

The surface measured is what is seen: beside a kerb the drawn kerb (gutter, top and the back that runs down to the walk,
src/landscape/streets.ts buildCurb) covers the first metre of the walk. `--kerb level` measures the kerb with its back
carried level to the walk instead of the old one that slopes down over 0.85 m.

Stations on stairs, ramps, bridge decks and inside buildings are left out: those are real breaks. So are stations at a
modelled wall, and where the lidar itself climbs more than CLIFF within a metre and a half (listed as `cliff`).

  uv run python audit_walks.py                         summary per class and region, the worst places
  uv run python audit_walks.py --terrain <file.bin>    measure another float32 terrain on the same lines
  uv run python audit_walks.py --compare <file.bin>    that terrain (before) next to the built one (after)
  uv run python audit_walks.py --near x y r            the pieces within r m
  uv run python audit_walks.py --json <path>           every piece with its numbers
"""
import argparse
import json
from pathlib import Path

import numpy as np
import shapely
from scipy import ndimage as ndi
from scipy.linalg import solveh_banded

import ground_model as gm
import rasters
from config import OUT

PIECE, STEP, SMOOTH = 16.0, 0.5, 9.0
KERB_WALK, KERB_ROAD = 1.1, 0.7
CLIFF = 0.75
# a piece is a fault when any of these is passed
LIMIT = {"bump95": 0.03, "kink": 0.06, "cross95": 0.05, "crown95": 0.03, "twist95": 0.03}


def smooth_profile(z, ok, step=STEP, length=SMOOTH):
    """Penalised least squares (second differences): waves shorter than `length` go, longer ones and grades stay."""
    n = len(z)
    if n < 5:
        return np.poly1d(np.polyfit(np.arange(n)[ok], z[ok], 1))(np.arange(n)) if ok.sum() > 1 else z.copy()
    lam = (length / (2 * np.pi * step)) ** 4
    ab = np.zeros((3, n))   # upper banded of lam * D2'D2 + W
    main = np.full(n, 6.0)
    main[[0, -1]], main[[1, -2]] = 1.0, 5.0
    o1 = np.full(n - 1, -4.0)
    o1[[0, -1]] = -2.0
    ab[2], ab[1, 1:], ab[0, 2:] = lam * main + np.where(ok, 1.0, 1e-6), lam * o1, lam
    return solveh_banded(ab, np.where(ok, z, 0.0) * 1.0 + np.where(ok, 0.0, 1e-6 * np.nan_to_num(z)))


def p95(a):
    return float(np.percentile(np.abs(a), 95)) if len(a) else 0.0


class Audit:
    def __init__(self, model=None, window=None):
        self.m = m = model or gm.GroundModel()
        self.window = window          # (x0, y0, x1, y1): only the lines that have a point in it
        skip = [g.buffer(0.8) for g in m.stairs + m.ramps] + m.decks + [g.buffer(0.3) for g in m.buildings]
        walls = [shapely.LineString(l["path"]).buffer(l["width"] / 2 + 0.6) for l in m.walls if len(l["path"]) > 1]
        self.skip = gm.burn([(g, 1) for g in skip + walls]).astype(bool)
        self.lines = []   # {"cls", "p", "hw", "name"}
        for p, hw in self._runs(gm.centrelines(m.kind == gm.WALK)):
            j, i = gm.cell_of(p[:, 0], p[:, 1])
            fid = np.bincount(m.fid[j, i]).argmax()
            _, cls, sid = m.feats[fid - 1] if fid else (None, "?", None)
            k = np.bincount(m.kind[j, i], minlength=6)
            if k[gm.WALK] < 0.6 * len(p):
                continue
            mid = p[len(p) // 2]
            side = cls == "sidewalk" or (sid and "walk" in sid and self._kerbed(mid))
            self.lines.append({"cls": "sidewalk" if side else "path", "p": p, "hw": np.maximum(hw - 0.15, 0.3),
                               "name": f"{sid or cls}"})
        for r, ln in zip(m.roads, m.road_lines):
            self.lines.append({"cls": "road", "p": self._stations(ln), "hw": r["width"] / 2 - 0.6, "name": r["name"] or r["cls"]})
        for c in m.S["crosswalks"] + m.L["crosswalks"]:
            ln = shapely.LineString([c["a"], c["b"]])
            if ln.length > 2:
                self.lines.append({"cls": "crosswalk", "p": self._stations(ln), "hw": c.get("width", 3.0) / 2 - 0.2, "name": "crosswalk"})
        self.lines = [l for l in self.lines if self._in(*l["p"].T).any()]
        for l in self.lines:
            l["n"] = gm.normals(l["p"])
            l["hw"] = np.broadcast_to(l["hw"], len(l["p"])).astype(float)
        self._pieces()
        self._squares()
        self._kerbs()

    def _in(self, x, y):
        if self.window is None:
            return np.ones(np.shape(x), bool)
        x0, y0, x1, y1 = self.window
        return (x > x0) & (x < x1) & (y > y0) & (y < y1)

    def _kerbed(self, p):
        if not hasattr(self, "_kt"):
            self._kt = shapely.STRtree([shapely.LineString(c["path"]) for c in self.m.S["curbs"]])
        return len(self._kt.query(shapely.Point(p), predicate="dwithin", distance=4.0)) > 0

    def _runs(self, lines):
        """The lines cut at stairs, walls and the like: the ground on both sides of a flight is not one profile."""
        for p, hw in lines:
            ok = ndi.binary_closing(~self.skip[gm.cell_of(*p.T)], iterations=1, border_value=1)
            lab, n = ndi.label(ok)
            for k in range(1, n + 1):
                w = np.flatnonzero(lab == k)
                if len(w) >= 8:
                    yield p[w], hw[w]

    @staticmethod
    def _stations(ln):
        n = max(int(round(ln.length / STEP)), 4)
        return shapely.get_coordinates(shapely.line_interpolate_point(ln, np.linspace(0, ln.length, n + 1)))

    def _pieces(self):
        """Fixed stations: (piece id, positions across the walk)."""
        m = self.m
        course = gm.burn([(m.course, 1)]).astype(bool)
        self.kerbs = gm.Kerbs(m.S["curbs"])
        self.pieces = []
        for k, l in enumerate(self.lines):
            n = len(l["p"])
            size = max(int(round(n / max(np.ceil(n * STEP / PIECE), 1))), 1)
            off = np.linspace(-1, 1, 7)[None, :] * l["hw"][:, None]
            l["x"], l["y"] = l["p"][:, :1] + l["n"][:, :1] * off, l["p"][:, 1:] + l["n"][:, 1:] * off
            j, i = gm.cell_of(l["x"], l["y"])
            l["ok"] = ~self.skip[j, i]
            l["race"] = course[j, i].any(1)
            for a in range(0, n, size):
                b = min(a + size, n)
                if b - a < min(8, n):
                    continue
                c = l["p"][(a + b) // 2]
                if not self._in(*c):
                    continue
                self.pieces.append({"line": k, "a": a, "b": b, "cls": l["cls"], "name": l["name"], "x": round(float(c[0]), 1),
                                    "y": round(float(c[1]), 1), "len": round((b - a) * STEP, 1), "hw": float(np.median(l["hw"][a:b])),
                                    "region": m.region(*c), "race": bool(l["race"][a:b].mean() > 0.3)})
        # stations covered by a drawn kerb
        W = [l for l in self.lines if l["cls"] in ("sidewalk", "path")]
        c, s, u = self.kerbs.locate(np.concatenate([l["x"] for l in W]), np.concatenate([l["y"] for l in W]), 1.05)
        on = (c >= 0) & (u > -0.4)
        u = np.maximum(u, 0.17)          # the walk's edge is the kerb's top, not its face
        self.kerb_on, self.kerb_frame, self.kerb_u = on, self.kerbs.frame(c[on], s[on]), u[on]
        self.kerb_lines, a = {}, 0
        for l in W:
            self.kerb_lines[id(l)] = (a, a + len(l["x"]))
            a += len(l["x"])
        for p in self.pieces:
            if p["cls"] != "road":
                p["street"] = m.street(p["x"], p["y"])

    def _squares(self):
        """Windows of 6 m on paving that is wider than 9 m."""
        m = self.m
        D = ndi.distance_transform_edt((m.kind == gm.WALK)[::2, ::2]) * 2 * gm.FINE      # half resolution: memory
        s = int(6 / gm.FINE)
        self.windows = []
        for j in range(s // 2, gm.NYF - s // 2, s // 2):
            for i in np.flatnonzero(D[j // 2, s // 4::s // 4] > 3.6) * (s // 2) + s // 2:
                x, y = rasters.X0 + (i + 0.5) * gm.FINE, rasters.Y0 + (j + 0.5) * gm.FINE
                if not self._in(x, y):
                    continue
                gx, gy = np.meshgrid(x + np.arange(-2.5, 2.6, 0.5), y + np.arange(-2.5, 2.6, 0.5))
                q = gm.cell_of(gx, gy)
                if self.skip[q].mean() < 0.1:
                    self.windows.append((x, y, gx, gy, ~self.skip[q], m.region(x, y)))

    def _kerbs(self):
        """Stations along the kerbs, away from the drops, with road on the left and walk on the right."""
        m = self.m
        W, R = [], []
        for c in m.S["curbs"]:
            ln = shapely.LineString(c["path"])
            p = self._stations(ln)
            n = gm.normals(p)   # left = the road
            s = np.linspace(0, ln.length, len(p))
            keep = np.ones(len(p), bool)
            for a, b, _ in c.get("drops", []):
                keep &= (s < a - 1.8) | (s > b + 1.8)
            w, r = p - n * KERB_WALK, p + n * KERB_ROAD
            keep &= (m.kind[gm.cell_of(*w.T)] == gm.WALK) & (m.kind[gm.cell_of(*r.T)] == gm.ROAD) & ~self.skip[gm.cell_of(*w.T)] & self._in(*p.T)
            W.append(np.column_stack([p, w])[keep][::2])
            R.append(r[keep][::2])
        self.kw, self.kr = np.concatenate(W), np.concatenate(R)
        self.kreg = np.array([m.region(*p[:2]) for p in self.kw])

    # -------------------------------------------------------------------------------------- measuring
    def measure(self, h, level=False):
        """[{piece + numbers}], the squares and the kerb heights on terrain `h` [NY][NX]; `level`: which kerb is drawn."""
        drawn = np.full(self.kerb_on.shape, np.nan)
        drawn[self.kerb_on] = self.kerbs.top(h, self.kerb_frame, self.kerb_u, level)
        out = []
        per = []
        for l in self.lines:
            z, ok = gm.height(h, l["x"], l["y"]), l["ok"]
            if id(l) in self.kerb_lines:
                z = np.fmax(z, drawn[slice(*self.kerb_lines[id(l)])])
            c, okc = z[:, 2:5].mean(1), ok[:, 2:5].all(1)
            f = smooth_profile(c, okc)
            g = np.zeros(len(c))
            g[2:] = (c[2:] - c[:-2]) / (2 * STEP)
            kink = np.zeros(len(c))
            kink[2:-2] = np.abs((c[4:] - c[2:-2]) - (c[2:-2] - c[:-4])) / (2 * STEP)
            okk = okc.copy()
            okk[2:] &= okc[:-2]
            okk[:-2] &= okc[2:]
            t = np.linspace(-1, 1, 7)
            okx = ok.all(1)
            half = (z * t).sum(1) / (t * t).sum()        # height at the edge over the middle
            cross = half / np.maximum(l["hw"], 0.3)
            crown = np.abs(z - z.mean(1)[:, None] - half[:, None] * t).max(1)
            tw = np.zeros(len(c))
            tw[2:-2] = (cross[4:] - cross[:-4]) / (4 * STEP)
            raw_cliff = np.abs(kink) > CLIFF
            res = np.where(okc, c - f, 0.0)
            step = ndi.maximum_filter1d(res, 3) - ndi.minimum_filter1d(res, 3)
            per.append((c - f, step, okc, kink, okk & ~raw_cliff, cross, crown, okx, tw, g, c))
        for p in self.pieces:
            res, step, okc, kink, okk, cross, crown, okx, tw, g, c = (v[p["a"]:p["b"]] for v in per[p["line"]])
            q = dict(p)
            q["valid"] = float(okc.mean())
            q["bump"] = float(np.sqrt(np.mean(res[okc] ** 2))) if okc.any() else 0.0
            q["bump95"], q["kink"] = p95(res[okc]), float(kink[okk].max()) if okk.any() else 0.0
            q["cross50"], q["cross95"] = float(np.median(np.abs(cross[okx]))) if okx.any() else 0.0, p95(cross[okx])
            q["crown95"], q["twist95"] = p95(crown[okx]), p95(tw[okx])
            q["step"] = float(step[okc].max()) if okc.any() else 0.0
            q["notice"] = q["step"] > 0.03 or (p["cls"] in ("sidewalk", "path") and q["cross95"] > 0.05)
            q["grade"] = float((c[-1] - c[0]) / max((len(c) - 1) * STEP, 0.5))
            if p["cls"] in ("road", "crosswalk"):   # crowned on purpose, and a crosswalk lies on the road's own grade
                q["score"] = q["bump95"] / 0.03 + max(q["kink"] - 0.04, 0) / 0.05
            else:
                q["score"] = (q["bump95"] / 0.03 + max(q["kink"] - 0.04, 0) / 0.05 + max(q["cross95"] - 0.03, 0) / 0.03
                              + q["crown95"] / 0.03 + q["twist95"] / 0.03)
            q["score"] *= min(q["len"] / 8, 1.0) ** 0.5
            lim = {k: v for k, v in LIMIT.items() if p["cls"] in ("sidewalk", "path") or k in ("bump95", "kink")}
            q["fault"] = any(q[k] > v for k, v in lim.items())
            out.append(q)
        sq = []
        for x, y, gx, gy, ok, reg in self.windows:
            z = gm.height(h, gx, gy)
            u, v = gx - x, gy - y
            A = np.column_stack([np.ones(ok.sum()), u[ok], v[ok]])
            co, *_ = np.linalg.lstsq(A, z[ok], rcond=None)
            r = z[ok] - A @ co
            sq.append({"x": x, "y": y, "region": reg, "rms": float(np.sqrt(np.mean(r ** 2))), "r95": p95(r), "slope": float(np.hypot(*co[1:]))})
        rise = gm.height(h, self.kw[:, 2], self.kw[:, 3]) - gm.height(h, *self.kr.T)
        k, q, _ = self.kerbs.locate(self.kw[:, 0], self.kw[:, 1], 0.5)
        ridge = self.kerbs.top(h, self.kerbs.frame(k, q), np.full(len(k), 0.16), level) - gm.height(h, self.kw[:, 2], self.kw[:, 3])
        return out, sq, rise, ridge


def table(a, res, label):
    out, sq, rise, ridge = res
    cm = lambda v: f"{100 * v:6.1f}"
    print(f"\n== {label}")
    print("class      region    pieces   km   faulty  noticed  bump rms/p95 cm   kink cm/m p50/p95   cross % p50/p95   crown p95   twist p95")
    for cls in ("sidewalk", "path", "crosswalk", "road"):
        for reg in ("tepper", "campus", "streets"):
            P = [p for p in out if p["cls"] == cls and p["region"] == reg and p["valid"] > 0.5]
            if not P:
                continue
            w = np.array([p["len"] for p in P])
            col = lambda k: np.array([p[k] for p in P])
            wp = lambda k, q: np.interp(q, np.cumsum(w[np.argsort(col(k))]) / w.sum(), np.sort(col(k)))
            print(f"{cls:10} {reg:8} {len(P):6} {w.sum() / 1000:5.1f} {100 * (w * col('fault')).sum() / w.sum():6.0f} % {100 * (w * col('notice')).sum() / w.sum():6.0f} %  "
                  f"{cm(np.sqrt((w * col('bump') ** 2).sum() / w.sum()))} {cm(wp('bump95', .95))}      {cm(wp('kink', .5))} {cm(wp('kink', .95))}     "
                  f"{cm(wp('cross50', .5))} {cm(wp('cross95', .95))}     {cm(wp('crown95', .95))}     {cm(wp('twist95', .95))}")
    for reg in ("tepper", "campus", "streets"):
        S = [s for s in sq if s["region"] == reg]
        if S:
            print(f"square     {reg:8} {len(S):6} windows: rms {cm(np.median([s['rms'] for s in S]))} (p95 {cm(np.percentile([s['rms'] for s in S], 95))}) cm, "
                  f"slope p50 {cm(np.median([s['slope'] for s in S]))} p95 {cm(np.percentile([s['slope'] for s in S], 95))} %")
    for reg in ("tepper", "campus", "streets"):
        k = a.kreg == reg
        if k.any():
            r = rise[k]
            print(f"kerb       {reg:8} {k.sum():6} m: walk over road p5/p50/p95 {cm(np.percentile(r, 5))} {cm(np.median(r))} {cm(np.percentile(r, 95))} cm; "
                  f"0.08-0.25 m: {100 * np.mean((r > .08) & (r < .25)):.0f} %; walk below road: {100 * np.mean(r < 0):.0f} %; "
                  f"kerb ridge over the walk p50/p95 {cm(np.median(ridge[k]))} {cm(np.percentile(ridge[k], 95))} cm")


def show(p):
    return (f"{p['cls']:9} ({p['x']:7.1f},{p['y']:7.1f}) {p['region']:7} len {p['len']:4.0f} w {2 * p['hw']:4.1f}  score {p['score']:5.1f}  bump95 {100 * p['bump95']:5.1f}  "
            f"kink {100 * p['kink']:5.1f}  cross50/95 {100 * p['cross50']:4.1f}/{100 * p['cross95']:5.1f}  crown {100 * p['crown95']:4.1f}  twist {100 * p['twist95']:4.1f}  "
            f"grade {100 * p['grade']:5.1f}{'  RACE' if p['race'] else ''}  {p['name']}{' / ' + p['street'] if p.get('street') else ''}")


def read_terrain(path):
    return np.fromfile(path, "<f4").reshape(rasters.NY, rasters.NX)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--terrain", default=str(OUT / "terrain.bin"))
    ap.add_argument("--compare")
    ap.add_argument("--kerb", default="slope", choices=("slope", "level"))
    ap.add_argument("--window", nargs=4, type=float, metavar=("X0", "Y0", "X1", "Y1"))
    ap.add_argument("--near", nargs=3, type=float)
    ap.add_argument("--worst", type=int, default=20)
    ap.add_argument("--noticed", action="store_true", help="list the pieces a walker would notice")
    ap.add_argument("--json")
    args = ap.parse_args()
    a = Audit(window=args.window)
    new = a.measure(read_terrain(args.terrain), args.kerb == "level")
    if args.compare:
        old = a.measure(read_terrain(args.compare))
        table(a, old, f"before ({args.compare})")
    table(a, new, "now" if not args.compare else "after")
    rows = new[0]
    if args.noticed:
        for k, p in sorted(enumerate(rows), key=lambda q: -q[1]["score"]):
            if p["notice"] and p["valid"] > 0.5:
                print(f"{'tilt' if p['cross95'] > .05 else ''}{'+step %.1f' % (100 * p['step']) if p['step'] > .03 else ''}".ljust(16), show(p))
        return
    if args.near:
        x, y, r = args.near
        for k, p in enumerate(rows):
            if np.hypot(p["x"] - x, p["y"] - y) < r:
                if args.compare:
                    print("  before", show(old[0][k]))
                print("        ", show(p))
        return
    base = old[0] if args.compare else rows
    for reg in ("tepper", "campus", "streets"):
        order = sorted((k for k, p in enumerate(base) if p["region"] == reg and p["valid"] > 0.5), key=lambda k: -base[k]["score"])
        print(f"\nworst places, {reg}")
        for k in order[:args.worst]:
            print("  " + show(base[k]) + (f"\n      -> {show(rows[k])}" if args.compare else ""))
    if args.json:
        Path(args.json).write_text(json.dumps({"pieces": rows, "squares": new[1]}))


if __name__ == "__main__":
    main()
