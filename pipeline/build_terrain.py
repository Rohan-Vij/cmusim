"""Terrain heightmap for the web app: public/data/terrain.u16d.bin (+ fields in meta.json).

Both files are [NY][NX], local elevation (NAVD88 - ELEV_OFFSET), row 0 = southern edge, column 0 = western edge.
terrain.u16d.bin (what the app loads, meta.terrain.encoding = "u16-delta"): little-endian uint16,
  q = floor((h - offset) / scale + 0.5) with scale = 0.01 m, offset = min(h), each row stored as deltas
  d[0] = q[0], d[i] = (q[i] - q[i-1]) mod 65536. Decoded by a per-row prefix sum (src/data.ts), max error 5 mm,
  ~4.5x smaller than float32 after gzip. scripts/quantize-terrain.mjs makes the same file from terrain.bin.
terrain.bin = little-endian float32, kept for older clients (meta.terrain.float32File).
"""
import json
import sys

import numpy as np
import shapely
from shapely.geometry import Polygon

import condition_terrain
import rasters
from config import ELEV_OFFSET, OUT, ROOT

PATCHES = ROOT / "data" / "terrain_patches.json"
SCALE = 0.01  # m per uint16 step


def encode_u16_delta(h32, offset, scale=SCALE):
    """Row-delta uint16 codes of a float32 [NY][NX] heightfield (see the module docstring)."""
    q = np.floor((h32.astype(np.float64) - offset) / scale + 0.5).astype(np.int64)
    if q.min() < 0 or q.max() > 65535:
        raise ValueError(f"terrain range {h32.min()}..{h32.max()} m does not fit uint16 at {scale} m")
    d = np.diff(q, axis=1, prepend=0)
    return (d % 65536).astype("<u2")


def apply_patches(dem):
    """Hand-authored DEM corrections (data/terrain_patches.json), e.g. where the 1 m DEM smears a retaining wall
    of a hand-built model into a slope, or where the 2024 DEM is a construction site and the finished grade is known
    (see the file's _doc). Patches apply in file order, each to the result of the ones before it. Optional "blend"
    (m): grid nodes inside the polygon closer than that to its edge mix the patched value with the terrain under
    them, linearly from 0 at the edge to 1 at `blend` m in, so the patch meets the surrounding ground without a
    step; nodes outside the polygon never change. Returns the ids applied."""
    if not PATCHES.exists():
        return []
    spec = json.loads(PATCHES.read_text(encoding="utf-8"))
    xs = rasters.X0 + np.arange(rasters.NX) * rasters.CELL
    ys = rasters.Y0 + np.arange(rasters.NY) * rasters.CELL
    gx, gy = np.meshgrid(xs, ys)                      # [j, i], row = north index, like the DEM
    done = []
    for p in spec.get("patches", []):
        poly = Polygon(p["polygon"])
        inside = shapely.contains_xy(poly, gx, gy)
        z = p["z"]
        zz = (z[0] + z[1] * gx + z[2] * gy) if isinstance(z, list) else np.full_like(dem, float(z))
        mode = p.get("mode", "set")
        old = dem[inside]
        if mode == "min":
            new = np.minimum(old, zz[inside])
        elif mode == "max":
            new = np.maximum(old, zz[inside])
        elif mode == "set":
            new = zz[inside]
        else:
            raise ValueError(f"terrain patch {p.get('id')}: unknown mode {mode!r}")
        blend = float(p.get("blend", 0.0))
        if blend > 0:
            d = shapely.distance(poly.exterior, shapely.points(gx[inside], gy[inside]))
            w = np.clip(d / blend, 0.0, 1.0)
            new = old + (new - old) * w
        dem[inside] = new
        done.append(f"{p.get('id')} ({int(inside.sum())} nodes)")
    return done


def main(rebuild=False):
    """The lidar DEM + the hand patches, evened out under the walks and roads (condition_terrain.py, which reads the
    built ground.json, streets.json and landscape.json: run this after them). `rebuild`: resample the DEM tiles again."""
    r = rasters.build_cache() if rebuild or not rasters.CACHE.exists() else rasters.load()
    dem = (r["dem"] - ELEV_OFFSET).copy()
    patches = apply_patches(dem)
    dem = condition_terrain.condition(dem)
    OUT.mkdir(parents=True, exist_ok=True)
    h32 = dem.astype("<f4")
    h32.tofile(OUT / "terrain.bin")
    offset = float(h32.min())
    encode_u16_delta(h32, offset).tofile(OUT / "terrain.u16d.bin")
    info = {
        "file": "terrain.u16d.bin",
        "nx": rasters.NX, "ny": rasters.NY, "cell": rasters.CELL,
        "x0": rasters.X0, "y0": rasters.Y0,
        "min": float(dem.min()), "max": float(dem.max()),
        "source": "USGS 3DEP PA_17County_D24 OPR DEM 0.5 m (2024), bilinear to 1 m",
        "missingFraction": float(r["dem_missing"]),
        "patches": patches,
        "encoding": "u16-delta", "scale": SCALE, "offset": offset,
        "float32File": "terrain.bin",
    }
    print(f"terrain {rasters.NX}x{rasters.NY} @ {rasters.CELL} m, local z {dem.min():.1f}..{dem.max():.1f} m, "
          f"origin z {rasters.sample(dem, 0, 0):.2f}, missing {r['dem_missing']:.2%}, dsm={'dsm' in r}, patches {patches}")
    return info


if __name__ == "__main__":
    block = main(rebuild="--rebuild-rasters" in sys.argv)
    meta = json.loads((OUT / "meta.json").read_text(encoding="utf-8"))
    meta["terrain"] = block
    (OUT / "meta.json").write_text(json.dumps(meta, indent=2))
