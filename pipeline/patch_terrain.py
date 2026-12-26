"""The built terrain evened out again in a few windows only, after a small change to the ground there (a bus bay, a kerb):
every other height keeps its bytes, so nothing baked on them (light, navigation, buildings) has to follow.

  uv run python patch_terrain.py x0,y0,x1,y1 [x0,y0,x1,y1 ...]      local metres; run it after build_landscape.py

The new heights come from condition_terrain.py, solved in the window with a margin, and fade into the built ones over FADE m.
A later full build_terrain.py gives the same surface to within that fade.
"""
import json
import sys

import numpy as np

import condition_terrain
import ground_model as gm
import rasters
from build_terrain import SCALE, apply_patches, encode_u16_delta
from config import ELEV_OFFSET, OUT

MARGIN, FADE = 14.0, 3.0


def main(windows):
    r = rasters.load()
    raw = (r["dem"] - ELEV_OFFSET).copy()
    apply_patches(raw)
    f = OUT / "terrain.bin"
    dem = np.fromfile(f, "<f4").reshape(rasters.NY, rasters.NX)
    was, model = dem.copy(), gm.GroundModel()
    X, Y = np.meshgrid(*rasters.grid_xy())
    for x0, y0, x1, y1 in windows:
        new = condition_terrain.condition(raw, model=model, window=(x0 - MARGIN, y0 - MARGIN, x1 + MARGIN, y1 + MARGIN))
        w = np.clip(np.minimum.reduce([X - x0, x1 - X, Y - y0, y1 - Y]) / FADE, 0, 1)
        dem = np.where(w > 0, dem * (1 - w) + new * w, dem).astype("<f4")
    d = dem - was
    meta = json.loads((OUT / "meta.json").read_text(encoding="utf-8"))
    offset = meta["terrain"]["offset"]
    assert dem.min() >= offset
    dem.tofile(f)
    encode_u16_delta(dem, offset).tofile(OUT / "terrain.u16d.bin")
    j, i = np.unravel_index(np.abs(d).argmax(), d.shape)
    print(f"terrain: {int((np.abs(d) > 0.001).sum())} heights changed, {d.min():+.3f}..{d.max():+.3f} m, most at ({X[j, i]:.0f}, {Y[j, i]:.0f}); scale {SCALE}")


if __name__ == "__main__":
    main([tuple(float(v) for v in a.split(",")) for a in sys.argv[1:]])
