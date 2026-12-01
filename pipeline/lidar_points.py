"""Above-ground lidar returns in the local frame, cached at data/raw/<AOI tag>/points_above.npz.

PA_17County_D24 has no class-6 (building) points: rooftops live in class 1
(unclassified) together with vegetation. We keep class-1 returns inside the
AOI that are > MIN_HAG metres above the bare-earth DEM.
Fields: x, y (local m), z (NAVD88 m), hag (height above ground, m), rn (return number), nr.
"""
from functools import lru_cache

import laspy
import numpy as np
from pyproj import CRS, Transformer

import rasters
from config import LIDAR_DIR, LOCAL_CRS, RAW_AOI

MIN_HAG = 1.5
KEEP_CLASSES = (1,)
CACHE = RAW_AOI / "points_above.npz"


def _src_crs(las):
    try:
        crs = las.header.parse_crs()
        if crs is not None:
            return CRS.from_user_input(crs).sub_crs_list[0] if crs.is_compound else crs
    except Exception:
        pass
    return CRS.from_epsg(6346)  # NAD83(2011) / UTM 17N, per project metadata


def build_cache():
    dem = rasters.load()["dem"]
    parts = {k: [] for k in ("x", "y", "z", "hag", "rn", "nr")}
    total = 0
    for path in sorted(LIDAR_DIR.glob("*.laz")):
        with laspy.open(path) as f:
            tf = Transformer.from_crs(_src_crs(f), LOCAL_CRS, always_xy=True)
            print(f"{path.name}: {f.header.point_count:,} points")
            for chunk in f.chunk_iterator(5_000_000):
                total += len(chunk)
                cls = np.asarray(chunk.classification)
                keep = np.isin(cls, KEEP_CLASSES)
                if not keep.any():
                    continue
                x, y = tf.transform(np.asarray(chunk.x)[keep], np.asarray(chunk.y)[keep])
                z = np.asarray(chunk.z)[keep]
                inside = rasters.inside_grid(x, y)
                x, y, z = x[inside], y[inside], z[inside]
                hag = z - rasters.sample(dem, x, y)
                above = hag > MIN_HAG
                parts["x"].append(x[above]); parts["y"].append(y[above]); parts["z"].append(z[above])
                parts["hag"].append(hag[above])
                parts["rn"].append(np.asarray(chunk.return_number)[keep][inside][above].astype("u1"))
                parts["nr"].append(np.asarray(chunk.number_of_returns)[keep][inside][above].astype("u1"))
    out = {k: (np.concatenate(v) if v else np.zeros(0)) for k, v in parts.items()}
    for k in ("x", "y", "z", "hag"):
        out[k] = out[k].astype("float32" if k in ("hag",) else "float64")
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(CACHE, **out)
    print(f"read {total:,} points; kept {len(out['x']):,} above-ground class-1 returns in AOI")
    return out


@lru_cache(maxsize=1)
def load():
    if not CACHE.exists():
        build_cache()
    z = np.load(CACHE)
    return {k: z[k] for k in z.files}


if __name__ == "__main__":
    build_cache()
