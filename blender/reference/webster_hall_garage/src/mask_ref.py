"""Write ref_masked.json: ref.json with the garage's neighbours knocked out of the DSM.

The garage is boxed in on three sides, so verify's 6 m ring around its outline is mostly other buildings:
  - Webster Hall (way/44157445, its own hero): the rear block (25.37) shares the deck's whole south face, v -0.7.
  - Bellefield Towers (way/104205387, its own hero): the low north wing (18.05) is 0.5 m south of the block.
  - an unmapped 4-storey brick building north of the deck on N Dithridge St (no OSM way; flat roof 22.2 with a
    square light well, red brick with an Art Deco stair window on Street View 2020). It is not part of the garage
    (a 0.3-1 m gap with no returns separates it from the block's east face, and its roof is 0.6-1.0 m above the
    deck next to it), with a one-storey east part (14-16) to the N Dithridge St sidewalk. Its outline here is from
    the lidar (src/uvgrid.py: 22.0-22.5 and 14-16 returns) in frame G: u 22.3..58.0, v 17.6..53.0.
  - two unmapped one-storey roofs in the notch north of the block's east part (no OSM way; flat 15.2-15.9 and
    14.4-16.1, 3-4 m above grade, a dark grey roof under trees in Google 3D, not the block's rust-brown coating):
    u 1.1..10.5, v 37.2..53.0 and u 17.0..22.4, v 37.2..43.0. Ownership unknown; left out of the model.
Bellefield Towers' outline is grown by 1.0 m: its 18 m east wall smears into the 4 m alley west of the deck (DSM
cells at u -3..-5), which the alley side of the deck (u -0.3) never covers.
This copy sets the DSM to the DEM in every cell whose centre is inside those outlines, so
`hero.mjs verify webster_hall_garage --ref .../ref_masked.json` measures the garage alone (the same approach as
east_campus_garage/src/mask_ref.py). Run from pipeline/ (needs shapely):
  uv run python ../blender/reference/webster_hall_garage/src/mask_ref.py
"""
import json
import math
from pathlib import Path

import numpy as np
import shapely

HERE = Path(__file__).resolve().parents[1]
ref = json.loads((HERE / "ref.json").read_text())
OX, OY, A = -524.766, 257.883, math.radians(22.25)
C, S = math.cos(A), math.sin(A)


def G(u, v):
    return (OX + u * C - v * S, OY + u * S + v * C)


polys, ids = [], []
for n in ref["neighbors"]:
    base = n["id"].split("#")[0]
    if base in ("way/44157445", "way/104205387"):
        poly = shapely.Polygon(n["outer"])
        polys.append(poly.buffer(1.0, join_style="mitre") if base == "way/104205387" else poly)
        ids.append(n["id"])
brick = shapely.Polygon([G(22.3, 17.6), G(58.0, 17.6), G(58.0, 53.0), G(22.3, 53.0)])
polys.append(brick)
ids.append("unmapped brick building N of the deck (lidar outline)")
for (u0, u1, v0, v1) in ((1.1, 10.5, 37.2, 53.0), (17.0, 22.4, 37.2, 43.0)):
    polys.append(shapely.Polygon([G(u0, v0), G(u1, v0), G(u1, v1), G(u0, v1)]))
ids.append("unmapped one-storey roofs N of the block (lidar outline)")
mask_poly = shapely.union_all(polys)
d, e = ref["dsm"], ref["dem"]
nx, ny, c = d["nx"], d["ny"], d["cell"]
xs = d["x0"] + np.arange(nx) * c
ys = d["y0"] + np.arange(ny) * c
X, Y = np.meshgrid(xs, ys)
inside = shapely.contains_xy(mask_poly, X.ravel(), Y.ravel())
# never mask a cell inside the garage's own OSM outline
own = shapely.Polygon(ref["footprint"][0])
inside &= ~shapely.contains_xy(own, X.ravel(), Y.ravel())
D = np.array(d["z"])
E = np.array(e["z"])
D[inside] = E[inside]
d["z"] = [round(float(v), 2) for v in D]
ref["masked"] = {"neighbors": ids, "cells": int(inside.sum()),
                 "why": "Webster Hall and Bellefield Towers (own heroes) and the unmapped brick building north of the "
                        "deck fill verify's 6 m ring; see src/mask_ref.py"}
(HERE / "ref_masked.json").write_text(json.dumps(ref))
print(f"masked {int(inside.sum())} DSM cells -> {HERE / 'ref_masked.json'}")
