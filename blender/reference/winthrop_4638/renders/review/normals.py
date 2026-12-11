"""Review: normals of thin skin pieces (read-only). Prints each large face's normal in grid G."""
import bpy, math
TH = math.radians(5.85); C, S = math.cos(TH), math.sin(TH)
for n in ("F_FWS_skin", "F_XS_skin", "F_RE_skin", "F_NS_skin", "F_E_skin", "F_W_skin", "F_FW_skin"):
    o = bpy.data.objects[n]; R = o.matrix_world.to_3x3()
    for p in o.data.polygons:
        if p.area < 0.5: continue
        nn = (R @ p.normal).normalized()
        nu, nv = nn.x * C + nn.y * S, -nn.x * S + nn.y * C
        c = o.matrix_world @ p.center
        cu, cv = (c.x + 147.47) * C + (c.y - 86.06) * S, -(c.x + 147.47) * S + (c.y - 86.06) * C
        print("NRM", n, "area %.2f" % p.area, "n(u,v,z) %.2f %.2f %.2f" % (nu, nv, nn.z), "at u %.2f v %.2f h %.2f" % (cu, cv, c.z + 1.11), o.data.materials[p.material_index].name)
