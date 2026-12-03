"""Review renders for delta_tau_delta_house (read-only: never saves the .blend). Mirrored from the McGill House review.

    node scripts/render-lock.mjs acquire delta_tau_delta_house
    blender -b blender/delta_tau_delta_house.blend --python blender/reference/delta_tau_delta_house/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release delta_tau_delta_house
Plan coordinates (u, v) are grid G (+28.07 deg, NOTES.md): u along Margaret Morrison St (larger u = ENE, EMS house),
v across it (larger v = NNW, the street). Eye-level headings are in grid G (0 = +v toward the street, 90 = +u).
Env NB=1 links the McGill House and Margaret Morrison Apts hero collections (read from their .blend files, never
saved) so the renders show how DTD meets them.
"""
import bpy, math, json, sys, os, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(28.07); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/delta_tau_delta_house/ref.json"))["dem"]
def W(u, v): return (u * C - v * S, u * S + v * C)
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
scene = bpy.context.scene
for o in bpy.data.collections["REF"].objects:
    o.hide_render = o.name != "REF_terrain"
if os.environ.get("NB"):
    for slug in ("mcgill_house", "margaret_morrison_apts", "boss_house"):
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
CU, CV = 331.0, -566.0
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
eyelvl("n_street", 330.6, -547.8, 180, 14, 16)        # pano A spot, square onto the front
eyelvl("n_close", 330.4, -553.0, 180, 18, 16)         # storefront + frame close
eyelvl("nw", 316.0, -549.0, 130, 10, 18)              # pano B direction: end pier, stair slot
eyelvl("stair", 323.7, -552.5, 180, 10, 16)           # into the stair slot
eyelvl("ne", 346.0, -549.0, 225, 10, 18)              # NE: link end at the EMS house
eyelvl("terrace", 324.0, -558.4, 100, 4, 14, zabs=24.65)   # along the terrace, eye on the deck
eyelvl("terr_wall", 333.0, -557.6, 200, 20, 14, zabs=24.65)  # terrace: N wall row 1 + door
eyelvl("w_gap", 321.2, -556.0, 170, 18, 14)           # in the McGill / DTD gap at the street
eyelvl("w_side", 312.0, -567.5, 90, 15, 18)           # W face from McGill's side
eyelvl("sw", 316.0, -584.0, 45, 12, 18)               # SW corner over the plaza
eyelvl("s_back", 330.4, -588.0, 0, 14, 18)            # S face square on
eyelvl("se", 346.0, -584.0, 315, 12, 18)              # SE corner, the gap
eyelvl("e_gap", 341.0, -578.0, 345, 22, 14)           # E gap: link back, stair strip, E face
eyelvl("e_door", 339.6, -575.0, 355, 2, 16)            # E gap: link S door against the DEM
eyelvl("w_stair", 321.0, -553.0, 175, 12, 14)         # W end: stair bay / McGill gap
eyelvl("roof", 330.4, -580.0, 0, -25, 18, zabs=40.0)  # over the S edge looking at the roof deck
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
