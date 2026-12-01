"""Pass 4 (fixes after review): lidar/OSM -> src/p4_spec.json. Re-runnable.

    cd pipeline && uv run python ../blender/reference/gates_hillman/src/extract_p4.py

Reads massing_spec.json (pass 1) and writes overrides that massing.py / facades.py merge in (see p4.py):
  * gates_roof   clean rooftop: per lidar layer (>= 36.1 / 37.6 / 39.25) at most a few rotated boxes snapped to the
                 Gates facade grid (u = 75 deg along the west face, v = 165 deg along the north face). Replaces the
                 raster-stepped M_Gates_Roof_* blobs (review defect 5).
  * lightwell    the open shaft at the 31 m lip (rect in the facade frame, from DSM cells < 30), the M_Gates_Main hole
                 (= lip rect + LIP_W), the sloped collar lip, the 18.3 landings (review defect 3).
  * podium       the SW concrete garage base whose roof is the 3.8-4.1 lidar deck (review defect 1).
  * ramp         the sloped strip along the Gates SW face (lidar ledge 11.7 -> 18.4) as a glazed ramp enclosure.
  * tip          the south tip of Gates (main + SW wing) south of the cut line; below SOFFIT it is cut back to a
                 recessed concrete base (base polygon = tip inset BASE_INSET) with columns on the free edge.
  * north_low    the low planted roof against the Gates north wall (lidar 11.3-11.9 over the 8.2 courtyad grade).
"""
import json
import sys
from pathlib import Path

import numpy as np
import shapely
from scipy import ndimage
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "pipeline"))
from osm import OsmData  # noqa: E402

ref = json.loads((HERE.parent / "ref.json").read_text())
spec = json.loads((HERE / "massing_spec.json").read_text())
P = np.array(ref["points"]).reshape(-1, 3)
dsm, dem = ref["dsm"], ref["dem"]
DSM = np.array(dsm["z"]).reshape(dsm["ny"], dsm["nx"])
DEM = np.array(dem["z"]).reshape(dem["ny"], dem["nx"])
GX1, GY1 = np.meshgrid(dsm["x0"] + np.arange(dsm["nx"]) + 0.5 * 0, dsm["y0"] + np.arange(dsm["ny"]))  # cell centres
# (ref.json grids: value j,i is the cell whose centre is x0 + i, y0 + j; same convention as verify_against_lidar)

osm = OsmData()
gates = osm.relation_polygon(osm.rels[21724637])
TIER = {t["name"]: t for t in spec["tiers"]}
g_main = Polygon(TIER["M_Gates_Main"]["rings"][0])          # outer ring only (the hole is redefined here)
g_sw = Polygon(TIER["M_Gates_SWWing"]["rings"][0])
Z_ROOF = TIER["M_Gates_Main"]["top"]                          # 35.38

# ---- facade frame (u along the west face, 75 deg; v along 165 deg) -------------------------------------------------
TH = np.radians(75.3)
C_, S_ = np.cos(TH), np.sin(TH)
to_uv = lambda x, y: (x * C_ + y * S_, -x * S_ + y * C_)
to_xy = lambda u, v: (u * C_ - v * S_, u * S_ + v * C_)


def rect_uv(ua, ub, va, vb):
    return Polygon([to_xy(ua, va), to_xy(ub, va), to_xy(ub, vb), to_xy(ua, vb)])


def ring(p, nd=3):
    p = shapely.geometry.polygon.orient(p, 1.0)
    return [[round(x, nd), round(y, nd)] for x, y in list(p.exterior.coords)[:-1]]


