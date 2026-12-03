"""Regenerate _pts.npy, _dem.npy, _dsm.npy caches from ../ref.json."""
import json, numpy as np
from pathlib import Path
H = Path(__file__).parent
r = json.load(open(H.parent / "ref.json"))
np.save(H / "_pts.npy", np.array(r["points"], dtype=np.float64).reshape(-1, 3))
for k in ("dem", "dsm"):
    d = r[k]; np.save(H / f"_{k}.npy", np.array(d["z"], dtype=np.float64).reshape(d["ny"], d["nx"]))
print(r["dem"]["x0"], r["dem"]["y0"], r["dem"]["nx"], r["dem"]["ny"])
fp = r["footprint"][0]
import math
for i in range(len(fp)):
    a, b = fp[i], fp[(i + 1) % len(fp)]
    print(a, b, round(math.hypot(b[0]-a[0], b[1]-a[1]), 2), round(math.degrees(math.atan2(b[1]-a[1], b[0]-a[0])), 2))
for n in r["neighbors"]: print(n["id"], n.get("name"), n["bottom"], n["top"], [ [round(c) for c in p] for p in n["outer"]][:6])
