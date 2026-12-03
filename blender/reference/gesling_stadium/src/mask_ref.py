"""Write ref_masked.json: ref.json with the East Campus Garage (way/27574237) knocked out of the DSM.

The grandstand shares its whole north edge with the garage, so verify's 6 m ring around the outline is ~600 cells of
garage deck (27.5) and garage stair towers (31.7) that this hero must not model (the garage is its own hero). This
copy sets the DSM to the DEM in every cell whose centre is inside the garage outline, so `hero.mjs verify --ref`
measures the stadium alone. Run from pipeline/ (needs shapely):
  uv run python ../blender/reference/gesling_stadium/src/mask_ref.py
"""
import json
from pathlib import Path

import numpy as np
import shapely

HERE = Path(__file__).resolve().parents[1]
ref = json.loads((HERE / "ref.json").read_text())
garage = next(n for n in ref["neighbors"] if n["id"] == "way/27574237")
poly = shapely.Polygon(garage["outer"])
d, e = ref["dsm"], ref["dem"]
nx, ny, c = d["nx"], d["ny"], d["cell"]
xs = d["x0"] + np.arange(nx) * c
ys = d["y0"] + np.arange(ny) * c
X, Y = np.meshgrid(xs, ys)
inside = shapely.contains_xy(poly, X.ravel(), Y.ravel())
D = np.array(d["z"])
E = np.array(e["z"])
D[inside] = E[inside]
d["z"] = [round(float(v), 2) for v in D]
ref["masked"] = {"neighbor": "way/27574237", "cells": int(inside.sum()),
                 "why": "East Campus Garage deck + stair towers in the 6 m verify ring; modelled by its own hero"}
(HERE / "ref_masked.json").write_text(json.dumps(ref))
print(f"masked {int(inside.sum())} DSM cells inside the garage outline -> {HERE / 'ref_masked.json'}")
