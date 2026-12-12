import json, sys
import numpy as np
R = "C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/posvar_hall/"
Z = np.load(R + "src/_grid05.npy"); m = json.load(open(R + "src/_grid05.json"))
u0, v0, g = m["u0"], m["v0"], m["g"]
zlo, zhi, ua, ub, va, vb = map(float, sys.argv[1:7])
mask = (Z >= zlo) & (Z <= zhi)
i0, i1 = int((ua - u0) / g), int((ub - u0) / g); j0, j1 = int((va - v0) / g), int((vb - v0) / g)
sub = np.zeros_like(mask); sub[j0:j1, i0:i1] = mask[j0:j1, i0:i1]
seen = np.zeros_like(sub)
out = []
for j in range(j0, j1):
    for i in range(i0, i1):
        if sub[j, i] and not seen[j, i]:
            st = [(j, i)]; seen[j, i] = 1; cells = []
            while st:
                a, b = st.pop(); cells.append((a, b))
                for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    c, d = a + da, b + db
                    if sub[c, d] and not seen[c, d]:
                        seen[c, d] = 1; st.append((c, d))
            if len(cells) >= int(sys.argv[7]) if len(sys.argv) > 7 else 6:
                js = [c[0] for c in cells]; is_ = [c[1] for c in cells]
                zs = [Z[c] for c in cells]
                out.append((u0 + min(is_) * g, u0 + (max(is_) + 1) * g, v0 + min(js) * g, v0 + (max(js) + 1) * g, float(np.median(zs)), float(np.max(zs)), len(cells)))
for o in sorted(out):
    print("(%.1f, %.1f, %.1f, %.1f, %.2f)  max %.2f n %d" % o)
