"""Review: stoop landings / rails in the raw lidar beside each long wall (read-only).
    cd blender/reference/margaret_morrison_apts/src && python ../renders/review/stoop_lidar.py
d = distance from the unit N end (m), off = distance out from the massing wall (m). Points are class-1 >1.5 m over bare earth."""
import numpy as np, math, json
P = np.load("_pts.npy"); TH = math.radians(28.5); c, s = math.cos(TH), math.sin(TH)
u = P[:,0]*c + P[:,1]*s; v = -P[:,0]*s + P[:,1]*c; z = P[:,2]
ref = json.load(open("../ref.json")); d = ref["dem"]; Z = np.array(d["z"]).reshape(d["ny"], d["nx"])
i = np.clip(np.round((P[:,0] - d["x0"]) / d["cell"]).astype(int), 0, d["nx"]-1); j = np.clip(np.round((P[:,1] - d["y0"]) / d["cell"]).astype(int), 0, d["ny"]-1)
h = z - Z[j, i]
UN = [("A", 342.35, 358.05, -589.80, -582.45, 29.67), ("B", 341.45, 357.10, -597.15, -589.80, 30.08), ("C", 342.50, 358.15, -604.45, -597.15, 30.49), ("D", 341.55, 357.20, -611.75, -604.45, 30.88), ("E", 342.60, 358.25, -619.20, -611.75, 31.30)]
for n, u0, u1, v0, v1, zr in UN:
    for side in "WE":
        off = (u0 - u) if side == "W" else (u - u1)
        dd = v1 - v
        zs = zr - 5.6
        for lab, zlo, zhi in (("landing", zs - 0.25, zs + 0.45), ("rail?", zs + 0.7, zs + 1.15)):
            m = (off > 0.1) & (off < 3.0) & (dd > -0.3) & (dd < v1 - v0 + 0.3) & (z > zlo) & (z < zhi)
            if m.sum() < 3: print(n, side, lab, "n", m.sum()); continue
            print(n, side, lab, "n", m.sum(), "d", np.round(np.percentile(dd[m], [5, 50, 95]), 2), "off", np.round(np.percentile(off[m], [5, 50, 95]), 2),
                  "z", np.round(np.percentile(z[m], [5, 50, 95]), 2), "zs(model)", round(zs, 2))
