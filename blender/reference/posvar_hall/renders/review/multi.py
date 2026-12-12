"""Review renders for posvar_hall (read-only: never saves the .blend).

    node scripts/render-lock.mjs acquire posvar_hall
    blender -b blender/posvar_hall.blend --python blender/reference/posvar_hall/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release posvar_hall
Plan (u, v) is the NOTES.md frame (TH 18.6 deg): u ENE along Forbes Ave, v NNW. Eye-level headings: 0 = +v (north), 90 = +u (east).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(18.6); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/posvar_hall/ref.json"))["dem"]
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
CU, CV = -802.0, -104.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 260), (cx, cy, 0), 40, (1400, 1000))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 190 * math.sin(math.radians(h + 180)), cy + 190 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 120), (cx, cy, 5), 30, (1400, 1000))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("e_schenley", -705.0, -126.0, 270, 12, 16)      # Schenley Dr, portico head-on
eyelvl("e_portico", -726.0, -122.0, 250, 8, 16)        # portico close
eyelvl("ne", -712.0, -82.0, 230, 14, 14)               # NE corner from Schenley Dr / plaza
eyelvl("n_plaza", -790.0, -68.0, 180, 12, 14)          # plaza, pavilions
eyelvl("n_plaza_w", -830.0, -75.0, 150, 12, 14)        # plaza west end, re-entrant corner and notch
eyelvl("w_bouquet", -892.0, -112.0, 90, 14, 14)        # S Bouquet St, west wing + Bouquet entrance
eyelvl("w_entr", -882.0, -124.0, 90, 8, 18)            # Bouquet St entrance close
eyelvl("sw", -890.0, -180.0, 50, 14, 14)               # Bouquet / Roberto Clemente corner
eyelvl("s_rc", -785.0, -172.0, 0, 14, 14)              # Roberto Clemente Dr, south face
eyelvl("se", -715.0, -170.0, 315, 14, 14)              # SE corner
eyelvl("passage", -892.0, -80.0, 90, 4, 14)            # into the passage from Bouquet St
eyelvl("passage_in", -860.0, -82.0, 170, 6, 14)        # inside the passage, toward the south doors
V["roof"] = (W(-700.0, -190.0) + (75.0,), W(-800.0, -125.0) + (25.0,), 24, (1400, 900))
V["court"] = (W(-820.0, -95.0) + (55.0,), W(-820.0, -131.0) + (26.0,), 28, (1280, 720))
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
