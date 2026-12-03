"""Canopy shells for dense woods -> public/data/canopy.json (drawn at the 'low' preset only).

At low, src/landscape/canopy.ts draws each wood below as ONE lumpy low-poly surface instead of its hundreds of
individual trees, and src/landscape/treeLow.ts stops drawing the trees the shell covers (`hide`). A wood is a
cluster of closed canopy that people don't walk through:

  canopy   the lidar canopy height model (1 m DSM - DEM, buildings masked), max-pooled to GRID m and smoothed,
           at least MIN_CANOPY m tall and under a detected tree's crown (public/data/trees.json)
  closed   at least CLOSED of the cells within CLOSED_WIN m are canopy (gaps closed first)
  away     at least KEEP_OUT m from anything walked or built: every OSM highway (any surface: park trails too), the
           paved ground classes of public/data/ground.json, streets.json carriageways, building footprints,
           landscape surfaces and the landscaped areas themselves (their trees are hand-placed)
  big      a connected region of at least MIN_AREA m² holding at least MIN_TREES hidden trees

The shell surface follows the canopy top (max-pooled CHM, lightly smoothed, so it keeps the lidar's lumps) at
SHELL_TOP of its height, eases down over EDGE_IN m inside the region's edge and runs out over a SKIRT m skirt
to the ground, so the shell's edge is a soft slope the real trees left standing in front of it (everything
within KEEP_OUT of a path, and every tree within max(HIDE_IN, HIDE_R * r) of the region's edge) overlap. Trees
with string lights are never hidden.

Per wood (vertex grid of MESH m, x east / y north, local frame, z = NAVD88 - ELEV_OFFSET):
  {id, x0, y0, cell, nx, ny, z0, zs, area, trees,
   z:    base64 uint16 [ny * nx], (z - z0) / zs; 0xffff = no vertex
   ao:   base64 uint8, 0 (ground under the skirt) .. 255 (top of the canopy): the fake-AO / height term
   con:  base64 uint8, share of conifers around the vertex (keeps them green in winter)
   hide: ids of trees.json trees the shell stands in for}

  cd pipeline && uv run python build_canopy.py     (after build_landscape.py: it reads the final trees.json)
"""
import base64
import json

import numpy as np
import shapely
from scipy import ndimage
from shapely.geometry import LineString, Polygon

import rasters
from config import ELEV_OFFSET, OUT
from osm import OsmData

GRID = 2.0          # m, analysis grid (masks, distances)
MESH = 4.0          # m, shell vertex spacing (a multiple of GRID)
MIN_CANOPY = 4.0    # m above ground
CLOSED = 0.6        # canopy share within CLOSED_WIN
CLOSED_WIN = 18.0   # m
KEEP_OUT = 25.0     # m from paths, roads, buildings, landscaped ground
MIN_AREA = 700.0    # m²
MIN_TREES = 6
SHELL_TOP = 0.96    # of the canopy height
EDGE_IN = 10.0      # m: the shell eases down from full height over this band inside the edge
SKIRT = 6.0         # m: skirt from the edge to the ground
HIDE_IN = 2.0       # m: trees nearer the region's edge than max(HIDE_IN, HIDE_R * r) stay as real trees
HIDE_R = 0.4

PAVED = {"path", "sidewalk", "steps", "road", "parking", "paved_area", "pitch", "tactile"}


def b64(a):
    return base64.b64encode(np.ascontiguousarray(a).tobytes()).decode("ascii")


