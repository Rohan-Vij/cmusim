"""Print DEM (ground) or DSM values on a coarse grid: uv run python zgrid.py dem|dsm x0 x1 y0 y1 step"""
import json, sys
from pathlib import Path
import numpy as np
r = json.load(open(Path(__file__).resolve().parents[1] / "ref.json"))
k, x0, x1, y0, y1, st = sys.argv[1], *map(float, sys.argv[2:7])
D = r[k]; z = np.array(D["z"]).reshape(D["ny"], D["nx"])
xs = np.arange(x0, x1 + 1e-9, st); ys = np.arange(y1, y0 - 1e-9, -st)
print("      " + " ".join("%6.0f" % x for x in xs))
for y in ys:
    j = int(round((y - D["y0"]) / D["cell"]))
    print("%6.0f" % y + " ".join("%6.2f" % z[j, int(round((x - D["x0"]) / D["cell"]))] for x in xs))
