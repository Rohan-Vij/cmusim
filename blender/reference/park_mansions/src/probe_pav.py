# read-only: G-frame extents of the pavilion band / pier massing objects
import bpy, math
c, s = math.cos(math.radians(-19.2)), math.sin(math.radians(-19.2))
for o in bpy.data.collections["PARK_MANSIONS_MASSING"].objects:
    if "Pav" not in o.name:
        continue
    us, vs, zs = [], [], []
    for v in o.data.vertices:
        p = o.matrix_world @ v.co
        us.append(p.x * c + p.y * s); vs.append(-p.x * s + p.y * c); zs.append(p.z)
    print("PAV", o.name, round(min(us), 2), round(max(us), 2), round(min(vs), 2), round(max(vs), 2), round(min(zs), 2), round(max(zs), 2), [m.name for m in o.data.materials])
