"""Fix-check renders for st_paul_cathedral (copy of the review script plus views of the fixed parts) (read-only: never saves the .blend). Adapted from the PAA review.

    node scripts/render-lock.mjs acquire st_paul_cathedral
    blender -b blender/st_paul_cathedral.blend --python blender/reference/st_paul_cathedral/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release st_paul_cathedral
Plan (u, v) per NOTES (TH 5.4 deg; u ~east along Fifth, v ~north along the nave). Eye-level heading in plan:
0 = +v (from Fifth into the nave), 90 = +u (toward Craig St), 270 = toward Dithridge. Backface culling on, as in the runtime.
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(5.4); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/st_paul_cathedral/ref.json"))["dem"]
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
sh.show_backface_culling = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
CU, CV = -338.9, 296.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 230), (cx, cy, 20), 35, (1000, 1200))
for k in range(8):
    h = k * 45
    ex, ey = cx + 150 * math.sin(math.radians(h + 180)), cy + 150 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 120), (cx, cy, 35), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6, size=(1280, 720)):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, size)
eyelvl("fifth_far", -340.0, 228.0, 0, 30, 14, size=(1000, 1200))   # across Fifth, square on
eyelvl("fifth", -338.9, 246.0, 0, 20, 16)                           # Fifth sidewalk at the stair foot
eyelvl("portals", -338.9, 252.0, 0, 12, 20)                         # portals close
eyelvl("stair", -350.0, 249.0, 35, 0, 20)                           # stair, terrace and W planter, oblique
eyelvl("tower_w_door", -353.4, 256.0, 0, 8, 22)                     # W tower door from the planter
eyelvl("tower_e_door", -324.4, 256.0, 0, 8, 22)
eyelvl("se_corner", -305.0, 240.0, 320, 22, 16)                     # Fifth x Craig
eyelvl("sw_corner", -375.0, 240.0, 40, 22, 16)                      # Fifth x Dithridge
eyelvl("craig", -296.0, 300.0, 270, 18, 14)                         # N Craig head-on
eyelvl("east_door", -304.0, 306.0, 270, 6, 22)                      # E transept door + stair
eyelvl("west", -385.0, 300.0, 90, 20, 14)                           # west side (drive)
eyelvl("west_door", -372.0, 310.0, 90, 6, 22)
eyelvl("rear", -339.0, 352.0, 180, 22, 14)                          # rear / apse
eyelvl("rear_porch_ne", -323.0, 338.0, 180, 4, 24)
V["spires"] = ((W(-338.9, 200.0)[0], W(-338.9, 200.0)[1], 55.0), (W(-338.9, 266.9)[0], W(-338.9, 266.9)[1], 62.0), 45, (1280, 900))
V["belfry_w"] = ((W(-372.0, 235.0)[0], W(-372.0, 235.0)[1], 55.0), (W(-353.35, 266.9)[0], W(-353.35, 266.9)[1], 57.0), 50, (1280, 900))
V["roof_se"] = ((W(-280.0, 260.0)[0], W(-280.0, 260.0)[1], 60.0), (W(-338.9, 300.0)[0], W(-338.9, 300.0)[1], 32.0), 30, (1280, 900))
V["far_ne_400"] = ((cx + 300, cy + 280, 60), (cx, cy, 35), 60, (1280, 900))
eyelvl("sw_door", -360.5, 258.0, 5, 14, 18)                         # west chapel-row door + round window
eyelvl("tower_front_w", -353.4, 240.0, 0, 32, 22)                   # W tower stage 2: lancet + niches
eyelvl("turret_se", -300.0, 292.0, 290, 22, 18)                     # SE turret engaged with the transept
V["far_ne_800"] = ((cx + 600, cy + 560, 120), (cx, cy, 35), 110, (1280, 900))
V["chimney"] = ((W(-372.0, 350.0)[0], W(-372.0, 350.0)[1], 52.0), (W(-346.75, 323.55)[0], W(-346.75, 323.55)[1], 40.0), 40, (1280, 900))
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
