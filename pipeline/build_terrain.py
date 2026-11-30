"""Terrain heightmap for the web app: public/data/terrain.bin (+ fields in meta.json).

terrain.bin = little-endian float32 [NY][NX], local elevation (NAVD88 - ELEV_OFFSET),
row 0 = southern edge, column 0 = western edge.
"""
import numpy as np

import rasters
from config import ELEV_OFFSET, OUT


def main():
    r = rasters.build_cache()
    dem = r["dem"] - ELEV_OFFSET
    OUT.mkdir(parents=True, exist_ok=True)
    dem.astype("<f4").tofile(OUT / "terrain.bin")
    info = {
        "file": "terrain.bin",
        "nx": rasters.NX, "ny": rasters.NY, "cell": rasters.CELL,
        "x0": rasters.X0, "y0": rasters.Y0,
        "min": float(dem.min()), "max": float(dem.max()),
        "source": "USGS 3DEP PA_17County_D24 OPR DEM 0.5 m (2024), bilinear to 1 m",
        "missingFraction": float(r["dem_missing"]),
    }
    print(f"terrain {rasters.NX}x{rasters.NY} @ {rasters.CELL} m, local z {dem.min():.1f}..{dem.max():.1f} m, "
          f"origin z {rasters.sample(dem, 0, 0):.2f}, missing {r['dem_missing']:.2%}, dsm={'dsm' in r}")
    return info


if __name__ == "__main__":
    main()
