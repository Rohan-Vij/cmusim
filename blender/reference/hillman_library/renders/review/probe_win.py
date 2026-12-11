"""Probe: slot-window glass faces vs the pleat faces they sit on (read-only)."""
import bpy, math
from mathutils import Vector
TH = math.radians(18.95); C, S = math.cos(TH), math.sin(TH)
def G(p): return (p.x * C + p.y * S, -p.x * S + p.y * C)
for side in "NSEW":
    win = bpy.data.objects[f"F_Block_Windows_{side}"]; pl = bpy.data.objects[f"F_Block_Pleats_{side}"]
    pf = []
    for p in pl.data.polygons:
        n = p.normal.normalized(); c = p.center
        pf.append((n, n.dot(c), c))
    bad = 0; ex = []
    for p in win.data.polygons:
        if win.data.materials[p.material_index].name != "MAT_Glass": continue
        n = p.normal.normalized(); c = p.center
        best = min(((abs(n.dot(c) - k), (c - cc).length) for nn, k, cc in pf if nn.dot(n) > 0.999 and (c - cc).length < 2.5), default=None)
        if best and best[0] < 0.005:
            bad += 1; ex.append((tuple(round(v, 2) for v in G(c)), round(c.z, 2), round(best[0], 4)))
    print("SIDE", side, "glass faces", sum(1 for p in win.data.polygons if win.data.materials[p.material_index].name == "MAT_Glass"), "coplanar(<5mm)", bad, ex[:4])
win = bpy.data.objects["F_Block_Windows_S"]; pl = bpy.data.objects["F_Block_Pleats_S"]
for p in win.data.polygons:
    c = p.center
    if abs(c.z - 17.15) < 0.01 and abs(G(c)[0] + 753.71) < 0.05 and win.data.materials[p.material_index].name == "MAT_Glass":
        n = p.normal.normalized()
        print("WIN", tuple(round(v, 3) for v in G(c)), "n", tuple(round(v, 3) for v in n), "area", round(p.area, 3))
        for q in pl.data.polygons:
            if (q.center - c).length < 2.5:
                print("  PLEAT", tuple(round(v, 3) for v in G(q.center)), round(q.center.z, 2), "n", tuple(round(v, 3) for v in q.normal), "dplane", round(n.dot(c) - n.dot(q.center), 4), "zr", round(min(pl.data.vertices[i].co.z for i in q.vertices), 2), round(max(pl.data.vertices[i].co.z for i in q.vertices), 2))
