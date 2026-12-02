"""Roberts Hall lidar probe (plain python + numpy, not Blender). Prints the max-point height on a grid in the
building frame G: u along TH (long axis, ESE), v = TH + 90 (NNE).  x = u cos TH - v sin TH, y = u sin TH + v cos TH.

    python blender/reference/roberts_hall/src/lidar_probe.py grid [step] [u0 u1 v0 v1]
    python blender/reference/roberts_hall/src/lidar_probe.py hist u0 u1 v0 v1     # z histogram of raw points in a G box
"""
import json, sys, math
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[4]
ref = json.load(open(ROOT / "blender/reference/roberts_hall/ref.json"))
TH = float(__import__("os").environ.get("TH", -15.5))
C, S = math.cos(math.radians(TH)), math.sin(math.radians(TH))
P = np.array(ref["points"]).reshape(-1, 3)
U = P[:, 0] * C + P[:, 1] * S
V = -P[:, 0] * S + P[:, 1] * C
Zp = P[:, 2]

def toG(x, y):
    return x * C + y * S, -x * S + y * C

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "outline":
        for ring in ref["footprint"]:
            for x, y in ring:
                u, v = toG(x, y)
                print(f"({x:8.2f},{y:8.2f}) -> u {u:8.2f} v {v:8.2f}")
    elif cmd == "grid":
        st = float(sys.argv[2]) if len(sys.argv) > 2 else 3
        fp = np.array(ref["footprint"][0]); fu, fv = toG(fp[:, 0], fp[:, 1])
        u0, u1, v0, v1 = (map(float, sys.argv[3:7]) if len(sys.argv) > 6 else (fu.min() - 6, fu.max() + 6, fv.min() - 6, fv.max() + 6))
        us = np.arange(u0, u1, st); vs = np.arange(v1, v0, -st)
        print("      " + "".join(f"{u:5.0f}" for u in us))
        for v in vs:
            row = []
            for u in us:
                m = (U >= u) & (U < u + st) & (V <= v) & (V > v - st)
                row.append(f"{Zp[m].max():5.1f}" if m.any() else "    .")
            print(f"{v:6.0f}" + "".join(row))
    elif cmd == "hist":
        u0, u1, v0, v1 = map(float, sys.argv[2:6])
        m = (U >= u0) & (U < u1) & (V >= v0) & (V < v1)
        z = np.sort(Zp[m])
        print(m.sum(), "pts")
        if m.any():
            h, e = np.histogram(z, bins=np.arange(math.floor(z.min()), math.ceil(z.max()) + 0.5, 0.5))
            for n, a in zip(h, e):
                if n: print(f"{a:6.1f} {n:5d} " + "#" * min(n // 2, 80))

def cellmax(u0, u1, v0, v1, st=1.0, q=None):
    """max (or quantile q) of raw point z per st x st G cell; returns (us, vs, grid[v_desc, u])"""
    us = np.arange(u0, u1, st); vs = np.arange(v1, v0, -st)
    m = (U >= u0) & (U < u1) & (V > v0) & (V <= v1)
    iu = ((U[m] - u0) // st).astype(int); iv = ((v1 - V[m]) // st).astype(int)
    g = np.full((len(vs), len(us)), np.nan)
    z = Zp[m]
    order = np.argsort(z)
    for a, b, zz in zip(iv[order], iu[order], z[order]):
        if 0 <= a < len(vs) and 0 <= b < len(us):
            g[a, b] = zz
    return us, vs, g

if __name__ == "__main__" and sys.argv[1] == "fine":
    u0, u1, v0, v1 = map(float, sys.argv[2:6])
    us, vs, g = cellmax(u0, u1, v0, v1)
    print("     " + "".join(f"{int(u)%100:3d}" for u in us))
    for k, v in enumerate(vs):
        print(f"{v:5.0f}" + "".join("  ." if np.isnan(z) else f"{int(round(z)):3d}" for z in g[k]))

if __name__ == "__main__" and sys.argv[1] in ("vprof", "uprof"):
    a0, a1, b0, b1 = map(float, sys.argv[2:6])      # vprof: u0 u1 (fixed range), v0 v1 (profiled); uprof: v0 v1, u0 u1
    st = float(sys.argv[6]) if len(sys.argv) > 6 else 0.5
    if sys.argv[1] == "vprof":
        m0 = (U >= a0) & (U < a1); X = V
    else:
        m0 = (V >= a0) & (V < a1); X = U
    for b in np.arange(b0, b1, st):
        m = m0 & (X >= b) & (X < b + st)
        z = Zp[m]
        if len(z):
            print(f"{b:8.2f} n{len(z):5d}  p10 {np.percentile(z,10):6.2f} p50 {np.median(z):6.2f} p90 {np.percentile(z,90):6.2f} max {z.max():6.2f}")
        else:
            print(f"{b:8.2f}   -")

if __name__ == "__main__" and sys.argv[1] == "dsmprof":
    # median DSM (1 m max surface, what verify compares against) of cells whose centre is in a G box, binned along v
    u0, u1, v0, v1 = map(float, sys.argv[2:6]); st = float(sys.argv[6]) if len(sys.argv) > 6 else 1.0
    d = ref["dsm"]; nx, ny = d["nx"], d["ny"]
    Zd = np.array(d["z"]).reshape(ny, nx)
    jj, ii = np.mgrid[0:ny, 0:nx]
    X = d["x0"] + ii * d["cell"]; Y = d["y0"] + jj * d["cell"]
    cu, cv = toG(X, Y)
    for b in np.arange(v0, v1, st):
        m = (cu >= u0) & (cu < u1) & (cv >= b) & (cv < b + st)
        z = Zd[m]
        if len(z):
            print(f"{b:8.2f} n{len(z):4d} p10 {np.percentile(z,10):6.2f} p50 {np.median(z):6.2f} p90 {np.percentile(z,90):6.2f}")

if __name__ == "__main__" and sys.argv[1] == "blobs":
    # rooftop objects: 0.5 m cells in a G box whose max point is > base + dz, grouped 8-connected
    u0, u1, v0, v1, base, dz = map(float, sys.argv[2:8])
    st = 0.5
    us, vs, g = cellmax(u0, u1, v0, v1, st)
    hot = np.nan_to_num(g, nan=-99) > base + dz
    seen = np.zeros_like(hot)
    out = []
    for a in range(hot.shape[0]):
        for b in range(hot.shape[1]):
            if hot[a, b] and not seen[a, b]:
                stack = [(a, b)]; seen[a, b] = True; cells = []
                while stack:
                    p, q = stack.pop(); cells.append((p, q))
                    for dp in (-1, 0, 1):
                        for dq in (-1, 0, 1):
                            r, s = p + dp, q + dq
                            if 0 <= r < hot.shape[0] and 0 <= s < hot.shape[1] and hot[r, s] and not seen[r, s]:
                                seen[r, s] = True; stack.append((r, s))
                if len(cells) >= int(sys.argv[8]) if len(sys.argv) > 8 else 3:
                    rr = [c[0] for c in cells]; cc = [c[1] for c in cells]
                    zs = [g[c] for c in cells]
                    out.append((us[min(cc)], us[max(cc)] + st, vs[max(rr)] - st, vs[min(rr)], float(np.max(zs)), float(np.median(zs)), len(cells)))
    for o in sorted(out):
        print("u %7.1f %7.1f  v %8.1f %8.1f  top %6.2f med %6.2f  cells %d" % o)

if __name__ == "__main__" and sys.argv[1] in ("demgrid", "dsmgrid"):
    # DEM / DSM value at cell centres, sampled on a G grid (nearest 1 m cell)
    d = ref["dem" if sys.argv[1] == "demgrid" else "dsm"]; nx, ny = d["nx"], d["ny"]
    Zd = np.array(d["z"]).reshape(ny, nx)
    st = float(sys.argv[2]); u0, u1, v0, v1 = map(float, sys.argv[3:7])
    us = np.arange(u0, u1, st); vs = np.arange(v1, v0, -st)
    print("      " + "".join(f"{u:5.0f}" for u in us))
    for v in vs:
        row = []
        for u in us:
            x, y = u * C - v * S, u * S + v * C
            i, j = int(round((x - d["x0"]) / d["cell"])), int(round((y - d["y0"]) / d["cell"]))
            row.append(f"{Zd[j, i]:5.1f}" if 0 <= i < nx and 0 <= j < ny else "    .")
        print(f"{v:6.0f}" + "".join(row))
