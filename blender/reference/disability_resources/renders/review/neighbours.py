"""Junction check for disability_resources (read-only: never saves). Links the neighbour hero collections from their own
.blend files and lists their objects near this building in grid G (+29.1 deg), plus bbox overlaps with this model.
    blender -b blender/disability_resources.blend --python blender/reference/disability_resources/renders/review/neighbours.py
"""
import bpy, math, os
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(29.1); C, S = math.cos(TH), math.sin(TH)
def G(x, y): return (x * C + y * S, -x * S + y * C)
scene = bpy.context.scene
NB = ("delta_tau_delta_house", "margaret_morrison_apts", "mm_house_27591588")
linked = {}
for slug in NB:
    p = f"{ROOT}/blender/{slug}.blend"
    if not os.path.exists(p): continue
    with bpy.data.libraries.load(p, link=True) as (src, dst):
        dst.collections = [c for c in src.collections if c == slug.upper()]
    for c in dst.collections:
        if c: scene.collection.children.link(c); linked[slug] = c
def walk(c):
    yield c
    for ch in c.children: yield from walk(ch)
def objs(c):
    return [o for cc in walk(c) for o in cc.objects if o.type == "MESH" and not o.hide_render]
def box(o):
    vs = [o.matrix_world @ v.co for v in o.data.vertices]
    g = [G(v.x, v.y) for v in vs]
    return (min(p[0] for p in g), max(p[0] for p in g), min(p[1] for p in g), max(p[1] for p in g), min(v.z for v in vs), max(v.z for v in vs))
mine = [(o.name, box(o)) for o in objs(bpy.data.collections["DISABILITY_RESOURCES"])]
for slug, c in linked.items():
    print("NB", slug)
    for o in objs(c):
        b = box(o)
        if b[1] < 325 or b[0] > 365 or b[3] < -592 or b[2] > -556: continue
        print("  OBJ", o.name, "u %.2f %.2f v %.2f %.2f z %.2f %.2f" % b)
        for n, m in mine:
            ou = min(b[1], m[1]) - max(b[0], m[0]); ov = min(b[3], m[3]) - max(b[2], m[2]); oz = min(b[5], m[5]) - max(b[4], m[4])
            if ou > 0.01 and ov > 0.01 and oz > 0.01:
                print("    OVERLAP", n, "du %.2f dv %.2f dz %.2f" % (ou, ov, oz))
