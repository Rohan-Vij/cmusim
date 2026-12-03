"""Review renders for west_wing (read-only: never saves the .blend).

    node scripts/render-lock.mjs acquire west_wing
    blender -b blender/west_wing.blend --python blender/reference/west_wing/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release west_wing
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(-16.1); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/west_wing/ref.json"))["dem"]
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
CU, CV = -28.0, -200.0
CU, CV = 450.0, -131.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 160), (cx, cy, 20), 35, (1200, 1000))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 95 * math.sin(math.radians(h + 180)), cy + 95 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 80), (cx, cy, 22), 30, (1280, 760))
def eyelvl(name, u, v, hdg_g, pitch, lens, z=None, dz=1.6):
    x, y = W(u, v); ze = (gz(x, y) if z is None else z) + dz
    du, dv = math.sin(math.radians(hdg_g)), math.cos(math.radians(hdg_g))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
# G heading: 0 = +v (NNE, toward the stadium), 90 = +u (ESE, toward Resnik)
eyelvl("s_walk", 447.2, -151.8, 0, 22, 16)        # S walk pano, head-on
eyelvl("s_walk_e", 447.2, -151.8, 50, 14, 18)     # toward the E end + SE glazed bay
eyelvl("s_walk_w", 447.2, -151.8, 300, 14, 18)    # toward the W wing S end
eyelvl("ww_s", 428.0, -158.0, 0, 22, 16)          # W wing S end + its glazed bay
eyelvl("ww_w", 405.0, -131.0, 90, 18, 16)         # W wing W face
eyelvl("ww_n", 428.0, -100.0, 180, 18, 16)        # W wing N gable end
eyelvl("court", 450.0, -112.0, 180, 18, 16)       # court, main N face
eyelvl("e_gap", 481.0, -140.0, 286, 18, 16)       # gap to Resnik: E end E face
eyelvl("ne_pav", 482.0, -118.0, 220, 16, 16)      # E pavilion N + E faces
eyelvl("se_corner", 472.0, -157.0, 10, 18, 16)    # SE corner, screen wall
eyelvl("entry_s", 449.2, -149.0, 0, 8, 20)        # close-up: S entrance
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
