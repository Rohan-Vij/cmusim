"""Review renders for first_baptist_church (read-only: never saves the .blend). Adapted from the St Paul review.

    node scripts/render-lock.mjs acquire first_baptist_church
    blender -b blender/first_baptist_church.blend --python blender/reference/first_baptist_church/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release first_baptist_church
Plan (u, v) per NOTES (TH 43.5 deg; +u NE along the nave toward Bellefield, +v NW toward Bayard). Eye-level heading in plan:
0 = +v (toward Bayard), 90 = +u (toward Bellefield), 180 = -v, 270 = -u. Backface culling on, as in the runtime.
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(43.5); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/first_baptist_church/ref.json"))["dem"]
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
CU, CV = -258.0, 656.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 200), (cx, cy, 20), 35, (1000, 1000))
for k in range(8):
    h = k * 45
    ex, ey = cx + 110 * math.sin(math.radians(h + 180)), cy + 110 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 85), (cx, cy, 30), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6, size=(1280, 720), zabs=None):
    x, y = W(u, v); ze = zabs if zabs is not None else gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, size)
eyelvl("bellefield", -210.0, 650.4, 270, 22, 14, zabs=15.3, size=(1000, 1200))   # Bellefield sidewalk, square on the NE gable
eyelvl("ne_landing", -222.0, 650.4, 270, 14, 18, zabs=16.65)                    # on the landing at the flight head
eyelvl("ne_portal", -226.0, 648.0, 280, 6, 22, zabs=16.65)                      # portal + steps close
eyelvl("ne_corner_s", -218.0, 630.0, 300, 18, 14, zabs=16.6)                    # SE corner from the lawn (Bellefield side)
eyelvl("se_side", -246.0, 612.0, 0, 20, 14, zabs=16.6)                          # south lawn, square on the nave
eyelvl("se_porch", -241.0, 630.0, 20, 4, 20, zabs=16.6)                         # SE porch and its stair
eyelvl("se_vest", -246.0, 631.0, 330, 4, 20, zabs=16.6)                         # vestibule stair, white shed
eyelvl("sw_rear", -300.0, 630.0, 55, 18, 14, zabs=16.6)                          # chancel / annex / low SW from Schenley Pl side
eyelvl("bayard_ne", -222.0, 690.0, 220, 16, 14, zabs=17.8)                      # Bayard St, looking SW at N porch + wing
eyelvl("bayard_mid", -258.0, 690.0, 180, 14, 14, zabs=17.8)                     # Bayard St square on the wing
eyelvl("bayard_w", -285.0, 690.0, 150, 14, 14, zabs=17.8)                       # Bayard St, W range gable + oriel
eyelvl("n_porch", -230.0, 670.0, 225, 4, 20, zabs=17.4)                         # N porch close
eyelvl("wing_door", -243.0, 666.0, 270, 4, 22, zabs=17.2)                       # inferred wing side door
# matching cameras for the Street View panos (Nov 2024), pano position converted with the meta.json tmerc origin
eyelvl("sv_bellefield", -208.4, 647.4, 272.4, 10, 15, zabs=15.9, size=(1536, 695))
eyelvl("sv_se_corner", -216.8, 629.2, 295.5, 5, 18, zabs=16.0, size=(1536, 695))
eyelvl("sv_bayard", -235.8, 695.9, 193.5, 8, 15, zabs=18.6, size=(1536, 695))
V["spire"] = ((W(-215.0, 630.0)[0], W(-215.0, 630.0)[1], 50.0), (W(-261.75, 650.4)[0], W(-261.75, 650.4)[1], 52.0), 45, (900, 1200))
V["far_e_400"] = ((cx + 330, cy - 120, 70), (cx, cy, 35), 60, (1280, 900))
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