# ---- 0.5 m max-z raster of raw returns, resampled in the facade frame ---------------------------------------------------
RES = 0.5
k = (P[:, 0] > 40) & (P[:, 0] < 126) & (P[:, 1] > -220) & (P[:, 1] < -100)
U, V = to_uv(P[k, 0], P[k, 1])
u0, v0 = U.min(), V.min()
NU, NV = int((U.max() - u0) / RES) + 1, int((V.max() - v0) / RES) + 1
Rm = np.full((NV, NU), -99.0)
np.maximum.at(Rm, (((V - v0) / RES).astype(int), ((U - u0) / RES).astype(int)), P[k, 2])
R = np.where(Rm > -98, Rm, np.nan)
CU = u0 + (np.arange(NU) + 0.5) * RES
CV = v0 + (np.arange(NV) + 0.5) * RES
GU, GV = np.meshgrid(CU, CV)
GXr, GYr = to_xy(GU, GV)
inside_main = shapely.contains_xy(g_main.buffer(-0.9), GXr, GYr)


def max_rect(M):
    h = np.zeros(M.shape[1], int)
    best = (0, 0, 0, 0, 0)
    for j in range(M.shape[0]):
        h = np.where(M[j], h + 1, 0)
        st = []
        for i in range(M.shape[1] + 1):
            cur = h[i] if i < M.shape[1] else 0
            start = i
            while st and st[-1][1] >= cur:
                s, hh = st.pop()
                if hh * (i - s) > best[0]:
                    best = (hh * (i - s), j - hh + 1, j + 1, s, i)
                start = s
            st.append((start, cur))
    return best


# ---- lightwell -----------------------------------------------------------------------------------------------------------
# open shaft below the lip: DSM cells < 30 in the lightwell box -> bounding rect in the facade frame (cell = 1 m)
lw = []
for j in range(dsm["ny"]):
    for i in range(dsm["nx"]):
        x, y = dsm["x0"] + i, dsm["y0"] + j
        if 66 <= x <= 77 and -187 <= y <= -174 and DSM[j, i] < 30:
            lw.append((x, y))
lw = np.array(lw)
cellu = unary_union([box(x - .5, y - .5, x + .5, y + .5) for x, y in lw])
mrr = list(cellu.minimum_rotated_rectangle.exterior.coords)[:4]
# the shaft is NOT on the facade grid: its own axis (minimum rotated rectangle of the open cells), trimmed 0.4 m
# (edge cells are mixed - their max return is the collar); the trimmed rect is the 31 m lip line
e1 = np.subtract(mrr[1], mrr[0]); e2 = np.subtract(mrr[3], mrr[0])
L1, L2 = np.linalg.norm(e1), np.linalg.norm(e2)
if L1 < L2:
    mrr = [mrr[1], mrr[2], mrr[3], mrr[0]]
    e1, e2, L1, L2 = e2, -np.subtract(mrr[0], mrr[3]) if False else np.subtract(mrr[3], mrr[0]), L2, L1
e1, e2 = np.subtract(mrr[1], mrr[0]), np.subtract(mrr[3], mrr[0])
L1, L2 = np.linalg.norm(e1), np.linalg.norm(e2)
a1, a2 = e1 / L1, e2 / L2
o = np.array(mrr[0]) + (a1 + a2) * 0.4
L1, L2 = L1 - 0.8, L2 - 0.8
lw_rect = lambda s0, s1, t0, t1: Polygon([tuple(o + a1 * s0 + a2 * t0), tuple(o + a1 * s1 + a2 * t0),
                                          tuple(o + a1 * s1 + a2 * t1), tuple(o + a1 * s0 + a2 * t1)])
LIP_W = 1.6          # horizontal run of the sloped lip (31.0 -> 37.3); lidar grades 37.4 -> 36.3 -> 33 -> 31 over ~1.5 m
LIP_Z, COLLAR_Z = 31.0, 37.35
lip_poly = lw_rect(0, L1, 0, L2)
hole_poly = lw_rect(-LIP_W, L1 + LIP_W, -LIP_W, L2 + LIP_W)
land = []
for (x, y) in lw:
    j, i = int(y - dsm["y0"]), int(x - dsm["x0"])
    if 17.8 < DSM[j, i] < 19.6:
        land.append(np.dot(np.array((x, y)) - o, a1))
