"""Review renders for resnik_house (read-only: never saves the .blend).

    node scripts/render-lock.mjs acquire resnik_house
    blender -b blender/resnik_house.blend --python blender/reference/resnik_house/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release resnik_house
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(-15.9); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/resnik_house/ref.json"))["dem"]
def W(u, v): return (u * C - v * S, u * S + v * C)
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
scene = bpy.context.scene
for o in bpy.data.collections["REF"].objects:
    o.hide_render = o.name != "REF_terrain"
cam = bpy.data.objects.new("CAMX", bpy.data.cameras.new("CAMX")); scene.collection.objects.link(cam)
cam.data.clip_end = 3000; scene.camera = cam
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = True; sh.show_cavity = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
CU, CV = 523.0, -134.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 230), (cx, cy, 20), 35, (1100, 1100))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 115 * math.sin(math.radians(h + 180)), cy + 115 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 85), (cx, cy, 22), 30, (1280, 760))
def eyelvl(name, u, v, hdg_g, pitch, lens, z=None, dz=1.6):
    x, y = W(u, v); ze = (gz(x, y) if z is None else z) + dz
    du, dv = math.sin(math.radians(hdg_g)), math.cos(math.radians(hdg_g))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 640))
# G heading: 0 = +v (NNE, toward the stadium), 90 = +u (ESE)
eyelvl("s_walk", 508.7, -151.6, 0, 14, 18)        # 2013 south-walk pano
eyelvl("s_walk_w", 497.0, -153.0, 20, 14, 18)      # west bay stair curtain + door
eyelvl("s_tower", 537.0, -158.0, 0, 12, 18)       # cafe drum / Cafe sign
eyelvl("se_plaza", 568.0, -162.0, 315, 10, 18)    # octagon SE (De Fer door)
eyelvl("e_oct", 578.0, -138.0, 270, 10, 18)       # octagon E + NE pavilion
eyelvl("ne_pav", 566.0, -108.0, 225, 8, 18)       # NE pavilion cross gable
eyelvl("n_stadium", 520.0, -108.0, 180, 12, 18)   # wing N gable + bar N from the stadium side
eyelvl("nw_pav", 482.0, -112.0, 145, 12, 18)      # west pavilion N/W
eyelvl("w_gap", 479.5, -142.0, 75, 18, 18)        # the gap to West Wing
eyelvl("sw_corner", 480.0, -158.0, 45, 12, 18)    # SW corner
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
