"""Individual trees from lidar -> public/data/trees.json (and data/raw/<AOI tag>/trees.json for tooling).

Canopy height model (CHM) = 1 m max-surface DSM - bare-earth DEM, with all building
footprints (buffered 1.5 m) masked out. Tree tops are local maxima of the smoothed
CHM; crowns come from a marker watershed. The 2024 flight was leaf-off, so crowns are
branch structure - good for positions and heights, crown radius is a slight underestimate.

Each tree: {id, x, y, h (top above ground), r (crown radius), z (ground, local), kind}
x, y is the crown's highest point; pipeline/tree_trunks.py (in build_landscape.py) moves the trunks that land on a walk,
the road or a stair, so public/data/trees.json differs from <raw>/<AOI>/trees.json there (moved trees keep "top").
kind: "deciduous" | "conifer" (conifer if the crown is tall and narrow).

data/tree_overrides.json corrects classify_evergreen() by hand for trees outside every landscape spec area (trees
inside an area are fixed by that area's trees.edit / trees.remove instead): {"trees": [{"id", "kind"?, "species"?,
"form"?, "remove"?: true, "note"}]}, each entry checked against imagery. apply_overrides() runs after the
classifier here and again in build_landscape.py, so a landscape rebuild picks up new entries without the lidar pass.

Ids are stable across runs and AOI changes: data/tree_ids.json remembers the position of every id handed out, a
detected tree takes the id of the registered tree within ID_MATCH metres (one-to-one, closest first), and new trees
get fresh ids. Landscape specs refer to lidar trees by id (trees.remove / trees.edit), so ids must never shift.
"""
import json

import numpy as np
import shapely
from scipy import ndimage

import rasters
from config import ELEV_OFFSET, OUT, ROOT, TREES_RAW
from osm import OsmData, polygons_of

ID_REGISTRY = ROOT / "data" / "tree_ids.json"
OVERRIDES = ROOT / "data" / "tree_overrides.json"
ID_MATCH = 1.5  # m

MIN_H = 3.0       # m above ground to count as a tree
MAX_H = 42.0      # taller "trees" are chimneys / masts missing from OSM (the Bellefield Boiler Plant stack is ~73 m)
MIN_SEP = 3       # cells (m) between tree tops (maximum filter half-size)
BUILDING_BUFFER = 1.5


def building_mask(xs, ys):
    osm = OsmData()
    geoms = []
    for w in osm.ways.values():
        t = w.get("tags", {})
        if "building" in t or "building:part" in t:
            g = osm.way_polygon(w)
            if g is not None:
                geoms.append(g)
    for r in osm.rels.values():
        t = r.get("tags", {})
        if t.get("type") == "multipolygon" and ("building" in t or "building:part" in t):
            g = osm.relation_polygon(r)
            if g is not None:
                geoms += polygons_of(g)
    union = shapely.union_all([g.buffer(BUILDING_BUFFER) for g in geoms])
    gx, gy = np.meshgrid(xs, ys)
    shapely.prepare(union)
    return shapely.contains_xy(union, gx, gy)


def classify_evergreen(trees):
    """Leaf-off flight: bare deciduous crowns return few points, evergreen needles return many.

    A tree is a conifer when the above-ground return density in its upper crown is well above
    the population median and the crown isn't broad. Crown shape alone misfires leaf-off
    (bare deciduous trees look tall and narrow).
    """
    from scipy.spatial import cKDTree

    import lidar_points
    pts = lidar_points.load()
    if not len(pts["x"]) or not trees:
        return
    kd = cKDTree(np.stack([pts["x"], pts["y"]], 1))
    hag = pts["hag"]
    dens = []
    for t in trees:
        r = max(min(t["r"], 3.0), 1.2)
        idx = kd.query_ball_point([t["x"], t["y"]], r)
        upper = [k for k in idx if hag[k] > 0.4 * t["h"]]
        dens.append(len(upper) / (np.pi * r * r))
    # the reference median comes from the campus block only, so extending the AOI doesn't reclassify campus trees
    inside = [d for t, d in zip(trees, dens) if in_legacy(t["x"], t["y"])]
    med = float(np.median(inside or dens))
    for t, d in zip(trees, dens):
        t["density"] = round(d, 1)
        if d > 2.2 * med and t["r"] < 0.35 * t["h"] and t["h"] > 5:
            t["kind"] = "conifer"
    n = sum(t["kind"] == "conifer" for t in trees)
    print(f"evergreen classification: median crown density {med:.1f} pts/m², {n} conifers")


