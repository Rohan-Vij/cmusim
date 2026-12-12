"""Review renders for pittsburgh_golf_club (read-only: never saves the .blend).

    node scripts/render-lock.mjs acquire pittsburgh_golf_club
    blender -b blender/pittsburgh_golf_club.blend --python blender/reference/pittsburgh_golf_club/renders/review/multi.py -- <outdir> [--nospec] [view ...]
    node scripts/render-lock.mjs release pittsburgh_golf_club
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; flags = {a for a in argv[1:] if a.startswith("--")}; which = [a for a in argv[1:] if not a.startswith("--")]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
d = json.load(open(ROOT + "/blender/reference/pittsburgh_golf_club/ref.json"))["dem"]
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
def F(th): th = math.radians(th); return lambda u, v: (u * math.cos(th) - v * math.sin(th), u * math.sin(th) + v * math.cos(th))
WF, EF = F(-13.3), F(-14.9)   # (u, v) -> world xy, west building / clubhouse frames
scene = bpy.context.scene
for o in bpy.data.collections["REF"].objects:
    o.hide_render = o.name != "REF_terrain"
cam = bpy.data.objects.new("CAMX", bpy.data.cameras.new("CAMX")); scene.collection.objects.link(cam)
cam.data.clip_end = 3000; cam.data.clip_start = 0.05; scene.camera = cam
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = False; sh.show_cavity = True
if "--nospec" in flags: sh.show_specular_highlight = False
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
cx, cy = 535.0, -545.0
V = {}
V["top"] = ((cx, cy - 0.01, 260), (cx, cy, 0), 35, (1300, 1100))
for k in range(8):
    h = k * 45
    ex, ey = cx + 170 * math.sin(math.radians(h + 180)), cy + 170 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 120), (cx, cy, 50), 30, (1200, 1000))
def eye(name, fr, u, v, tu, tv, tz, lens, size=(1280, 900)):
    x, y = fr(u, v); tx, ty = fr(tu, tv)
    V[name] = ((x, y, gz(x, y) + 1.6), (tx, ty, tz), lens, size)
# clubhouse, E frame
eye("portico", EF, 695.5, -432, 695.5, -405, 58, 18)
eye("portico_close", EF, 695.5, -420, 695.5, -408, 56, 20)
eye("drivecourt_w", EF, 672, -428, 700, -405, 56, 18)
eye("drivecourt_e", EF, 728, -432, 700, -405, 56, 18)
eye("vestibule", EF, 708, -428, 708, -415, 54.5, 22)
eye("westporch", EF, 678, -420, 684, -408, 53, 20)
eye("ch_north", EF, 690, -372, 690, -395, 52, 16)
eye("ch_ne", EF, 730, -375, 705, -395, 52, 18)
eye("ch_east", EF, 745, -400, 715, -400, 54, 18)
# west building, W frame
eye("awning", WF, 632, -414, 631, -403, 48, 20)
eye("awning_close", WF, 634, -408, 630, -403, 47.8, 18)
eye("wing_s", WF, 650, -418, 648, -400, 49, 18)
eye("service_drive", WF, 676, -380, 668, -398, 46, 18)
eye("garages", WF, 678, -395, 668, -395, 45.5, 18)
eye("hall_s", WF, 611, -450, 611, -423, 52, 16)
eye("hall_w", WF, 570, -405, 592, -405, 50, 16)
eye("north_blocks", WF, 620, -350, 620, -380, 48, 16)
eye("portico_east_end", EF, 706, -417, 700.6, -412.5, 52.3, 20)
eye("portico_west_end", EF, 684, -416.5, 689.4, -412.5, 52.3, 20)
eye("westporch_stair", EF, 676, -418, 677, -412, 52.2, 20)
V["air_s"] = ((cx + 10, cy - 110, 90), (cx + 10, cy - 15, 50), 26, (1280, 900))
V["air_n"] = ((cx, cy + 110, 85), (cx, cy, 48), 26, (1280, 900))
for n in (which or list(V)):
    e, t, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(e)
    cam.rotation_euler = (mathutils.Vector(t) - mathutils.Vector(e)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n, [round(a, 2) for a in e])