landings = []
if land:
    land = np.array(land)
    lo_, hi_ = land[land < L1 / 2], land[land >= L1 / 2]
    if len(lo_):
        landings.append({"ring": ring(lw_rect(0, min(lo_.max() + 0.5, L1 / 2 - 1.0), 0, L2)), "top": 18.3})
    if len(hi_):
        landings.append({"ring": ring(lw_rect(max(hi_.min() - 0.5, L1 / 2 + 1.0), L1, 0, L2)), "top": 18.3})
LIP = (round(L1, 2), round(L2, 2))
floor_z = float(np.percentile([DSM[int(y - dsm["y0"]), int(x - dsm["x0"])] for x, y in lw
                               if DSM[int(y - dsm["y0"]), int(x - dsm["x0"])] < 5], 50))
print("lightwell lip rect (L1,L2):", [round(v, 2) for v in LIP], "landings", len(landings), "floor", floor_z)

# ---- clean rooftop (gates main) ------------------------------------------------------------------------------------------
LAYERS = [36.1, 37.6, 39.25]
roof = []
excl = hole_poly.buffer(0.3)
in_excl = shapely.contains_xy(excl, GXr, GYr)
for li, zlo in enumerate(LAYERS):
    zhi = LAYERS[li + 1] if li + 1 < len(LAYERS) else 99
    M = inside_main & (R >= zlo) & ~in_excl
    M = ndimage.binary_closing(M, iterations=1) & inside_main & ~in_excl
    M = ndimage.binary_opening(M, iterations=2)
    lab, n = ndimage.label(M)
    rects = []
    for c in range(1, n + 1):
        Cm = lab == c
        area = Cm.sum() * RES * RES
        if area < 4.0:
            continue
        # the collar ring around the lightwell needs more pieces than a penthouse
        cx, cy = GXr[Cm].mean(), GYr[Cm].mean()
        near_lw = hole_poly.centroid.distance(shapely.Point(cx, cy)) < 12 and li == 0
        maxn = 8 if near_lw else 4
        Mc, got, tot = Cm.copy(), 0, Cm.sum()
        for _ in range(maxn):
            a, j0, j1, i0, i1 = max_rect(Mc)
            if a * RES * RES < (3.0 if near_lw else 4.0) or got >= 0.94 * tot:
                break
            Mc[j0:j1, i0:i1] = False
            got += a
            sub = np.zeros_like(Cm)
            sub[j0:j1, i0:i1] = True
            own = sub & (R >= zlo) & (R < zhi)
            # own-layer returns set the top; a box that is mostly under a higher layer stays just below that layer
            top = float(np.nanmedian(R[own])) if own.sum() >= 0.25 * sub.sum() else zhi - 0.15
            rects.append({"ring": ring(rect_uv(CU[i0] - RES / 2, CU[i1 - 1] + RES / 2, CV[j0] - RES / 2, CV[j1 - 1] + RES / 2)),
                          "top": round(top, 2), "area": round(a * RES * RES, 1), "comp": int(c)})
    roof.append({"layer": li, "zlo": zlo, "rects": rects})
    print(f"roof layer {li} (>= {zlo}): {len(rects)} boxes, tops {[r['top'] for r in rects]}")

# ---- south tip, podium, ramp ---------------------------------------------------------------------------------------------
SOFFIT = 11.0          # L4 slab underside: Street View (70,-232) Sep 2023 - concrete base + recessed storey, soffit ~1/3 up
BASE_INSET = 2.5       # depth of the cantilever over the recessed base (deep soffit in the pano; 2.5 keeps a base under the SW wing)
cut_a, cut_b = np.array((57.0, -196.0)), np.array((86.0, -200.3))
d = (cut_b - cut_a) / np.linalg.norm(cut_b - cut_a)
far = 200
half = Polygon([tuple(cut_a - d * far), tuple(cut_b + d * far), tuple(cut_b + d * far + np.array((d[1], -d[0])) * far),
                tuple(cut_a - d * far + np.array((d[1], -d[0])) * far)])       # right of a->b = south side
