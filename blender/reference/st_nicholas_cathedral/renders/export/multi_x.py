"""Export-pass renders (copy of renders/review/multi.py + close-ups) for st_nicholas_cathedral (read-only: never saves the .blend). Adapted from the First Baptist review.

    node scripts/render-lock.mjs acquire st_nicholas_cathedral
    blender -b blender/st_nicholas_cathedral.blend --python blender/reference/st_nicholas_cathedral/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release st_nicholas_cathedral
Plan (u, v) per NOTES (TH 5.0 deg; +u ~east along Forbes, +v ~north along Dithridge). Eye-level heading in plan:
0 = +v (north), 90 = +u (east), 180 = -v (south), 270 = -u (west). Backface culling on, as in the runtime.
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(5.0); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/st_nicholas_cathedral/ref.json"))["dem"]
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
CU, CV = -378.0, -2.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 200), (cx, cy, 10), 32, (900, 1100))
for k in range(8):
    h = k * 45   # camera sits on the side the heading points FROM (h=0 looks north from the south)
    du, dv = math.sin(math.radians(h)), math.cos(math.radians(h))
    ex, ey = W(CU - 95 * du, CV - 95 * dv)
    V[f"obl{h:03d}"] = ((ex, ey, 62), (cx, cy, 10), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6, size=(1280, 720), zabs=None):
    x, y = W(u, v); ze = zabs if zabs is not None else gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, size)
eyelvl("dithridge_front", -418.0, -22.65, 90, 18, 16, size=(1100, 1100))   # far Dithridge sidewalk, square on the temple front
eyelvl("portico_steps", -405.0, -22.65, 90, 8, 18)                       # foot of the flight
eyelvl("portico_door", -396.6, -19.0, 110, 10, 16, zabs=8.5)              # on the porch, at the doors
eyelvl("glass_419", -404.0, -7.4, 90, 6, 18)                             # glass entrance No. 419 and ashlar block
eyelvl("dithridge_n", -410.0, 14.0, 140, 10, 16)                          # up Dithridge looking SE at connectors + portico
eyelvl("forbes_sw", -412.0, -48.0, 45, 12, 16)                           # Forbes/Dithridge corner
eyelvl("forbes_mid", -382.0, -52.0, 0, 14, 16)                           # across Forbes, square on the great window
eyelvl("forbes_se", -352.0, -50.0, 325, 12, 16)                          # Forbes looking NW at wing + pavilion
eyelvl("wing_doors", -364.0, -40.0, 0, 8, 18)                            # wing basement doors close
eyelvl("east_lot", -342.0, -14.0, 270, 12, 15)                           # service lot, square on the east side
eyelvl("hall_ne", -345.0, 46.0, 225, 8, 16)                              # hall from the NE (Filmore lot)
eyelvl("hall_n", -374.0, 48.0, 180, 8, 18)                               # hall north door + canopy
eyelvl("roof_nw", -430.0, 30.0, 125, 22, 22, zabs=40.0)                  # high NW view of the roofs
# cameras at the Street View pano positions (pano lat/lon -> meta.json tmerc frame, flat-earth at 40.445 N), 2.5 m car-roof eye
eyelvl("sv_dithridge", -408.7, -25.2, 90, 12, 18, dz=2.5, size=(1536, 695))      # Nov 2024, heading 85
eyelvl("sv_dithridge_ne", -408.7, -25.2, 45, 5, 34.6, dz=2.5, size=(1536, 695))  # Nov 2024, heading 40, fov 55
eyelvl("sv_forbes", -375.6, -63.4, 0, 15, 18, dz=2.5, size=(1536, 695))          # Sep 2026, heading 355
eyelvl("sv_east", -350.2, -16.8, 270, 10, 18, dz=2.5, size=(1536, 695))          # Nov 2020, heading 265
eyelvl("sv_hall_n", -376.7, 55.6, 180, 3, 49.5, dz=2.5, size=(1536, 695))        # Nov 2024, heading 175, fov 40
# close-ups of the attic behind the pediment (coplanar FrontBayRoof / FrontAttic west faces at u -394.6)
V["attic_sw"] = ((W(-412.0, -42.0)[0], W(-412.0, -42.0)[1], 24.0), (W(-394.6, -30.0)[0], W(-394.6, -30.0)[1], 20.5), 50, (1280, 800))
V["attic_nw"] = ((W(-412.0, -2.0)[0], W(-412.0, -2.0)[1], 24.0), (W(-394.6, -15.0)[0], W(-394.6, -15.0)[1], 20.5), 50, (1280, 800))
V["slot_nw"] = ((W(-399.0, -7.5)[0], W(-399.0, -7.5)[1], 20.5), (W(-394.6, -11.6)[0], W(-394.6, -11.6)[1], 18.95), 35, (1280, 800))
V["slot_n"] = ((W(-393.0, -6.0)[0], W(-393.0, -6.0)[1], 20.0), (W(-394.3, -11.6)[0], W(-394.3, -11.6)[1], 18.95), 35, (1280, 800))
V["plaque"] = ((W(-399.5, -25.9)[0], W(-399.5, -25.9)[1], 9.6), (W(-394.6, -25.9)[0], W(-394.6, -25.9)[1], 9.9), 35, (1280, 800))
V["fire_escape"] = ((W(-340.0, -20.0)[0], W(-340.0, -20.0)[1], 8.0), (W(-357.7, -22.0)[0], W(-357.7, -22.0)[1], 9.5), 24, (1280, 800))
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