def walked_and_built():
    """Shapely geometries people walk on or that are built: the KEEP_OUT sources."""
    geoms = []
    ground = json.loads((OUT / "ground.json").read_text())["features"]
    for f in ground:
        if f["cls"] in PAVED:
            rings = f["rings"]
            geoms.append(Polygon(rings[0], rings[1:]))
    streets = json.loads((OUT / "streets.json").read_text())
    for r in streets.get("roads", []):
        if len(r["path"]) > 1:
            geoms.append(LineString(r["path"]).buffer(r.get("width", 8) / 2))
    for b in json.loads((OUT / "buildings.json").read_text())["buildings"]:
        for p in b.get("parts", []):
            if len(p.get("outer", [])) > 2:
                geoms.append(Polygon(p["outer"]))
    land = json.loads((OUT / "landscape.json").read_text())
    for s in land.get("surfaces", []):
        rings = s["rings"]
        if len(rings[0]) > 2:
            geoms.append(Polygon(rings[0], rings[1:]))
    for a in land.get("areas", []):
        if len(a.get("boundary", [])) > 2:
            geoms.append(Polygon(a["boundary"]))
    osm = OsmData()
    for w in osm.ways.values():
        t = w.get("tags", {})
        if "highway" in t and t.get("tunnel") not in ("yes", "building_passage"):
            line = osm.way_line(w)
            if line is not None:
                geoms.append(line.buffer(1.5))
    geoms = [g if g.is_valid else g.buffer(0) for g in geoms]
    return shapely.union_all(geoms)