def apply_overrides(trees, path=OVERRIDES):
    """Hand corrections from data/tree_overrides.json (see the module doc). Returns the kept trees.

    The density rule above misreads dense leaf-off deciduous crowns as conifers: oaks holding dead leaves
    (marcescent pin / red oaks), London planes full of seed balls, and the edges of buildings the OSM footprint
    misses. Idempotent, so applying it to trees that already went through it changes nothing.
    """
    if not path.exists():
        return trees
    entries = json.loads(path.read_text(encoding="utf-8")).get("trees", [])
    by_id = {t["id"]: t for t in trees}
    removed, edited = set(), 0
    for e in entries:
        t = by_id.get(e["id"])
        if t is None:
            print(f"tree override: unknown id {e['id']}")
            continue
        if e.get("remove"):
            removed.add(e["id"])
            continue
        for key in ("h", "r", "kind", "species", "form"):
            if key in e:
                t[key] = e[key]
        t.setdefault("edited", "tree_overrides")
        edited += 1
    print(f"tree overrides: {edited} edited, {len(removed)} removed ({path.name})")
    return [t for t in trees if t["id"] not in removed]


def assign_ids(trees):
    """Give each tree its registered id (nearest registered position within ID_MATCH, one-to-one) or a new one."""
    from scipy.spatial import cKDTree

    reg = json.loads(ID_REGISTRY.read_text()) if ID_REGISTRY.exists() else {"next": 1, "ids": {}}
    ids = list(reg["ids"].keys())
    taken, matched = set(), 0
    if ids and trees:
        kd = cKDTree(np.array([reg["ids"][i] for i in ids], dtype="float64"))
        q = np.array([[t["x"], t["y"]] for t in trees])
        d, k = kd.query(q, k=4, distance_upper_bound=ID_MATCH)
        pairs = sorted((float(d[a, b]), a, int(k[a, b])) for a in range(len(trees)) for b in range(4) if np.isfinite(d[a, b]))
        done = set()
        for _, a, b in pairs:
            if a in done or b in taken:
                continue
            trees[a]["id"] = ids[b]
            done.add(a)
            taken.add(b)
        matched = len(done)
    nxt = int(reg.get("next", 1))
    # new trees in a fixed order (south to north, west to east) so a rerun on the same data gives the same ids
    for t in sorted((t for t in trees if "id" not in t), key=lambda t: (t["y"], t["x"])):
        t["id"] = f"t{nxt}"
        reg["ids"][t["id"]] = [t["x"], t["y"]]
        nxt += 1
    reg["next"] = nxt
    reg["_doc"] = ("Stable lidar tree ids (pipeline/build_trees.py): id -> [x, y] where it was first detected. "
                   "Generated; ids are never reused. Landscape specs refer to these ids.")
    ID_REGISTRY.write_text(json.dumps({"_doc": reg["_doc"], "next": reg["next"], "ids": reg["ids"]}, separators=(",", ":")))
    print(f"tree ids: {matched} kept from data/tree_ids.json, {len(trees) - matched} new (next t{nxt})")


# The crown watershed is a global flood: its tie-breaks, and so every crown boundary, depend on the grid's extent.
# Trees whose top lies in this block (the terrain grid of the campus AOI before the Phase D park extension) are
# segmented on exactly that block, so growing the AOI never changes the campus trees; the rest of the grid is
# segmented as a whole. Local frame metres: (x0, y0, x1, y1), whole-metre grid nodes.
LEGACY_BLOCK = (-340.0, -600.0, 640.0, 320.0)


def in_legacy(x, y):
    x0, y0, x1, y1 = LEGACY_BLOCK
    return x0 <= x <= x1 and y0 <= y <= y1


