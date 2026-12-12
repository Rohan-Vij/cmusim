# read-only ray probes + DSM profiles. Never saves.
import bpy, json, math, mathutils
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
ref = json.load(open(ROOT + "/blender/reference/clapp_hall/ref.json"))
dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
for o in bpy.data.collections["REF"].objects: o.hide_viewport = True
dg.update()
def ray(o, dvec):
    hit, loc, n, i, ob, m = sc.ray_cast(dg, mathutils.Vector(o), mathutils.Vector(dvec))
    return (ob.name if hit else None, tuple(round(c, 2) for c in loc) if hit else None)
TH=math.radians(43.2); C,S=math.cos(TH),math.sin(TH)
def W(u,v): return (u*C-v*S, u*S+v*C)
print("DOWN -659,146", ray((-659,146,60),(0,0,-1)))
print("DOWN -645,117", ray((-645,117,60),(0,0,-1)))
for x in (-652.0,-648.0,-644.0):
    for z in (17.4,17.6,17.8,18.0): print("SIGNRAY", x, z, ray((x,100,z),(0,1,0)))
# DSM profiles
ds = ref["dsm"]
def dsm(x,y):
    i=int(round((x-ds["x0"])/ds["cell"])); j=int(round((y-ds["y0"])/ds["cell"]))
    return ds["z"][j*ds["nx"]+i]
for u in (-394,-390,-386,-382,-379):
    print("WW u",u, [(v, round(dsm(*W(u,v)),2)) for v in range(545,562)])
for v in (524,528,534,538,542):
    print("EW v",v, [(u, round(dsm(*W(u,v)),2)) for u in range(-376,-359)])
for name in ("MAT_MetalPanel","MAT_Limestone","MAT_WhitePanel","MAT_RoofMembrane","MAT_SkylightVaultGlass","MAT_Glass"):
    m=bpy.data.materials.get(name); print("MAT",name, tuple(round(c,3) for c in m.diffuse_color), m.use_backface_culling)
