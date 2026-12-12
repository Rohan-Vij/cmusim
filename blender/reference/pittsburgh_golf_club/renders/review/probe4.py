# Review probe 4 (read-only): PorchW / SouthPorch top vertices in the clubhouse frame; rails over PorchW.
import bpy, math
th = math.radians(-14.9)
def uv(p): return (p.x * math.cos(th) + p.y * math.sin(th), -p.x * math.sin(th) + p.y * math.cos(th))
for n in ("M_CH_PorchW", "M_CH_SouthPorch", "M_CH_PorticoPorch"):
    o = bpy.data.objects[n]
    vs = sorted({(round(uv(o.matrix_world @ v.co)[0], 2), round(uv(o.matrix_world @ v.co)[1], 2), round((o.matrix_world @ v.co).z, 2)) for v in o.data.vertices})
    print(n, vs)
r = bpy.data.objects["F_Rails"]
pts = [r.matrix_world @ v.co for v in r.data.vertices]
sel = [(uv(p), p.z) for p in pts if 676 < uv(p)[0] < 689.5 and -412 < uv(p)[1] < -405 and p.z > 55]
for u0 in (678, 680, 682, 684, 686, 688):
    zz = [z for (u, v), z in sel if abs(u - u0) < 0.6]
    print("rail u", u0, "zmax", round(max(zz), 2) if zz else None)
