# read-only: floating / buried checks for facade skins and massing bases vs the DEM (bilinear). Never saves.
import bpy, json, math
from collections import defaultdict
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
d = json.load(open(ROOT + "/blender/reference/clapp_hall/ref.json"))["dem"]
def gz(x, y):
    fx = (x - d["x0"]) / d["cell"]; fy = (y - d["y0"]) / d["cell"]
    i = min(max(int(math.floor(fx)), 0), d["nx"] - 2); j = min(max(int(math.floor(fy)), 0), d["ny"] - 2)
    tx, ty = fx - i, fy - j; z = d["z"]; n = d["nx"]
    return (z[j*n+i]*(1-tx)*(1-ty) + z[j*n+i+1]*tx*(1-ty) + z[(j+1)*n+i]*(1-tx)*ty + z[(j+1)*n+i+1]*tx*ty)
TH=math.radians(43.2)
def uv(x,y): return (x*math.cos(TH)+y*math.sin(TH), -x*math.sin(TH)+y*math.cos(TH))
for o in bpy.data.objects:
    if o.type != "MESH" or not o.users_collection or not o.users_collection[0].name.startswith("CLAPP_HALL"): continue
    cols = defaultdict(list)
    for v in o.data.vertices:
        w = o.matrix_world @ v.co
        cols[(round(w.x, 1), round(w.y, 1))].append(w.z)
    worst = []
    for (x, y), zs in cols.items():
        zmin = min(zs); g = gz(x, y)
        if zmin < g + 3.0 and zmin > g + 0.05:   # lowest vertex of this column sits above ground
            worst.append((zmin - g, x, y, zmin, g))
    worst.sort(reverse=True)
    if worst:
        print("FLOAT", o.name, len(worst), [(round(a,2), x, y, round(z,2), round(g,2), tuple(round(t,1) for t in uv(x,y))) for a,x,y,z,g in worst[:6]])
