"""Convert world xy samples (verify.json / VERIFY line) to grid G (uv run python from pipeline/): pass x,y pairs."""
import json, math, sys
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parents[1]
ref = json.load(open(R / "ref.json"))
dsm, dem = ref["dsm"], ref["dem"]
c, s = math.cos(math.radians(43.45)), math.sin(math.radians(43.45))
Z = np.array(dsm["z"]).reshape(dsm["ny"], dsm["nx"]); D = np.array(dem["z"]).reshape(dem["ny"], dem["nx"])
pts = json.loads(sys.argv[1])
for x, y in pts:
    i, j = int(round((x - dsm["x0"]) / dsm["cell"])), int(round((y - dsm["y0"]) / dsm["cell"]))
    print(f"x {x:7.1f} y {y:6.1f} -> u {x * c + y * s:7.1f} v {-x * s + y * c:6.1f}  dsm {Z[j, i]:5.2f} dem {D[j, i]:5.2f}")
