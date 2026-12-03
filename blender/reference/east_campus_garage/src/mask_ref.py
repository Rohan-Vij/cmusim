"""Write ref_masked.json: ref.json with the Gesling Stadium grandstand (way/220799870) knocked out of the DSM.

The garage shares the grandstand's whole north edge (frame G v = 0, u 0..99.9), so verify's 6 m ring around the garage
outline holds the stands, the press box, the 4 north light masts and the stadium's own strip of the garage parapet
(v -1.3..0), all modelled by the gesling_stadium hero. This copy sets the DSM to the DEM in every cell whose centre is
inside the grandstand outline, so `hero.mjs verify east_campus_garage --ref .../ref_masked.json` measures the garage
alone. It is the mirror of blender/reference/gesling_stadium/src/mask_ref.py. Run from pipeline/ (needs shapely):
  uv run python ../blender/reference/east_campus_garage/src/mask_ref.py
"""
import json
from pathlib import Path

import numpy as np
import shapely

HERE = Path(__file__).resolve().parents[1]
ref = json.loads((HERE / "ref.json").read_text())
stand = next(n for n in ref["neighbors"] if n["id"] == "way/220799870")
poly = shapely.Polygon(stand["outer"])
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
ref["masked"] = {"neighbor": "way/220799870", "cells": int(inside.sum()),
                 "why": "Gesling Stadium grandstand, press box and north masts in the 6 m verify ring; modelled by its own hero"}
(HERE / "ref_masked.json").write_text(json.dumps(ref))
print(f"masked {int(inside.sum())} DSM cells inside the grandstand outline -> {HERE / 'ref_masked.json'}")
