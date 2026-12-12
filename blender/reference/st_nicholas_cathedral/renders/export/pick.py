"""Read-only: cast rays through pixels of the slot_nw camera and report what they hit (u, v, z, object, normal)."""
import bpy, math, mathutils
from bpy_extras.view3d_utils import region_2d_to_vector_3d
TH = math.radians(5.0); C, S = math.cos(TH), math.sin(TH)
def W(u, v): return (u * C - v * S, u * S + v * C)
def G(x, y): return (x * C + y * S, -x * S + y * C)
eye = mathutils.Vector((*W(-399.0, -7.5), 20.5)); tgt = mathutils.Vector((*W(-394.6, -11.6), 18.95))
q = (tgt - eye).to_track_quat("-Z", "Y"); lens = 35.0; sw = 36.0; Wd, Hd = 1280, 800
for o in bpy.data.collections["REF"].objects:
    o.hide_viewport = True
dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
for px, py in [(600, 500), (650, 505), (700, 495), (640, 520), (560, 480), (650, 450), (600, 430)]:
    x = (px - Wd / 2) / Wd * sw; y = -(py - Hd / 2) / Wd * sw
    d = q @ mathutils.Vector((x, y, -lens)); d.normalize()
    hit, loc, nrm, idx, ob, M = sc.ray_cast(dg, eye, d)
    if hit:
        u, v = G(loc.x, loc.y)
        print("PICK", px, py, ob.name, "u %.3f v %.3f z %.3f" % (u, v, loc.z), "n", tuple(round(c, 2) for c in nrm),
              "")
    else:
        print("PICK", px, py, "none")
