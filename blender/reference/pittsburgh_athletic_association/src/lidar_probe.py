"""PAA lidar probe (uv run python from pipeline/). Saves src/_pts.npy and a DSM height raster PNG."""
import json, math, sys
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parents[1]
ref = json.load(open(R / "ref.json"))
P = np.array(ref["points"], dtype=float).reshape(-1, 3)
np.save(R / "src/_pts.npy", P)
print("points", P.shape, "z range", P[:, 2].min(), P[:, 2].max())
fp = np.array(ref["footprint"][0])
print("footprint", fp.tolist())
for i in range(len(fp)):
    a, b = fp[i], fp[(i + 1) % len(fp)]
    d = b - a
    print(f"edge {i}: len {np.hypot(*d):.2f} angle {math.degrees(math.atan2(d[1], d[0])):.2f}")
for n in ref["neighbors"]:
    print("nb", n["id"], n.get("name"), n["bottom"], n["top"], np.round(np.array(n["outer"]).mean(0), 1).tolist())
dsm = ref["dsm"]; dem = ref["dem"]
Z = np.array(dsm["z"]).reshape(dsm["ny"], dsm["nx"]); D = np.array(dem["z"]).reshape(dem["ny"], dem["nx"])
H = Z - D
from PIL import Image
img = np.clip(Z, 5, 45); img = ((img - 5) / 40 * 255).astype(np.uint8)[::-1]
Image.fromarray(img).resize((dsm["nx"] * 5, dsm["ny"] * 5), Image.NEAREST).save(R / "dsm.png")
