"""Review renders for fairfax_apartments (read-only: never saves the .blend). Adapted from the Alumni House review.

    node scripts/render-lock.mjs acquire fairfax_apartments
    blender -b blender/fairfax_apartments.blend --python blender/reference/fairfax_apartments/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release fairfax_apartments
Plan coordinates (u, v) are grid G (+5.55 deg, NOTES.md). Eye-level headings are in grid G (0 = +v toward Fifth Ave,
90 = +u east along Fifth Ave). A world compass bearing B is G heading B + 5.55.
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(5.55); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/fairfax_apartments/ref.json"))["dem"]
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
CU, CV = -196.0, 210.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 160), (cx, cy, 20), 40, (1400, 1000))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 110 * math.sin(math.radians(h + 180)), cy + 110 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 95), (cx, cy, 22), 40, (1400, 1000))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("n_street", -203.0, 256.0, 180, 22, 12)     # across Fifth Ave, the whole front square on
eyelvl("n_pano", -199.0, 245.0, 180, 25, 14)       # pano GXSruw2 (heading 174 world): centre pavilion, entrance, gables
eyelvl("entrance", -203.04, 239.5, 180, 8, 22)     # the Tudor-arch entrance close
eyelvl("base_w", -215.0, 238.5, 200, 6, 20)        # base storey W of the entrance: plinth, grilles, spandrels
eyelvl("nw", -239.0, 244.0, 130, 22, 14)           # pano -txXJE4 (heading 125 world): NW corner + W end face
eyelvl("ne", -181.0, 245.0, 136, 18, 14)           # pano hW__d8 (heading 130 world): E end of the front + annex
eyelvl("w_end", -250.0, 228.0, 90, 25, 14)         # W end face from the PNC lot
eyelvl("lightcourt", -176.0, 240.0, 180, 4, 18)    # down the light court between the E wing and the annex
eyelvl("annex_n", -165.0, 244.0, 190, 10, 18)      # annex front and its entry pavilion
eyelvl("annex_e", -145.0, 212.0, 270, 12, 16)      # annex E face
eyelvl("court", -203.0, 168.0, 0, 24, 14)          # the courtyard and both wings' inner faces from the S
eyelvl("fireesc", -203.0, 195.0, 0, 30, 14)        # in the courtyard: fire escapes, bar S face
eyelvl("sw", -248.0, 168.0, 45, 18, 14)            # SW: W wing W + S faces
eyelvl("se", -150.0, 168.0, 315, 15, 14)           # SE: E wing S face, light-court block, annex rear
V["roof"] = (W(-203.0, 196.0) + (60.0,), W(-203.0, 222.0) + (37.0,), 20, (1400, 900))
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