tip = unary_union([g_main.buffer(0.05, join_style="mitre"), g_sw.buffer(0.05, join_style="mitre")]).buffer(
    -0.05, join_style="mitre").intersection(half)     # the OSM parts do not quite touch: weld them
tip = max(tip.geoms, key=lambda g: g.area) if tip.geom_type != "Polygon" else tip
whole = unary_union([g_main, g_sw]).buffer(0.01).buffer(-0.01)
base = unary_union([whole.buffer(-BASE_INSET, join_style="mitre").intersection(tip),
                    g_sw.buffer(-BASE_INSET, join_style="mitre")])     # recessed on the free faces only
base = [b.simplify(0.35) for b in (base.geoms if base.geom_type != "Polygon" else [base]) if b.area > 6]
base = unary_union(base)
# columns on the free edge of the cantilever: along the tip outline, 1.0 m inside it, every ~7 m on the south faces
cols = []
edge = tip.exterior
free = tip.buffer(-1.0, join_style="mitre").exterior
for s in np.arange(0, free.length, 0.5):
    p = free.interpolate(s)
    if half.buffer(-1.5).contains(p) and not base.buffer(0.6).contains(p):
        if not cols or min(np.hypot(p.x - c[0], p.y - c[1]) for c in cols) > 7.0:
            cols.append((round(p.x, 2), round(p.y, 2)))
print("tip area", round(tip.area, 1), "base area", round(base.area, 1), "columns", cols)

# podium: lidar deck 3.4-4.6 with DSM - DEM > 3, west of the Gates SW face / SW wing
H = DSM - DEM
Md = (DSM > 3.4) & (DSM < 4.7) & (H > 3.0)
Md &= (GX1 >= 33) & (GX1 <= 60) & (GY1 >= -205) & (GY1 <= -186)
Md = ndimage.binary_closing(Md, iterations=2)
Md = ndimage.binary_opening(Md, iterations=1)
lab, n = ndimage.label(Md)
bestc = lab == (int(np.argmax(ndimage.sum(Md, lab, range(1, n + 1)))) + 1)
js, is_ = np.nonzero(bestc)
deck = unary_union([box(dsm["x0"] + i - 0.5, dsm["y0"] + j - 0.5, dsm["x0"] + i + 0.5, dsm["y0"] + j + 0.5) for j, i in zip(js, is_)])
deck = deck.buffer(0.4, join_style="mitre").buffer(-0.4, join_style="mitre")
deck = deck.minimum_rotated_rectangle.intersection(deck.convex_hull).simplify(0.6)
deck = deck.difference(unary_union([g_main, g_sw]).buffer(0.02))
deck = max(deck.geoms, key=lambda g: g.area) if deck.geom_type != "Polygon" else deck
deck_top = float(np.median(DSM[bestc]))
gx, gy = np.meshgrid(dem["x0"] + np.arange(dem["nx"]), dem["y0"] + np.arange(dem["ny"]))
deck_bottom = float(DEM[shapely.contains_xy(deck.buffer(1.0), gx, gy)].min()) - 1.0
print("podium area", round(deck.area, 1), "top", round(deck_top, 2), "bottom", round(deck_bottom, 2))

