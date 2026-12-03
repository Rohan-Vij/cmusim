# Review renders (never saves). blender -b blender/tartans_pavilion.blend --python multi.py -- <outdir> [names...]
import json, math, sys
import bpy, mathutils
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
argv = sys.argv[sys.argv.index("--") + 1:]
OUT, ONLY = argv[0], set(argv[1:])
TH = math.radians(-15.9); CR, SR = math.cos(TH), math.sin(TH)
W = lambda u, v: (u * CR - v * SR, u * SR + v * CR)
ref = json.load(open(ROOT + "/blender/reference/tartans_pavilion/ref.json")); d = ref["dem"]
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
sc = bpy.context.scene
for o in bpy.data.collections["REF"].objects:
    o.hide_render = o.name != "REF_terrain"
for b, c in (("resnik_house", "RESNIK_HOUSE"), ("gesling_stadium", "GESLING_STADIUM")):
    with bpy.data.libraries.load(ROOT + f"/blender/{b}.blend", link=True) as (src, dst):
        dst.collections = [c]
    sc.collection.children.link(dst.collections[0])
NEIGH = [c for c in sc.collection.children if c.name in ("RESNIK_HOUSE", "GESLING_STADIUM")]
cam = bpy.data.objects.get("CAM") or bpy.data.objects.new("CAM", bpy.data.cameras.new("CAM"))
if not cam.users_collection: sc.collection.objects.link(cam)
sc.camera = cam; cam.data.clip_end = 3000
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = True; sh.show_cavity = True
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
C = W(513, -125)   # centre
views = {}
views["top"] = ((C[0], C[1] - 0.01, 110), (C[0], C[1], 17), 35, True)
for h in range(0, 360, 45):
    a = math.radians(h)
    views[f"obl{h:03d}"] = ((C[0] - 48 * math.sin(a), C[1] - 48 * math.cos(a), 45), (C[0], C[1], 19), 30, True)
def uvz(u, v, dz=1.6, z=None):
    x, y = W(u, v); return (x, y, z if z is not None else gz(x, y) + dz)
views["sv_h140"] = ((440.0, -246.2, gz(440.0, -246.2) + 1.6), (440 + 30 * math.sin(math.radians(140)), -246.2 + 30 * math.cos(math.radians(140)), 18.5), 26, True)
views["sv_h165"] = ((440.0, -246.2, gz(440.0, -246.2) + 1.6), (440 + 30 * math.sin(math.radians(165)), -246.2 + 30 * math.cos(math.radians(165)), 18.5), 26, True)
views["n_front"] = (uvz(513, -106), uvz(513, -121, z=19), 24, True)
views["n_close_w"] = (uvz(503, -114), uvz(503, -121, z=19.2), 24, False)
views["n_close_e"] = (uvz(521, -113), uvz(521, -119.5, z=19.2), 24, False)
views["w_entr"] = (uvz(487, -121), uvz(496, -124.5, z=18.8), 24, True)
views["sign_resnik"] = (uvz(491.5, -117), uvz(491.5, -126.4, z=20.6), 35, True)
views["w_recess"] = (uvz(489, -124.0), uvz(496.9, -124.2, z=19.2), 20, True)
views["w_nw"] = (uvz(486, -114), uvz(496, -123, z=19.2), 24, True)
views["e_alcove"] = (uvz(537, -112), uvz(531, -121.5, z=18.8), 24, True)
views["step_mid"] = (uvz(508, -115.5), uvz(511.3, -120, z=19.5), 24, False)
views["soffit_up"] = (uvz(505, -119.3, dz=1.0), uvz(505, -121.5, z=21.0), 18, False)
views["roof_s"] = ((W(513, -150)[0], W(513, -150)[1], 34), (C[0], C[1], 20), 28, True)
views["roof_low"] = ((W(490, -128)[0], W(490, -128)[1], 26), W(530, -122) + (20.5,), 24, True)
views["stadium"] = (uvz(470, -70, dz=8), uvz(513, -125, z=19), 35, True)
for name, (eye, tgt, lens, neigh) in views.items():
    if ONLY and name not in ONLY: continue
    for c in NEIGH: c.hide_render = not neigh
    e, t = mathutils.Vector(eye), mathutils.Vector(tgt)
    cam.location = e; cam.rotation_euler = (t - e).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens
    sc.render.filepath = f"{OUT}/{name}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", name)
