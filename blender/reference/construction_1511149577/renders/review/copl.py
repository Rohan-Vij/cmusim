import bpy, bmesh, json
from collections import defaultdict
from mathutils import Vector
ref = json.load(open(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/construction_1511149577/ref.json"))
D = ref["dem"]
def g(x, y):
    i = min(max(int(round((x - D["x0"]) / D["cell"])), 0), D["nx"] - 1); j = min(max(int(round((y - D["y0"]) / D["cell"])), 0), D["ny"] - 1)
    return D["z"][j * D["nx"] + i]
root = bpy.data.collections["CONSTRUCTION_1511149577"]
def objs(c):
    out = list(c.objects)
    for ch in c.children: out += objs(ch)
    return out
obs = [o for o in objs(root) if o.type == "MESH" and not o.hide_render]
tris = []
for o in obs:
    me = o.data; M = o.matrix_world
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces[:])
    for f in bm.faces:
        vs = [M @ v.co for v in f.verts]
        n = (vs[1] - vs[0]).cross(vs[2] - vs[0])
        if n.length < 1e-6: continue
        n.normalize()
        if n.z < -0.5: continue
        mat = o.material_slots[f.material_index].material.name
        c = sum(vs, Vector()) / 3
        if max(v.z for v in vs) < g(c.x, c.y) - 0.05: continue
        tris.append((o.name, mat, n, vs))
    bm.free()
def basis(n):
    t = Vector((0, 0, 1)).cross(n)
    if t.length < 1e-3: t = Vector((1, 0, 0))
    t.normalize(); return t, n.cross(t)
def clip(P, Q):
    # convex polygon clip (both CCW)
    def area(p):
        return sum(p[i][0]*p[(i+1)%len(p)][1]-p[(i+1)%len(p)][0]*p[i][1] for i in range(len(p)))/2
    if area(P) < 0: P = P[::-1]
    if area(Q) < 0: Q = Q[::-1]
    out = P
    for i in range(len(Q)):
        a, b = Q[i], Q[(i+1)%len(Q)]
        inp = out; out = []
        if not inp: break
        side = lambda p: (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])
        for j in range(len(inp)):
            p, q = inp[j], inp[(j+1)%len(inp)]
            sp, sq = side(p), side(q)
            if sp >= 0: out.append(p)
            if (sp >= 0) != (sq >= 0):
                t = sp/(sp-sq); out.append((p[0]+t*(q[0]-p[0]), p[1]+t*(q[1]-p[1])))
    return abs(area(out)) if len(out) >= 3 else 0.0
B = defaultdict(list)
for k, (on, mat, n, vs) in enumerate(tris):
    B[(round(n.x, 2), round(n.y, 2), round(n.z, 2))].append((n.dot(vs[0]), k))
hits = defaultdict(lambda: [0.0, None])
for key, lst in B.items():
    lst.sort(); n = Vector(key).normalized(); t, b = basis(n)
    P2 = {}
    for i in range(len(lst)):
        d0, k0 = lst[i]; j = i + 1
        while j < len(lst) and lst[j][0] - d0 <= 0.031:
            d1, k1 = lst[j]; j += 1
            A, Bt = tris[k0], tris[k1]
            if A[0] == Bt[0] and A[1] == Bt[1]: continue
            pa = P2.setdefault(k0, [(v.dot(t), v.dot(b)) for v in A[3]]); pb = P2.setdefault(k1, [(v.dot(t), v.dot(b)) for v in Bt[3]])
            if max(p[0] for p in pa) < min(p[0] for p in pb) or max(p[0] for p in pb) < min(p[0] for p in pa): continue
            if max(p[1] for p in pa) < min(p[1] for p in pb) or max(p[1] for p in pb) < min(p[1] for p in pa): continue
            ar = clip(pa, pb)
            if ar > 1e-4:
                key2 = tuple(sorted([(A[0], A[1]), (Bt[0], Bt[1])])) + (round(abs(d1-d0), 2),)
                h = hits[key2]; h[0] += ar
                if h[1] is None: h[1] = tuple(round(c, 1) for c in (sum(A[3], Vector())/3))
res = sorted(hits.items(), key=lambda kv: -kv[1][0])
print("PAIRS", len(res))
for (a, bb, gap), (ar, at) in res:
    if ar > 0.3: print(f"  {a[0]}[{a[1]}] | {bb[0]}[{bb[1]}] gap {gap} area {ar:.1f} at {at} {'DIFF-MAT' if a[1]!=bb[1] else ''}")