# ramp: 1.6 m strip outside the Gates SW face (44.9,-184.0)->(59.4,-198.1), from the deck to a sloped roof
A, B = np.array((44.922, -184.032)), np.array((59.389, -198.127))
dd = (B - A) / np.linalg.norm(B - A)
nn = np.array((dd[1], -dd[0]))                  # outward (right of the CCW ring)
sa, sb = 4.4, np.linalg.norm(B - A) - 0.2      # starts where the deck starts (y ~ -187.5)
ramp = Polygon([tuple(A + dd * sa), tuple(A + dd * sb), tuple(A + dd * sb + nn * 1.6), tuple(A + dd * sa + nn * 1.6)])
# roof: lidar cells along the strip
pts = []
for j in range(dsm["ny"]):
    for i in range(dsm["nx"]):
        x, y = dsm["x0"] + i, dsm["y0"] + j
        if ramp.buffer(0.2).contains(shapely.Point(x, y)) and 10.5 < DSM[j, i] < 19.0:
            pts.append((np.dot(np.array((x, y)) - A, dd), DSM[j, i]))
pts = np.array(pts)
c1, c0 = np.polyfit(pts[:, 0], pts[:, 1], 1)
ramp_z = (round(float(c0 + c1 * sa), 2), round(float(c0 + c1 * sb), 2))
print("ramp roof", ramp_z, "from", len(pts), "cells")

# ---- low planted roof against the Gates north wall -----------------------------------------------------------------------
Mn = (DSM > 10.6) & (DSM < 12.15) & (H > 2.5) & (GX1 >= 79) & (GX1 <= 92) & (GY1 >= -149) & (GY1 <= -141)
Mn &= ~shapely.contains_xy(gates.buffer(0.3), GX1, GY1)
lab, n = ndimage.label(Mn)
bestn = lab == (int(np.argmax(ndimage.sum(Mn, lab, range(1, n + 1)))) + 1)
js, is_ = np.nonzero(bestn)
nl = unary_union([box(dsm["x0"] + i - 0.5, dsm["y0"] + j - 0.5, dsm["x0"] + i + 0.5, dsm["y0"] + j + 0.5) for j, i in zip(js, is_)])
# snap to the facade frame: bounding rect in (u, v), extended back to the Gates north wall
nu_, nv_ = to_uv(*np.array(nl.exterior.coords).T)
wall_v = np.mean(to_uv(np.array([67.633, 91.117]), np.array([-142.135, -148.42]))[1])
north_low = rect_uv(nu_.min(), nu_.max(), min(nv_.min(), wall_v - 0.3), max(nv_.max(), wall_v))
north_low = north_low.difference(gates.buffer(-0.3))
north_low = max(north_low.geoms, key=lambda g: g.area) if north_low.geom_type != "Polygon" else north_low
nl_top = float(np.median(DSM[bestn]))
nl_bottom = float(DEM[shapely.contains_xy(north_low.buffer(1.0), gx, gy)].min()) - 1.0
print("north_low cells", int(bestn.sum()), "top", round(nl_top, 2), "area", round(north_low.area, 1))

out = {
    "frame_deg": 75.3,
    "gates_roof": roof,
    "lightwell": {"lip": ring(lip_poly), "hole": ring(hole_poly), "lip_z": LIP_Z, "collar_z": COLLAR_Z,
                  "lip_w": LIP_W, "landings": landings, "floor": round(floor_z, 2)},
    "tip": {"ring": ring(tip), "cut": [list(cut_a), list(cut_b)], "soffit": SOFFIT, "base": [ring(b) for b in (base.geoms if base.geom_type != "Polygon" else [base])],
            "base_inset": BASE_INSET, "columns": cols},
    "podium": {"ring": ring(deck), "top": round(deck_top, 2), "bottom": round(deck_bottom, 2)},
    "ramp": {"ring": ring(ramp), "z": ramp_z, "a": list(A + dd * sa), "b": list(A + dd * sb), "bottom": round(deck_top, 2)},
    "north_low": {"ring": ring(north_low), "top": round(nl_top, 2), "bottom": round(nl_bottom, 2)},
}
(HERE / "p4_spec.json").write_text(json.dumps(out, indent=1))
print("->", HERE / "p4_spec.json")