def main():
    r = rasters.load()
    if "dsm" not in r:
        raise SystemExit("needs the DSM raster")
    xs, ys = rasters.grid_xy()
    chm = (r["dsm"] - r["dem"]).astype("float64")
    chm[chm < 0] = 0
    blocked = building_mask(xs, ys)
    chm[blocked] = 0
    x0, y0, x1, y1 = LEGACY_BLOCK
    ii = np.nonzero((xs >= x0) & (xs <= x1))[0]
    jj = np.nonzero((ys >= y0) & (ys <= y1))[0]
    whole = len(ii) == len(xs) and len(jj) == len(ys)
    if whole or not len(ii) or not len(jj):
        trees = detect(r, chm, xs, ys)
    else:
        sub = np.s_[jj[0]:jj[-1] + 1, ii[0]:ii[-1] + 1]
        legacy = detect(r, chm[sub], xs[sub[1]], ys[sub[0]])
        rest = [t for t in detect(r, chm, xs, ys) if not in_legacy(t["x"], t["y"])]
        # a top just outside the block can be the same tree as one just inside it (edge effects of the filters)
        edge = [(t["x"], t["y"]) for t in legacy if min(t["x"] - x0, x1 - t["x"], t["y"] - y0, y1 - t["y"]) < 2 * MIN_SEP]
        rest = [t for t in rest if all(abs(t["x"] - ex) > MIN_SEP or abs(t["y"] - ey) > MIN_SEP for ex, ey in edge)]
        trees = legacy + rest
        print(f"trees: {len(legacy)} segmented on the legacy campus block, {len(rest)} outside it")
    assign_ids(trees)
    trees.sort(key=lambda t: int(t["id"][1:]))
    trees = [{"id": t.pop("id"), **t} for t in trees]
    classify_evergreen(trees)
    trees = apply_overrides(trees)
    data = {"source": "lidar CHM (USGS 3DEP PA_17County_D24, leaf-off 2024)", "trees": trees}
    (OUT / "trees.json").write_text(json.dumps(data, separators=(",", ":")))
    TREES_RAW.parent.mkdir(parents=True, exist_ok=True)
    TREES_RAW.write_text(json.dumps(data))
    hs = [t["h"] for t in trees]
    print(f"trees: {len(trees)} detected (h median {np.median(hs):.1f} m, max {max(hs):.1f} m)")
    return trees


def detect(r, chm, xs, ys):
    """Tree tops and crown radii on one grid block (chm with buildings masked; xs / ys its node coordinates)."""
    sm = ndimage.gaussian_filter(chm, 0.8)
    peaks = (sm == ndimage.maximum_filter(sm, size=2 * MIN_SEP + 1)) & (sm > MIN_H)
    markers, n = ndimage.label(peaks)
    # watershed on inverted CHM, limited to canopy cells
    canopy = sm > 2.0
    inv = (np.clip(sm.max() - sm, 0, None) / max(sm.max(), 1) * 65000).astype("uint16")
    mk = markers.astype("int32")
    mk[~canopy] = -1  # background marker
    seg = ndimage.watershed_ift(inv, mk)
    seg[~canopy] = 0
    trees = []
    areas = ndimage.sum(np.ones_like(seg), seg, index=np.arange(1, n + 1))
    centres = ndimage.center_of_mass(peaks, markers, index=np.arange(1, n + 1))
    for k, ((cj, ci), area) in enumerate(zip(centres, areas), start=1):
        j, i = int(round(cj)), int(round(ci))
        h = float(chm[j, i] if chm[j, i] > 0 else sm[j, i])
        h = float(np.max(chm[max(j - 1, 0):j + 2, max(i - 1, 0):i + 2]))
        if h < MIN_H or h > MAX_H or area < 2:
            continue
        rad = float(np.sqrt(area / np.pi))
        rad = min(max(rad, 1.2), 0.45 * h + 2.0)
        x, y = float(xs[i]), float(ys[j])
        kind = "deciduous"  # refined by classify_evergreen()
        trees.append({"x": round(x, 2), "y": round(y, 2), "h": round(h, 1), "r": round(rad, 1),
                      "z": round(float(rasters.sample(r["dem"], x, y)) - ELEV_OFFSET, 2), "kind": kind})
    return trees


if __name__ == "__main__":
    main()
