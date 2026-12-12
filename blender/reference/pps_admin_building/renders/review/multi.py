"""Review renders for pps_admin_building (read-only: never saves the .blend).

    node scripts/render-lock.mjs acquire pps_admin_building
    blender -b blender/pps_admin_building.blend --python blender/reference/pps_admin_building/renders/review/multi.py -- <outdir> [--cull] [view ...]
    node scripts/render-lock.mjs release pps_admin_building
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; flags = {a for a in argv[1:] if a.startswith("--")}; which = [a for a in argv[1:] if not a.startswith("--")]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
d = json.load(open(ROOT + "/blender/reference/pps_admin_building/ref.json"))["dem"]
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
WALLS={"S":((-442.92,-81.49),(-413.26,-75.00)),"E":((-413.26,-75.00),(-421.42,10.25)),
       "N":((-421.42,10.25),(-472.89,5.16)),"W":((-472.89,5.16),(-442.92,-81.49))}
def P(side,s,w):
    (ax,ay),(bx,by)=WALLS[side]; L=math.hypot(bx-ax,by-ay); tx,ty=(bx-ax)/L,(by-ay)/L
    return (ax+tx*s+ty*w, ay+ty*s-tx*w)
scene = bpy.context.scene
for o in bpy.data.collections["REF"].objects:
    o.hide_render = o.name != "REF_terrain"
cam = bpy.data.objects.new("CAMX", bpy.data.cameras.new("CAMX")); scene.collection.objects.link(cam)
cam.data.clip_end = 3000; cam.data.clip_start = 0.05; scene.camera = cam
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = False; sh.show_cavity = True
sh.show_backface_culling = "--cull" in flags
if "--nospec" in flags: sh.show_specular_highlight = False
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
cx, cy = -443.0, -36.0
V = {}
V["top"] = ((cx, cy - 0.01, 200), (cx, cy, 0), 35, (1000, 1400))
for k in range(8):
    h = k * 45   # camera heading (looking toward h)
    ex, ey = cx + 130 * math.sin(math.radians(h + 180)), cy + 130 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 95), (cx, cy, 14), 30, (1200, 1000))
def eye(name, side, s, w, ts, tw, tz, lens, size=(1280, 900), tside=None):
    x, y = P(side, s, w); tx, ty = P(tside or side, ts, tw)
    V[name] = ((x, y, gz(x, y) + 1.6), (tx, ty, tz), lens, size)
eye("bell_front", "W", 45.7, 24, 45.7, 0, 13, 14)
eye("bell_door", "W", 45.7, 9, 45.7, 0, 7, 24)
eye("bell_door_close", "W", 45.7, 3.5, 45.7, 0, 5.5, 22)
eye("bell_n", "W", 5, 18, 30, 0, 12, 18)
eye("bell_s", "W", 88, 18, 60, 0, 10, 18)
eye("dith_front", "E", 45.65, 20, 45.65, 0, 14, 14)
eye("dith_door", "E", 45.65, 8, 45.65, 0, 8.5, 22)
eye("dith_stair", "E", 49, 4.5, 45.65, 0.5, 7.2, 20)
eye("filmore", "N", 25.9, 18, 25.9, 0, 13, 16)
eye("ne_corner", "N", -8, 14, 10, 0, 12, 18)
eye("forbes_s", "S", 15, 25, 15, 0, 12, 16)
eye("sw_corner", "S", -12, 16, 6, 0, 10, 18)
V["pav_w"] = ((-438.0, -36.0, 30.0), (-452.0, -36.0, 23.5), 24, (1280, 900))
V["pav_e"] = ((-438.0, -30.0, 30.0), (-424.0, -30.0, 23.5), 24, (1280, 900))
eye("w_end_s", "W", 87.7, 10, 87.7, 0, 14, 20)
eye("n_end_e", "N", 4.0, 10, 4.0, 0, 14, 20)
V["air_court"] = ((cx + 30, cy - 70, 60), (cx, cy, 15), 28, (1280, 900))
V["air_nw"] = ((cx - 60, cy + 70, 55), (cx, cy, 15), 28, (1280, 900))
for n in (which or list(V)):
    e, t, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(e)
    cam.rotation_euler = (mathutils.Vector(t) - mathutils.Vector(e)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n, [round(a,2) for a in e])
