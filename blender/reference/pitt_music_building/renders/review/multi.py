"""Review renders for pitt_music_building (read-only: never saves the .blend).

    node scripts/render-lock.mjs acquire pitt_music_building
    blender -b blender/pitt_music_building.blend --python blender/reference/pitt_music_building/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release pitt_music_building
Plan (u, v): TH 43.8 deg (NOTES.md), u NE along Fifth Ave, v NW away from it. Eye-level headings in the plan frame (0 = +v north, 90 = +u east).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(43.8); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/pitt_music_building/ref.json"))["dem"]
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
CU, CV = -289.0, 530.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 140), (cx, cy, 0), 40, (1200, 1200))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 70 * math.sin(math.radians(h + 180)), cy + 70 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 60), (cx, cy, 16), 30, (1400, 1000))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1400, 900))
eyelvl("fifth", -290.0, 492.0, 0, 14, 14)          # across Fifth Ave, head-on
eyelvl("fifth_house", -281.0, 500.0, 0, 18, 16)    # Fifth Ave, house front
eyelvl("corner", -262.0, 503.0, 315, 14, 14)       # Fifth x Bellefield corner (SE)
eyelvl("bellefield", -258.0, 530.0, 270, 16, 14)   # across N. Bellefield Ave, head-on
eyelvl("ne_rear", -266.0, 552.0, 225, 14, 14)      # Bellefield, rear path
eyelvl("lot_sw", -322.0, 532.0, 90, 12, 14)        # parking lot, SW side
eyelvl("lot_nw", -296.0, 566.0, 180, 12, 14)       # parking lot, rear
eyelvl("loggia", -273.2, 515.2, 300, 6, 18)        # stair foot toward the loggia
eyelvl("stair", -271.0, 512.0, 290, -6, 18)        # stair and cheek wall, low
eyelvl("loggia_in", -279.0, 517.0, 340, 8, 16, dz=1.6 + 1.6)   # on the terrace looking into the right arch
eyelvl("backdoor", -289.7, 553.0, 180, 6, 18)      # back vestibule
eyelvl("addn_front", -296.0, 506.0, 0, 18, 18)     # addition arches close
eyelvl("reardoor", -301.0, 558.0, 190, 8, 20)      # fix pass: real back door by the stair box
eyelvl("firestair", -280.0, 556.0, 215, 10, 18)    # fix pass: fire stair at the addition / wing corner
V["roof"] = (W(-310.0, 500.0) + (48.0,), W(-283.0, 530.0) + (20.0,), 22, (1400, 900))
V["roof_ne"] = (W(-255.0, 560.0) + (45.0,), W(-283.0, 528.0) + (21.0,), 22, (1400, 900))
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
