"""Review probe (read-only): exact overlap of coplanar horizontal faces across objects, measured in grid G where the
facade faces are axis-aligned rectangles.
    blender -b blender/forbes_5216.blend --python blender/reference/forbes_5216/renders/review/coplanar_g.py"""
import bpy, math, collections
TH = math.radians(30.82); C, S = math.cos(TH), math.sin(TH); OX, OY = 670.333, -313.623
def G(x, y): x, y = x - OX, y - OY; return (x * C + y * S, -x * S + y * C)
F = []
def walk(c):
    yield c
    for ch in c.children: yield from walk(ch)
for c in walk(bpy.data.collections["FORBES_5216"]):
    for o in c.objects:
        if o.type != "MESH" or o.hide_render: continue
        M = o.matrix_world; R = M.to_3x3().normalized(); me = o.data
        for p in me.polygons:
            n = (R @ p.normal).normalized()
            if abs(n.z) < 0.999 or p.area < 0.005: continue
            pts = [M @ me.vertices[i].co for i in p.vertices]
            g = [G(q.x, q.y) for q in pts]
            F.append((o.name, me.materials[p.material_index].name, round(n.z), sum(q.z for q in pts) / len(pts),
                      min(a for a, b in g), max(a for a, b in g), min(b for a, b in g), max(b for a, b in g)))
hits = collections.defaultdict(list)
for i in range(len(F)):
    for j in range(i + 1, len(F)):
        a, b = F[i], F[j]
        if a[0] == b[0] or a[2] != b[2] or abs(a[3] - b[3]) > 0.003: continue
        ou = min(a[5], b[5]) - max(a[4], b[4]); ov = min(a[7], b[7]) - max(a[6], b[6])
        if ou > 0.01 and ov > 0.01:
            hits[(a[0], a[1], b[0], b[1], a[2])].append((round(ou, 2), round(ov, 2), round((max(a[4], b[4]) + min(a[5], b[5])) / 2, 2), round((max(a[6], b[6]) + min(a[7], b[7])) / 2, 2), round(a[3], 2)))
for k, v in hits.items():
    print("COPL", k, len(v), v[:6])
