"""Review renders for forbes_beeler_apartments (read-only: never saves the .blend). Adapted from the Fairfax review.

    node scripts/render-lock.mjs acquire forbes_beeler_apartments
    blender -b blender/forbes_beeler_apartments.blend --python blender/reference/forbes_beeler_apartments/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release forbes_beeler_apartments
Plan coordinates (u, v) are grid G (-5.49 deg, NOTES.md). Eye-level headings are in grid G (0 = +v north, away from
Forbes; 90 = +u east along Forbes). A world compass bearing B is G heading B + 5.49 ... (G heading = B - (-5.49)).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(-5.49); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/forbes_beeler_apartments/ref.json"))["dem"]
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
CU, CV = 506.0, -22.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 230), (cx, cy, 25), 40, (1400, 1000))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 140 * math.sin(math.radians(h + 180)), cy + 140 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 110), (cx, cy, 28), 35, (1400, 1000))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("forbes_xq", 470.4, -55.1, 0, 12, 14)      # pano xqDs4bez heading ~0 world: bar face, oriels
eyelvl("forbes_xq_w", 470.4, -55.1, -30, 12, 18)  # pano xqDs4bez heading ~330: W part of the bar
eyelvl("forbes_w", 441.0, -50.7, -25, 14, 16)     # pano dGPC1k_k heading 330: W end + bar
eyelvl("porch_330", 542.4, -64.6, -25, 14, 16)    # pano GgDY2R6l heading 330: core stack, 3rd oriel
eyelvl("porch_355", 542.4, -64.6, 0, 14, 16)      # pano GgDY2R6l heading 355: porch, lobby, north band court face
eyelvl("porch_20", 542.4, -64.6, 25, 14, 16)      # pano GgDY2R6l heading 20: wing court face, market
eyelvl("market", 553.2, -66.5, 25, 18, 14)        # pano 2OapsoDB heading 20: market corner close
eyelvl("beeler", 611.5, -44.7, -95, 14, 16)       # pano ixQnyriG heading 265: Beeler face
eyelvl("beeler_n", 600.0, -5.0, -120, 10, 16)     # Beeler St further N: NE corner, north band end
eyelvl("court", 553.0, -36.0, -45, 15, 14)        # under / by the walk canopy looking at lobby + porch
eyelvl("entry", 540.2, -40.0, 0, 6, 20)           # the entry doors under the porch
eyelvl("hill_n", 480.0, 12.0, 170, 10, 14)        # hill behind the bar (path N of the building)
eyelvl("hill_ne", 545.0, 14.0, 180, 12, 14)       # hill behind the north band
eyelvl("west", 405.0, -20.0, 90, 12, 16)          # W of the bar end
eyelvl("lobby_sw", 527.0, -38.0, 35, 8, 18)        # the core SE notch and the lobby W / S glazing
eyelvl("lobby_e", 553.5, -33.0, -40, 8, 16)       # the lobby E face from under the walk canopy
eyelvl("core_se", 545.0, -45.0, -50, 25, 16)      # the core SE corner (curved white drum in reality) and stack
V["roof"] = (W(506.0, -60.0) + (75.0,), W(506.0, -15.0) + (36.0,), 20, (1400, 900))
V["well"] = (W(526.0, -25.0) + (60.0,), W(526.0, -16.0) + (36.0,), 30, (1200, 900))
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
