"""Write ref_masked.json: ref.json with Resnik House and the two Gesling south light masts knocked out of the DSM.

Tartans Pavilion fills the courtyard between Resnik House's bar (south), its west pavilion (west) and its north wing
(east), so verify's 6 m ring around the outline is mostly Resnik walls and roofs (20-36 m) that this hero must not model
(Resnik is its own hero, way/27591352). Gesling Stadium's south masts S3 / S4 (heads 38.0 / 37.9 at (447.0, -248.6)
and (477.6, -257.8), poles 0.6 m behind) stand just north of the NW and NE corners and belong to the stadium hero.
This copy sets the DSM to the DEM in every cell whose centre is inside Resnik's outline buffered by 1.6 m (its west
pavilion's north face is 1.44 m north of the OSM outline), except inside the pavilion's own outline (plus the gutter strip along the bar wall), and within 2.5 m of
each mast head / pole. Run from pipeline/ (needs shapely):
  uv run python ../blender/reference/tartans_pavilion/src/mask_ref.py
"""
import json
from pathlib import Path

import numpy as np
import shapely

HERE = Path(__file__).resolve().parents[1]
ref = json.loads((HERE / "ref.json").read_text())
resnik = next(n for n in ref["neighbors"] if n["id"] == "way/27591352")
own = shapely.Polygon(ref["footprint"][0])
# the strip between the vault and Resnik's bar wall (frame R u 495.6-532.4, v -132.7..-130.8) is part of this hero
# (M_Gutter_S / M_Skylight_W) even where the OSM outline stops at v -130.9 (west of u 513.85): keep it unmasked
TH = np.radians(-15.9)
_W = lambda u, v: (u * np.cos(TH) - v * np.sin(TH), u * np.sin(TH) + v * np.cos(TH))
own = own.union(shapely.Polygon([_W(495.6, -132.7), _W(532.4, -132.7), _W(532.4, -130.8), _W(495.6, -130.8)]))
mask = shapely.Polygon(resnik["outer"]).buffer(1.6).difference(own)
MASTS = [(447.0, -248.6), (446.78, -249.35), (477.6, -257.8), (477.43, -258.4)]
for x, y in MASTS:
    mask = mask.union(shapely.Point(x, y).buffer(2.5))
d, e = ref["dsm"], ref["dem"]
nx, ny, c = d["nx"], d["ny"], d["cell"]
xs = d["x0"] + np.arange(nx) * c
ys = d["y0"] + np.arange(ny) * c
X, Y = np.meshgrid(xs, ys)
inside = shapely.contains_xy(mask, X.ravel(), Y.ravel())
D = np.array(d["z"])
E = np.array(e["z"])
D[inside] = E[inside]
d["z"] = [round(float(v), 2) for v in D]
ref["masked"] = {"neighbors": ["way/27591352", "gesling_stadium MastS3", "gesling_stadium MastS4"],
                 "cells": int(inside.sum()),
                 "why": "Resnik House walls/roofs (its own hero) and two Gesling Stadium light masts in the 6 m verify ring"}
(HERE / "ref_masked.json").write_text(json.dumps(ref))
print(f"masked {int(inside.sum())} DSM cells -> {HERE / 'ref_masked.json'}")
