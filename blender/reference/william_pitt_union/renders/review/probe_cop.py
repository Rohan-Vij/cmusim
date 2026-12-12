"""Read-only probe: which faces make the rib/glass and wing-deck coplanar overlaps (never saves)."""
import bpy, math
from mathutils import Vector
OX, OY, TH = -790.0, -180.0, math.radians(43.55); C, S = math.cos(TH), math.sin(TH)
def UV(x, y):
    dx, dy = x - OX, y - OY; return (round(dx * C + dy * S, 2), round(-dx * S + dy * C, 2))
for on in ("R_CourtSkylightRibs", "M_CourtSkylight", "F_NEWing_NE1", "F_Slab_NW6"):
    o = bpy.data.objects[on]; me = o.data; M = o.matrix_world
    for p in me.polygons:
        n = (M.to_3x3() @ p.normal).normalized(); pts = [M @ me.vertices[i].co for i in p.vertices]
        c = sum(pts, Vector()) / len(pts); mn = me.materials[p.material_index].name
        if on.startswith("R_") or on.startswith("M_C"):
            if p.area > 1.0 or on.startswith("R_"):
                if abs(n.z - 0.96) < 0.03: print(on, mn, "area", round(p.area, 2), "n", tuple(round(x, 3) for x in n), "d", round(n.dot(pts[0]), 3), "c", UV(c.x, c.y), round(c.z, 2))
        elif n.z > 0.99 and (abs(c.z - 6.5) < 0.01 or abs(c.z - 7.15) < 0.01):
            print(on, mn, "up-face area", round(p.area, 2), "c", UV(c.x, c.y), round(c.z, 3))
