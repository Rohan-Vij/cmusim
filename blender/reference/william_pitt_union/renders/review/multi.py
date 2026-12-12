"""Review renders for william_pitt_union (read-only: never saves the .blend). Adapted from the St Paul review.

    node scripts/render-lock.mjs acquire william_pitt_union
    blender -b blender/william_pitt_union.blend --python blender/reference/william_pitt_union/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release william_pitt_union
Frame L per NOTES.md (origin (-790, -180), 43.55 deg; u -> NE / Bigelow, v -> NW / Fifth). Eye-level views take a
look direction (du, dv) in L. WORKBENCH, backface culling on, as in the runtime.
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
OX, OY, TH = -790.0, -180.0, math.radians(43.55); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/william_pitt_union/ref.json"))["dem"]
def W(u, v): return (OX + u * C - v * S, OY + u * S + v * C)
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
sh.show_backface_culling = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
cx, cy = W(-5.0, 6.0)
V = {}
V["top"] = ((cx, cy + 0.01, 260), (cx, cy, 20), 35, (1200, 1200))
for k in range(8):
    h = k * 45      # compass heading the camera looks toward
    ex, ey = cx - 150 * math.sin(math.radians(h)), cy - 150 * math.cos(math.radians(h))
    V[f"obl{h:03d}"] = ((ex, ey, 110), (cx, cy, 20), 35, (1280, 900))
def eye(name, u, v, du, dv, pitch, lens, dz=1.6, size=(1280, 720)):
    x, y = W(u, v); ze = gz(x, y) + dz
    n = math.hypot(du, dv); du, dv = du / n, dv / n
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, size)
eye("fifth", 11.2, 75.0, 0, -1, 22, 16, size=(1000, 1200))   # Gallagher Plaza / Fifth Ave, square on the NW face
eye("portico", 11.2, 46.0, 0, -1, 8, 20)                     # portico close
eye("portico_obl", 26.0, 44.0, -1, -0.8, 6, 18)
eye("bigelow", 75.0, 5.0, -1, 0, 22, 14, size=(1000, 1200))  # Bigelow lawn, NE face
eye("porch_ne", 52.0, 5.7, -1, 0, 6, 18)                     # NE porch steps
eye("bigelow_n", 55.0, 40.0, -1, -0.8, 18, 16)               # N corner from Bigelow / Fifth
eye("forbes", 8.0, -60.0, 0, 1, 22, 14, size=(1000, 1200))   # Forbes side
eye("forbes_ent", 12.95, -36.0, 0, 1, 6, 18)                 # Forbes entrance
eye("se_terrace", -18.0, -36.0, 0.6, 1, 8, 18)               # SE raised terrace corner
eye("west_door", -58.0, 0.0, 1, 0, 6, 18)                    # quad side west door
eye("quad", -70.0, -30.0, 1, 0.6, 18, 14)                    # SW low block from the quad
eye("ne_terrace_s", 42.0, -25.0, -1, 0.6, 10, 16)            # NE terrace S + wing side
V["court"] = ((W(-25.0, 5.0)[0], W(-25.0, 5.0)[1], 40.0), (W(3.0, 5.0)[0], W(3.0, 5.0)[1], 15.0), 28, (1280, 900))
V["roof"] = ((W(-40.0, -50.0)[0], W(-40.0, -50.0)[1], 80.0), (W(5.0, 5.0)[0], W(5.0, 5.0)[1], 40.0), 30, (1280, 900))
V["cornice"] = ((W(45.0, 5.0)[0], W(45.0, 5.0)[1], 32.0), (W(24.4, 5.0)[0], W(24.4, 5.0)[1], 38.0), 30, (1280, 900))
for n in (which or list(V)):
    e, t, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(e)
    cam.rotation_euler = (mathutils.Vector(t) - mathutils.Vector(e)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
