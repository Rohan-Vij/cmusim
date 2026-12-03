"""Review renders for greek_house_27630262 (read-only: never saves the .blend). Adapted from the 27630031 review.

    node scripts/render-lock.mjs acquire greek_house_27630262
    blender -b blender/greek_house_27630262.blend --python blender/reference/greek_house_27630262/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release greek_house_27630262
Plan coordinates (u, v) are grid G (-23.7 deg, NOTES.md). Headings in grid G (0 = +v NNE, 90 = +u ESE, 180 = -v toward Forbes).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(-23.7); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/greek_house_27630262/ref.json"))["dem"]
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
CU, CV = 327.0, 101.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 90), (cx, cy, 20), 50, (1200, 800))
for k in range(8):
    h = k * 45
    ex, ey = cx + 55 * math.sin(math.radians(h + 180)), cy + 55 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 55), (cx, cy, 22), 45, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("forbes_s", 327.0, 72.0, 0, 14, 18)       # Forbes Ave, square on the wing S end
eyelvl("forbes_se", 345.0, 76.0, 335, 14, 18)    # Forbes/Devon from the SE: E part, letters, E terrace
eyelvl("forbes_sw", 309.0, 76.0, 25, 14, 18)     # SW from Morewood/Forbes: W terrace, stair
eyelvl("e_court", 338.0, 90.0, 320, 18, 14)      # E court: storefront, letters, canopy, slot
eyelvl("w_terr", 309.5, 89.0, 45, 18, 14)        # W terrace: storefront, W canopy, wing W face
eyelvl("devon_e", 356.0, 104.0, 270, 14, 18)     # Devon Rd: E end, lean-to
eyelvl("north", 327.0, 128.0, 180, 12, 18)       # N lot: N side, chimney
eyelvl("nw", 302.0, 124.0, 135, 12, 18)          # NW: annex, W end
eyelvl("morewood_w", 296.0, 104.0, 90, 14, 18)   # Morewood Pl: W end
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
