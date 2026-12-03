"""Review renders for donner_house (read-only: never saves the .blend).

    node scripts/render-lock.mjs acquire donner_house
    blender -b blender/donner_house.blend --python blender/reference/donner_house/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release donner_house
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(28.9); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/donner_house/ref.json"))["dem"]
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
CU, CV = 228.0, -520.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 260), (cx, cy, 20), 35, (1280, 1000))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 130 * math.sin(math.radians(h + 180)), cy + 130 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 95), (cx, cy, 20), 30, (1280, 760))
def eyelvl(name, u, v, hdg_g, pitch, lens, z=None, dz=1.6):
    x, y = W(u, v); ze = (gz(x, y) if z is None else z) + dz
    du, dv = math.sin(math.radians(hdg_g)), math.cos(math.radians(hdg_g))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 640))
# G heading: 0 = +v (NNW, toward the rear), 90 = +u (ENE)
eyelvl("sw_street", 195.0, -537.0, 20, 12, 18)     # Margaret Morrison St SW: west bar S face + pavilion
eyelvl("pav_w", 211.0, -531.0, 75, 8, 18)          # pavilion west front + entrance door
eyelvl("pav_s", 228.0, -547.0, 0, 10, 18)          # pavilion south end (DONNER HOUSE)
eyelvl("se_street", 262.0, -543.0, 330, 10, 18)    # east bar S face + pavilion E side
eyelvl("se_stair", 284.0, -534.0, 300, 12, 18)     # SE glass stair + east end door
eyelvl("e_end", 292.0, -515.0, 270, 12, 18)        # east end (brick) + NE low structure
eyelvl("rear_n", 228.0, -482.0, 180, 12, 18)       # rear from the Resnik plaza
eyelvl("rear_col", 205.0, -496.0, 165, 6, 18)      # colonnade close-up
eyelvl("w_stair", 170.0, -510.0, 90, 14, 18)       # west glass stair + its door
eyelvl("sw_notch", 178.0, -524.0, 45, 12, 18)      # SW notch / stair south face
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
