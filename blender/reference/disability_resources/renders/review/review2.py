"""Review pass 2 (resumed run): multi.py plus extra views. Review renders for disability_resources (read-only: never saves the .blend). Adapted from the Delta Tau Delta review.

    node scripts/render-lock.mjs acquire disability_resources
    blender -b blender/disability_resources.blend --python blender/reference/disability_resources/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release disability_resources
Plan coordinates (u, v) are grid G (+29.1 deg, NOTES.md): u along Margaret Morrison St (larger u = ENE, EMS house),
v across it (larger v = NNW, the street). Eye-level headings are in grid G (0 = +v toward the street, 90 = +u).
Env NB=1 links the McGill House and Margaret Morrison Apts hero collections (read from their .blend files, never
saved) so the renders show how DTD meets them.
"""
import bpy, math, json, sys, os, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(29.1); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/disability_resources/ref.json"))["dem"]
def W(u, v): return (u * C - v * S, u * S + v * C)
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
scene = bpy.context.scene
for o in bpy.data.collections["REF"].objects:
    o.hide_render = o.name != "REF_terrain"
if os.environ.get("NB"):
    for slug in ("delta_tau_delta_house", "margaret_morrison_apts", "mm_house_27591588"):
        path = f"{ROOT}/blender/{slug}.blend"
        if not os.path.exists(path): continue
        with bpy.data.libraries.load(path, link=True) as (src, dst):
            dst.collections = [slug.upper()]
        for c in dst.collections:
            if c: scene.collection.children.link(c)
cam = bpy.data.objects.new("CAMX", bpy.data.cameras.new("CAMX")); scene.collection.objects.link(cam)
cam.data.clip_end = 3000; scene.camera = cam
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = True; sh.show_cavity = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
CU, CV = 343.8, -572.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 90), (cx, cy, 20), 35, (1200, 900))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 55 * math.sin(math.radians(h + 180)), cy + 55 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 60), (cx, cy, 25), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6, zabs=None):
    x, y = W(u, v); ze = (gz(x, y) + dz) if zabs is None else zabs
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("n_street", 343.8, -551.0, 180, 14, 16)        # across the street, square onto the front
eyelvl("n_close", 341.0, -559.5, 180, 16, 16)         # arcade, storefront and frame close
eyelvl("arcade", 336.0, -563.9, 95, 2, 14)            # inside the arcade looking E along the shopfront
eyelvl("nw_seam", 326.0, -557.5, 120, 12, 16)         # W end: the seam with Delta Tau Delta's frame
eyelvl("ne", 362.0, -556.0, 225, 12, 16)              # NE: E end pier, deck end, E face
eyelvl("e_gap", 357.4, -566.0, 190, 20, 14)           # in the E gap looking S along the E face
eyelvl("terrace", 334.0, -564.6, 92, 4, 14, zabs=24.65)    # along the terrace, eye on the deck
eyelvl("terr_wall", 344.0, -563.9, 200, 22, 14, zabs=24.65) # terrace: N wall rows and doors
eyelvl("se", 362.0, -586.0, 315, 12, 18)              # SE corner from the alley
eyelvl("s_back", 343.8, -584.4, 0, 18, 14)            # S face from the alley (MM Apts behind the camera)
eyelvl("sw", 327.0, -586.0, 45, 12, 18)               # SW corner, DTD's E-gap walk
eyelvl("roof", 343.8, -590.0, 0, -25, 18, zabs=42.0)  # over the S edge looking at the roof deck
eyelvl("se2", 358.2, -585.0, 305, 14, 16)            # SE corner from the alley, W of the Tudor house
eyelvl("seam", 331.0, -556.5, 180, 14, 22)            # the frame joint with Delta Tau Delta, square on
eyelvl("band", 343.8, -556.0, 180, 8, 24)             # band / arcade proportions, square on
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
