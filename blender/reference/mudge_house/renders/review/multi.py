"""Review renders for mudge_house (read-only: never saves the .blend).

    node scripts/render-lock.mjs acquire mudge_house
    blender -b blender/mudge_house.blend --python blender/reference/mudge_house/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release mudge_house
World coords (X east, Y north). Eye-level views: eye 1.6 m over the DEM.
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
d = json.load(open(ROOT + "/blender/reference/mudge_house/ref.json"))["dem"]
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
cx, cy = 220.0, 212.0
V = {}
V["top"] = ((cx, cy + 0.01, 230), (cx, cy, 15), 35, (1280, 1000))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 120 * math.sin(math.radians(h + 180)), cy + 120 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 85), (cx, cy, 14), 30, (1280, 760))
def eyelvl(name, x, y, hdg, pitch, lens, dz=1.6):
    ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    c = math.cos(math.radians(pitch))
    V[name] = ((x, y, ze), (x + 30 * du * c, y + 30 * dv * c, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 640))
eyelvl("e_morewood", 268.0, 212.0, 270, 10, 16)     # Morewood Ave: A's E front, bows, porch
eyelvl("porch", 258.0, 207.0, 260, 12, 18)          # porch close-up
eyelvl("ne_corner", 262.0, 254.0, 225, 8, 16)       # Fifth x Morewood: A N end + B E end
eyelvl("n_fifth", 210.0, 262.0, 180, 8, 16)         # Fifth Ave: B N face
eyelvl("nw_dev", 172.0, 252.0, 135, 8, 16)          # Devonshire / Fifth: B W end
eyelvl("w_dev", 172.0, 212.0, 90, 8, 16)            # Devonshire: courtyard opening, B/C W ends
eyelvl("sw_corner", 180.0, 165.0, 45, 8, 16)        # Morewood Pl W: C S + W
eyelvl("s_morewoodpl", 212.0, 160.0, 0, 10, 16)     # Morewood Pl: C S face
eyelvl("se_corner", 258.0, 170.0, 315, 10, 16)      # Morewood Ave S: C E end, vestibule gap, A S end
eyelvl("court_e", 200.0, 210.0, 90, 12, 16)         # courtyard looking E at A's W side + annex
eyelvl("court_n", 215.0, 205.0, 0, 12, 16)          # courtyard looking N at B S face + link
eyelvl("court_s", 215.0, 218.0, 180, 12, 16)        # courtyard looking S at C N face + vestibule
eyelvl("portico_close", 254.0, 207.0, 307, 14, 18)  # export pass: portico close-up from the forecourt
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
