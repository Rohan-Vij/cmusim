"""Terrain heightmap for the web app: public/data/terrain.bin (+ fields in meta.json).

terrain.bin = little-endian float32 [NY][NX], local elevation (NAVD88 - ELEV_OFFSET),
row 0 = southern edge, column 0 = western edge.
"""
import json

import numpy as np
import shapely
from shapely.geometry import Polygon

import rasters
from config import ELEV_OFFSET, OUT, ROOT

PATCHES = ROOT / "data" / "terrain_patches.json"


def apply_patches(dem):
    """Hand-authored DEM corrections (data/terrain_patches.json), e.g. where the 1 m DEM smears a retaining wall
    of a hand-built model into a slope. Returns the ids applied."""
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
        if mode == "min":
            dem[inside] = np.minimum(dem[inside], zz[inside])
        elif mode == "max":
            dem[inside] = np.maximum(dem[inside], zz[inside])
        elif mode == "set":
            dem[inside] = zz[inside]
        else:
            raise ValueError(f"terrain patch {p.get('id')}: unknown mode {mode!r}")
        done.append(f"{p.get('id')} ({int(inside.sum())} nodes)")
    return done


def main():
    r = rasters.build_cache()
    dem = r["dem"] - ELEV_OFFSET
    patches = apply_patches(dem)
    OUT.mkdir(parents=True, exist_ok=True)
    dem.astype("<f4").tofile(OUT / "terrain.bin")
    info = {
        "file": "terrain.bin",
        "nx": rasters.NX, "ny": rasters.NY, "cell": rasters.CELL,
        "x0": rasters.X0, "y0": rasters.Y0,
        "min": float(dem.min()), "max": float(dem.max()),
        "source": "USGS 3DEP PA_17County_D24 OPR DEM 0.5 m (2024), bilinear to 1 m",
        "missingFraction": float(r["dem_missing"]),
        "patches": patches,
    }
    print(f"terrain {rasters.NX}x{rasters.NY} @ {rasters.CELL} m, local z {dem.min():.1f}..{dem.max():.1f} m, "
          f"origin z {rasters.sample(dem, 0, 0):.2f}, missing {r['dem_missing']:.2%}, dsm={'dsm' in r}, patches {patches}")
    return info


if __name__ == "__main__":
    main()
