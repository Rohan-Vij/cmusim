"""Review renders for st_paul_cathedral_rectory (read-only: never saves the .blend). Adapted from the cathedral review.

    node scripts/render-lock.mjs acquire st_paul_cathedral_rectory
    blender -b blender/st_paul_cathedral_rectory.blend --python blender/reference/st_paul_cathedral_rectory/renders/review/multi.py -- <outdir> [--cath] [view ...]
    node scripts/render-lock.mjs release st_paul_cathedral_rectory
Plan (u, v) per NOTES (TH 24 deg; u ~ENE from Dithridge toward the cathedral, v ~NNW along Dithridge). Eye-level heading in
plan: 0 = +v (north along Dithridge), 90 = +u (toward the cathedral), 180 = toward Fifth, 270 = toward Dithridge.
--cath imports public/models/st_paul_cathedral.glb (in memory only) to check how the two heroes meet. Backface culling on.
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; cath = "--cath" in argv; which = [a for a in argv[1:] if not a.startswith("--")]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(24.0); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/st_paul_cathedral_rectory/ref.json"))["dem"]
def W(u, v): return (u * C - v * S, u * S + v * C)
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
scene = bpy.context.scene
for o in bpy.data.collections["REF"].objects:
    o.hide_render = o.name != "REF_terrain"
if cath:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=ROOT + "/public/models/st_paul_cathedral.glb")
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.name.startswith(("SHADOW_", "COLLIDER_")): o.hide_render = True
    mn = [min((o.matrix_world @ mathutils.Vector(c))[k] for o in new if o.type == "MESH" and not o.hide_render for c in o.bound_box) for k in range(3)]
    mx = [max((o.matrix_world @ mathutils.Vector(c))[k] for o in new if o.type == "MESH" and not o.hide_render for c in o.bound_box) for k in range(3)]
    print("CATH bounds", [round(v, 1) for v in mn], [round(v, 1) for v in mx])
    from mathutils.bvhtree import BVHTree
    def walkc(c):
        yield c
        for ch in c.children: yield from walkc(ch)
    rv, rt = [], []
    for c in walkc(bpy.data.collections["ST_PAUL_CATHEDRAL_RECTORY"]):
        for o in c.objects:
            if o.type != "MESH" or o.hide_render: continue
            me = o.data; me.calc_loop_triangles(); b = len(rv); rv += [o.matrix_world @ v.co for v in me.vertices]
            rt += [tuple(b + i for i in t.vertices) for t in me.loop_triangles]
    rb = BVHTree.FromPolygons(rv, rt); best = (1e9, None)
    for o in new:
        if o.type != "MESH" or o.hide_render: continue
        for v in o.data.vertices:
            p = o.matrix_world @ v.co; h = rb.find_nearest(p, 200)
            if h[0] is not None and h[3] < best[0]: best = (h[3], tuple(round(c, 1) for c in p))
    print("CATH min distance to rectory", round(best[0], 2), "at", best[1])
cam = bpy.data.objects.new("CAMX", bpy.data.cameras.new("CAMX")); scene.collection.objects.link(cam)
cam.data.clip_end = 3000; scene.camera = cam
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = True; sh.show_cavity = True
sh.show_backface_culling = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
CU, CV = -289.5, 395.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 120), (cx, cy, 15), 35, (900, 1200))
for k in range(8):
    h = k * 45   # compass heading the camera looks toward
    ex, ey = cx + 70 * math.sin(math.radians(h + 180)), cy + 70 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 55), (cx, cy, 16), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6, size=(1280, 720)):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, size)
eyelvl("dith_porch", -314.0, 400.0, 90, 16, 14)          # across Dithridge, square on to the north block
eyelvl("dith_cross", -314.0, 384.0, 90, 16, 14)          # across Dithridge, square on to the cross gable
eyelvl("dith_sw", -312.0, 362.0, 45, 16, 14)             # Fifth x Dithridge corner
eyelvl("dith_n", -308.0, 428.0, 140, 14, 16)             # Dithridge from the north
eyelvl("fifth", -289.0, 352.0, 0, 18, 16)                # Fifth Ave head-on to the south gable
eyelvl("north", -290.0, 436.0, 180, 18, 16)              # parking lot, north end
eyelvl("garden", -262.0, 396.0, 270, 18, 14)             # cathedral lawn, garden side
eyelvl("garden_se", -268.0, 372.0, 315, 16, 16)
eyelvl("porch_close", -304.5, 403.6, 90, 6, 20)
eyelvl("porch_in", -300.5, 403.6, 90, 4, 18)
eyelvl("side_door", -299.5, 378.3, 90, 2, 22)
eyelvl("north_door", -288.4, 421.0, 180, 4, 22)
V["roof_nw"] = ((W(-320.0, 440.0)[0], W(-320.0, 440.0)[1], 40.0), (W(-289.5, 395.0)[0], W(-289.5, 395.0)[1], 20.0), 30, (1280, 900))
V["ctx_se"] = ((cx + 70, cy - 70, 45), (cx + 25, cy + 5, 15), 28, (1400, 900))
V["ctx_gap"] = ((cx + 18, cy - 40, 3.5 + 11), (cx + 18, cy + 40, 14), 18, (1280, 720))
V["roof_close_nw"] = ((W(-305.0, 430.0)[0], W(-305.0, 430.0)[1], 38.0), (W(-290.0, 405.0)[0], W(-290.0, 405.0)[1], 22.0), 28, (1280, 900))
V["roof_close_ne"] = ((W(-270.0, 430.0)[0], W(-270.0, 430.0)[1], 38.0), (W(-290.0, 405.0)[0], W(-290.0, 405.0)[1], 22.0), 28, (1280, 900))
V["roof_top_nb"] = ((W(-290.3, 405.0)[0], W(-290.3, 405.0)[1] + 0.01, 60.0), (W(-290.3, 405.0)[0], W(-290.3, 405.0)[1], 20.0), 40, (900, 1200))
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