def pool(a, k, fn):
    """k x k block reduce of a [j, i] grid (trailing rows / columns dropped)."""
    ny, nx = a.shape[0] // k, a.shape[1] // k
    return fn(fn(a[:ny * k, :nx * k].reshape(ny, k, nx, k), axis=3), axis=1)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def main():
    r = rasters.load()
    if "dsm" not in r:
        raise SystemExit("needs the DSM raster")
    k = int(round(GRID / rasters.CELL))
    xs1, ys1 = rasters.grid_xy()
    chm1 = np.clip(r["dsm"] - r["dem"], 0, None).astype("float64")
    chm = pool(chm1, k, np.max)
    dem = pool(r["dem"].astype("float64"), k, np.mean)
    ny, nx = chm.shape
    # node (j, i) of the pooled grid = centre of its k x k block
    gx = xs1[0] + (np.arange(nx) * k + (k - 1) / 2) * rasters.CELL
    gy = ys1[0] + (np.arange(ny) * k + (k - 1) / 2) * rasters.CELL
    GX, GY = np.meshgrid(gx, gy)

    blocked = walked_and_built()
    shapely.prepare(blocked)
    hard = shapely.contains_xy(blocked, GX, GY)
    chm[hard] = 0  # roofs, masts and paved ground never read as canopy
    away = ndimage.distance_transform_edt(~hard) * GRID

    trees = json.loads((OUT / "trees.json").read_text())["trees"]
    crown = np.zeros_like(chm, dtype=bool)
    conif = np.zeros_like(chm)
    for t in trees:
        rr = max(t["r"], 1.2) + 2.0
        i0, i1 = np.searchsorted(gx, [t["x"] - rr, t["x"] + rr])
        j0, j1 = np.searchsorted(gy, [t["y"] - rr, t["y"] + rr])
        if i1 <= i0 or j1 <= j0:
            continue
        d2 = (GX[j0:j1, i0:i1] - t["x"]) ** 2 + (GY[j0:j1, i0:i1] - t["y"]) ** 2
        disc = d2 <= rr * rr
        crown[j0:j1, i0:i1] |= disc
        if t["kind"] == "conifer":
            conif[j0:j1, i0:i1][disc] = 1.0

    sm = ndimage.gaussian_filter(chm, 0.8)
    canopy = (sm > MIN_CANOPY) & crown
    canopy = ndimage.binary_closing(canopy, iterations=2)
    win = int(round(CLOSED_WIN / GRID)) | 1
    closed = ndimage.uniform_filter(canopy.astype("float64"), size=win) >= CLOSED
    region = closed & canopy & (away >= KEEP_OUT)
    region = ndimage.binary_opening(region, iterations=2)
    region = ndimage.binary_fill_holes(region)
    region &= away >= KEEP_OUT
    labels, n = ndimage.label(region)

    # canopy top: max-pooled again (crowns, not gaps), lightly smoothed so it stays lumpy
    top = ndimage.gaussian_filter(ndimage.grey_dilation(chm, size=(3, 3)), 1.0)
    con = ndimage.gaussian_filter(conif, 3.0)
    step = int(round(MESH / GRID))
    woods, hidden_total, tris_total = [], 0, 0
    lit = {t["id"] for t in trees if t.get("lights")}
    for lab in range(1, n + 1):
        reg = labels == lab
        area = float(reg.sum()) * GRID * GRID
        if area < MIN_AREA:
            continue
        inside = ndimage.distance_transform_edt(reg) * GRID
        outside, (oj, oi) = ndimage.distance_transform_edt(~reg, return_indices=True)
        outside = outside * GRID
        hide = []
        for t in trees:
            if t["id"] in lit:
                continue
            i = int(round((t["x"] - gx[0]) / GRID))
            j = int(round((t["y"] - gy[0]) / GRID))
            if 0 <= i < nx and 0 <= j < ny and reg[j, i] and inside[j, i] >= max(HIDE_IN, HIDE_R * t["r"]):
                hide.append(t["id"])
        if len(hide) < MIN_TREES:
            continue
        # vertex grid: every `step`-th analysis node, over the region's bounds + the skirt
        js, is_ = np.nonzero(outside <= SKIRT + MESH)
        pad = step
        j0 = max((js.min() - pad) // step * step, 0)
        i0 = max((is_.min() - pad) // step * step, 0)
        j1 = min(js.max() + pad + 1, ny)
        i1 = min(is_.max() + pad + 1, nx)
        sj = np.arange(j0, j1, step)
        si = np.arange(i0, i1, step)
        J, I = np.meshgrid(sj, si, indexing="ij")
        d_in = inside[J, I]
        d_out = outside[J, I]
        # canopy height at the vertex; skirt vertices take the height at the nearest region cell
        h_here = top[J, I]
        h_edge = top[oj[J, I], oi[J, I]]
        h = np.where(d_in > 0, h_here, h_edge) * SHELL_TOP
        h = np.maximum(h, MIN_CANOPY)
        ease = 0.55 + 0.45 * smoothstep(0, EDGE_IN, d_in)
        fall = np.where(d_out > 0, np.clip(1 - d_out / SKIRT, 0, 1) ** 1.5, 1.0)
        hgt = h * ease * fall
        keep = (d_in > 0) | (d_out <= SKIRT + 0.01)
        z = dem[J, I] - ELEV_OFFSET + np.where(d_out > 0, np.maximum(hgt, 0.0) - 0.4 * (1 - fall), hgt)
        z0 = float(np.floor(z[keep].min()))
        zs = 0.01
        zq = np.where(keep, np.clip(np.round((z - z0) / zs), 0, 0xfffe), 0xffff).astype("<u2")
        ao = np.where(keep, np.clip(hgt / np.maximum(h, 1e-3), 0, 1) * 255, 0).astype("u1")
        cq = np.clip(con[J, I] * 255 * 1.4, 0, 255).astype("u1")
        # triangles the runtime will make: a quad with 4 vertices = 2, with 3 = 1
        kk = keep.astype(int)
        corners = kk[:-1, :-1] + kk[1:, :-1] + kk[:-1, 1:] + kk[1:, 1:]
        tris = int((corners == 4).sum() * 2 + (corners == 3).sum())
        tris_total += tris
        hidden_total += len(hide)
        woods.append({
            "id": f"w{len(woods) + 1}",
            "x0": round(float(gx[i0]), 2), "y0": round(float(gy[j0]), 2), "cell": MESH,
            "nx": int(len(si)), "ny": int(len(sj)), "z0": z0, "zs": zs,
            "area": round(area), "trees": len(hide), "tris": tris,
            "z": b64(zq), "ao": b64(ao), "con": b64(cq), "hide": hide,
        })
    data = {
        "source": "lidar CHM (DSM - DEM) closed canopy away from paths; pipeline/build_canopy.py",
        "keepOut": KEEP_OUT, "woods": woods,
    }
    (OUT / "canopy.json").write_text(json.dumps(data, separators=(",", ":")))
    size = (OUT / "canopy.json").stat().st_size
    print(f"canopy: {len(woods)} woods, {sum(w['area'] for w in woods) / 1e4:.1f} ha, {hidden_total} trees under shells, "
          f"{tris_total} triangles, {size / 1024:.0f} KB")
    for w in woods:
        print(f"  {w['id']}: {w['area']} m², {w['trees']} trees, {w['tris']} tris, origin ({w['x0']}, {w['y0']}) {w['nx']}x{w['ny']}")
    return data


if __name__ == "__main__":
    main()
